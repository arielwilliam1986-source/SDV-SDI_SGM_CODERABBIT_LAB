#!/usr/bin/env python3
"""Observación F-A/F-B del baseline v3. No modifica el motor ni limpia archivos."""
from __future__ import annotations

import argparse
import contextlib
import gc
import hashlib
import io
import json
import mmap
import os
import platform
import struct
import sys
import traceback
import types
import wave
import weakref
from pathlib import Path

EXPECTED_ENGINE_SHA256 = "a0550a01cefb1095a0086824e1accfe1d7909b717ff1804920ae6c24d8d8487e"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def error_text(exc):
    return {"type": type(exc).__name__, "message": str(exc)}


class Tracker:
    """Las entradas contienen primitivas y weakrefs, nunca referencias fuertes."""

    def __init__(self, np):
        self.np = np
        self.entries = []
        self.events = []
        self.errors = []
        self.coverage = {}
        self.in_processing = False
        self.processing_returned = False
        self.post_processing = None

    def event(self, kind, **details):
        self.events.append({"sequence": len(self.events), "event": kind, **details})

    def capture(self, obj, label, kind, path=None, scope=None):
        entry = {
            "number": len(self.entries), "label": label, "kind": kind,
            "type": type(obj).__module__ + "." + type(obj).__qualname__,
            "path": path, "scope": scope or ("processing" if self.in_processing else "main"),
            "weakref_supported": True,
        }
        try:
            ref = weakref.ref(obj)
        except TypeError as exc:
            ref = None
            entry["weakref_supported"] = False
            entry["weakref_error"] = error_text(exc)
        self.entries.append((entry, ref))
        self.event("captured", number=entry["number"], label=label)
        return entry["number"]

    def array_chain(self, obj, label):
        if not isinstance(obj, self.np.ndarray):
            self.errors.append({"where": label, "error": "expected ndarray"})
            return
        chain = []
        seen = set()
        current = obj
        complete = True
        while current is not None:
            if id(current) in seen:
                complete = False
                self.errors.append({"where": label, "error": "cycle in base chain"})
                break
            seen.add(id(current))
            if isinstance(current, self.np.ndarray):
                kind = "array"
                next_obj = current.base
            elif isinstance(current, memoryview):
                kind = "memoryview"
                try:
                    next_obj = current.obj
                except ValueError as exc:
                    self.errors.append({"where": label, "error": error_text(exc)})
                    complete = False
                    next_obj = None
            elif isinstance(current, mmap.mmap):
                kind = "mmap"
                next_obj = None
            else:
                kind = "unknown_base"
                next_obj = None
                complete = False
                self.errors.append({"where": label, "error": "unsupported base type", "type": type(current).__qualname__})
            number = self.capture(current, label + ".base[" + str(len(chain)) + "]", kind)
            chain.append(number)
            if not self.entries[number][0]["weakref_supported"]:
                complete = False
            current = next_obj
        self.event("base_chain", label=label, nodes=chain, complete=complete)

    def snapshot(self, stage):
        rows = []
        for meta, ref in self.entries:
            row = dict(meta)
            if ref is None:
                row["alive"] = "UNKNOWN"
            else:
                obj = ref()
                row["alive"] = obj is not None
                if obj is not None and meta["kind"] in ("soundfile", "file", "mmap"):
                    try:
                        row["closed"] = bool(obj.closed)
                    except Exception as exc:
                        row["closed"] = "UNKNOWN"
                        row["state_error"] = error_text(exc)
                obj = None
            rows.append(row)
        return {"stage": stage, "objects": rows, "event_count": len(self.events), "process_alive": True,
                "gc_enabled": gc.isenabled()}


class FileProxy:
    """Sólo envuelve open del módulo del motor; el motor decide cuándo cerrar."""

    def __init__(self, target, tracker, path):
        self._target = target
        self._tracker = tracker
        self._number = tracker.capture(target, "open", "file", path)

    def __getattr__(self, name):
        return getattr(self._target, name)

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._target)

    def __enter__(self):
        self._target.__enter__()
        return self

    def close(self):
        self._tracker.event("close_attempt", number=self._number, source="close")
        try:
            result = self._target.close()
        except BaseException as exc:
            self._tracker.event("close_error", number=self._number, error=error_text(exc))
            raise
        self._tracker.event("close_return", number=self._number, closed=self._target.closed)
        return result

    def __exit__(self, exc_type, exc, tb):
        self._tracker.event("close_attempt", number=self._number, source="context_exit")
        try:
            result = self._target.__exit__(exc_type, exc, tb)
        except BaseException as close_exc:
            self._tracker.event("close_error", number=self._number, error=error_text(close_exc))
            raise
        self._tracker.event("close_return", number=self._number, closed=self._target.closed)
        return result


def install_instrumentation(engine, sf, tracker):
    original_soundfile = sf.SoundFile
    original_open = open

    class TrackedSoundFile(original_soundfile):
        def __init__(self, *args, **kwargs):
            path = str(args[0] if args else kwargs.get("file"))
            mode = str(args[1] if len(args) > 1 else kwargs.get("mode", "r"))
            tracker.event("soundfile_open_attempt", path=path, mode=mode)
            try:
                super().__init__(*args, **kwargs)
            except BaseException as exc:
                tracker.event("soundfile_open_error", path=path, error=error_text(exc))
                raise
            self._instrument_number = tracker.capture(self, "SoundFile", "soundfile", path)
            tracker.event("soundfile_open_return", number=self._instrument_number, mode=mode)

        def close(self):
            number = getattr(self, "_instrument_number", None)
            tracker.event("soundfile_close_attempt", number=number)
            try:
                result = super().close()
            except BaseException as exc:
                tracker.event("soundfile_close_error", number=number, error=error_text(exc))
                raise
            tracker.event("soundfile_close_return", number=number, closed=self.closed)
            return result

    def tracked_open(path, *args, **kwargs):
        tracker.event("open_attempt", path=str(path), mode=str(args[0] if args else kwargs.get("mode", "r")))
        try:
            target = original_open(path, *args, **kwargs)
        except BaseException as exc:
            tracker.event("open_error", path=str(path), error=error_text(exc))
            raise
        return FileProxy(target, tracker, str(path))

    sf.SoundFile = TrackedSoundFile
    engine.open = tracked_open

    for name in ("read_span", "stft_span", "consensus", "apply_mask"):
        original = getattr(engine, name)

        def wrapper(*args, _original=original, _name=name, **kwargs):
            result = _original(*args, **kwargs)
            if tracker.in_processing:
                tracker.coverage[_name] = tracker.coverage.get(_name, 0) + 1
                arrays = result[:2] if _name == "apply_mask" else (result,)
                for index, array in enumerate(arrays):
                    tracker.array_chain(array, _name + ".return[" + str(index) + "]")
            return result

        setattr(engine, name, wrapper)

    for cls in (engine.FramePlan, engine.OlaStream):
        original_init = cls.__init__

        def init_wrapper(self, *args, _init=original_init, _name=cls.__name__, **kwargs):
            _init(self, *args, **kwargs)
            if tracker.in_processing:
                tracker.coverage[_name] = tracker.coverage.get(_name, 0) + 1
                tracker.capture(self, _name, "owner")
                for attribute in ("window", "win_sq", "carry_y", "carry_w"):
                    value = getattr(self, attribute, None)
                    if isinstance(value, tracker.np.ndarray):
                        tracker.array_chain(value, _name + "." + attribute)

        cls.__init__ = init_wrapper

    for name in ("push", "flush"):
        original = getattr(engine.OlaStream, name)

        def ola_wrapper(self, *args, _original=original, _name=name, **kwargs):
            result = _original(self, *args, **kwargs)
            if tracker.in_processing:
                tracker.coverage["OlaStream." + _name] = tracker.coverage.get("OlaStream." + _name, 0) + 1
                for attribute in ("carry_y", "carry_w"):
                    tracker.array_chain(getattr(self, attribute), "OlaStream." + _name + "." + attribute)
            return result

        setattr(engine.OlaStream, name, ola_wrapper)

    original_processing = engine.run_processing

    def processing_wrapper(*args, **kwargs):
        tracker.in_processing = True
        tracker.event("processing_start")
        try:
            result = original_processing(*args, **kwargs)
        except BaseException as exc:
            tracker.event("processing_exception", error=error_text(exc))
            raise
        else:
            tracker.processing_returned = True
            tracker.event("processing_return")
            tracker.post_processing = tracker.snapshot("after_run_processing_return")
            return result
        finally:
            tracker.in_processing = False

    engine.run_processing = processing_wrapper
    return original_soundfile


def create_fixture(root):
    """PCM16 por aritmética entera, sin RNG ni entradas externas."""
    frames = 8192
    sample_rate = 16000
    samples = {"mix": bytearray(), "vocal": bytearray(), "instrumental": bytearray()}
    for n in range(frames):
        vocal = ((n * 193 + 31) % 12001) - 6000
        instrumental = ((n * 337 + 19) % 10001) - 5000
        for name, value in (("vocal", vocal), ("instrumental", instrumental), ("mix", vocal + instrumental)):
            samples[name].extend(struct.pack("<hh", value, value // 2))
    for name, data in samples.items():
        path = root / (name + ".wav")
        with open(path, "xb") as raw:
            with wave.open(raw, "wb") as output:
                output.setnchannels(2)
                output.setsampwidth(2)
                output.setframerate(sample_rate)
                output.writeframes(data)
    manifest = {"source_mix_file": "mix.wav", "pairs": [{"pair_id": "synthetic", "vocal_path": "vocal.wav", "instrumental_path": "instrumental.wav"}]}
    manifest_path = root / "manifest.json"
    with open(manifest_path, "x", encoding="utf-8") as stream:
        json.dump(manifest, stream, sort_keys=True, indent=2)
        stream.write("\n")
    return manifest_path


def ensure_new_root(path):
    path = Path(path).absolute()
    parent = path.parent.resolve(strict=True)
    if not parent.is_dir():
        raise ValueError("El directorio padre no existe")
    for ancestor in (parent, *parent.parents):
        if (ancestor / ".git").exists():
            raise ValueError("El directorio de ejecución debe estar fuera de un repositorio Git")
    target = parent / path.name
    os.mkdir(target, 0o700)
    return target


def verdicts(tracker, exit_code, collections):
    snapshot = tracker.post_processing
    processing = [r for r in snapshot["objects"] if r["scope"] == "processing"] if snapshot else []
    required = ("FramePlan", "OlaStream", "read_span", "stft_span", "consensus", "apply_mask", "OlaStream.push", "OlaStream.flush")
    events = tracker.events[:snapshot["event_count"]] if snapshot else []
    base_events = [e for e in events if e["event"] == "base_chain"]
    handles = [r for r in processing if r["kind"] == "soundfile"]
    closed = {e["number"] for e in events if e["event"] == "soundfile_close_return" and e["closed"] is True}
    handle_closures_complete = len(handles) >= 5 and all(r["number"] in closed for r in handles)
    error_events = [e for e in events if e["event"] in ("soundfile_open_error", "soundfile_close_error", "open_error", "close_error")]
    problems = (exit_code != 0 or not tracker.processing_returned or collections != 0 or not snapshot or snapshot["gc_enabled"] or tracker.errors or
                error_events or any(not tracker.coverage.get(name) for name in required) or not processing)
    unknown = any(r["alive"] == "UNKNOWN" for r in processing)
    alive = [r["number"] for r in processing if r["alive"] is True]
    # La persistencia es evidencia, no prueba por sí sola que la retención sea indebida.
    fa = "UNKNOWN" if problems or unknown or alive else "PASS_LIMITADO"
    chains_complete = bool(base_events) and all(e["complete"] for e in base_events)
    unexpected_mapping = any(r["kind"] == "mmap" or r["type"].endswith(".memmap") for r in processing)
    fb = "UNKNOWN" if problems or unknown or alive or not chains_complete or not handle_closures_complete or unexpected_mapping else "PASS_LIMITADO"
    return {
        "F-A": {"status": fa, "alive_object_numbers": alive, "scope": "objetos capturados durante run_processing; no todas las asignaciones"},
        "F-B": {"status": fb, "scope": "cadenas base capturadas y handles SoundFile en run_processing", "memmap_mmap": "UNKNOWN" if unexpected_mapping else "NO_OBSERVADO", "chains_complete": chains_complete, "handle_closures_complete": handle_closures_complete},
        "comparison_eligible_fa": not problems and not unknown,
        "comparison_eligible_fb": not problems and not unknown and chains_complete and not unexpected_mapping,
        "global_engine_status": "UNKNOWN",
    }


def live_keys(report, backing_only=False):
    rows = report["observation"]["after_processing"]["objects"]
    counts = {}
    result = set()
    for row in rows:
        if row["scope"] != "processing":
            continue
        label = (row["label"], row["kind"], row["type"])
        ordinal = counts.get(label, 0)
        counts[label] = ordinal + 1
        backing = row["kind"] in ("array", "memoryview", "mmap") or (row["kind"] == "soundfile" and row.get("closed") is False)
        if row["alive"] is True and (not backing_only or backing):
            result.add((*label, ordinal))
    return result


def compare_runs(report, path):
    with open(path, "r", encoding="utf-8") as stream:
        previous = json.load(stream)
    fields = ("python", "platform", "machine", "numpy", "soundfile", "libsndfile", "scipy")
    inputs = ("manifest.json", "mix.wav", "vocal.wav", "instrumental.wav")
    if (previous.get("schema") != report["schema"] or previous.get("execution") != "COMPLETED"
            or report["execution"] != "COMPLETED" or previous.get("engine", {}).get("sha256") != report["engine"].get("sha256")
            or previous.get("harness_sha256") != report["harness_sha256"]
            or any(previous.get("environment", {}).get(k) != report["environment"].get(k) for k in fields)
            or any(not isinstance(report["file_sha256"].get(k), str) or previous.get("file_sha256", {}).get(k) != report["file_sha256"].get(k) for k in inputs)
            or previous.get("observation", {}).get("coverage") != report.get("observation", {}).get("coverage")):
        raise ValueError("El informe anterior no corresponde al mismo motor, harness, entorno, fixture y cobertura")
    matches = {}
    for case, backing_only in (("F-A", False), ("F-B", True)):
        flag = "comparison_eligible_fa" if case == "F-A" else "comparison_eligible_fb"
        if previous.get("verdicts", {}).get(flag) and report["verdicts"].get(flag):
            common = sorted(live_keys(previous, backing_only) & live_keys(report, backing_only))
            if common:
                report["verdicts"][case]["status"] = "FAIL"
                matches[case] = [list(key) for key in common]
    return {"previous_report": str(path), "previous_report_sha256": sha256_file(path), "repeated_live_captures": matches,
            "limitation": "Coincidencia por etiqueta y ordinal, no identidad de objeto entre procesos; el informe anterior no está autenticado."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, help="Motor v3 cuyo SHA256 se verificará")
    parser.add_argument("--run-dir", required=True, help="Directorio nuevo fuera de repositorios")
    parser.add_argument("--confirm-report", help="Informe previo independiente para contrastar retenciones")
    args = parser.parse_args()
    root = ensure_new_root(args.run_dir)
    report = {"schema": "sdv-sdi-f-ab-v3/1", "engine": {"requested_path": args.engine, "expected_sha256": EXPECTED_ENGINE_SHA256},
              "harness_sha256": sha256_file(Path(__file__).resolve()),
              "environment": {"python": sys.version, "platform": platform.platform(), "machine": platform.machine()},
              "execution": "NOT_EXECUTED", "verdicts": {"F-A": {"status": "NOT_EXECUTED"}, "F-B": {"status": "NOT_EXECUTED"}},
              "limitations": ["No demuestra ausencia global de referencias, ciclos o recursos.", "No cubre asignaciones internas de NumPy, todas las rutas ni fallos inyectados.", "No observa todos los cierres o recursos internos de bibliotecas.", "El estado de una referencia débil no prueba ausencia global de aliases o recursos nativos."]}
    gc_was_enabled = gc.isenabled()
    collections = []
    tracker = None
    sf = None
    original_sf = None
    exit_code = None
    stdout = io.StringIO()
    stderr = io.StringIO()
    try:
        engine_path = Path(args.engine).resolve(strict=True)
        engine_hash = sha256_file(engine_path)
        report["engine"].update({"path": str(engine_path), "sha256": engine_hash})
        if engine_hash != EXPECTED_ENGINE_SHA256:
            raise ValueError("SHA256 del motor no coincide con el baseline inspeccionado")
        import numpy as np
        import soundfile as sf
        report["environment"].update({"numpy": np.__version__, "soundfile": sf.__version__, "libsndfile": sf.__libsndfile_version__})
        try:
            import scipy
            report["environment"]["scipy"] = scipy.__version__
        except ImportError:
            report["environment"]["scipy"] = "NOT_AVAILABLE"
        manifest = create_fixture(root)
        engine_bytes = engine_path.read_bytes()
        if hashlib.sha256(engine_bytes).hexdigest() != engine_hash:
            raise RuntimeError("El motor cambió durante la lectura")
        engine = types.ModuleType("baseline_v3_instrumented")
        engine.__file__ = str(engine_path)
        exec(compile(engine_bytes, str(engine_path), "exec"), engine.__dict__)
        tracker = Tracker(np)
        original_sf = install_instrumentation(engine, sf, tracker)
        gc.disable()

        def gc_callback(phase, info):
            if phase == "start":
                collections.append({"generation": info.get("generation")})

        gc.callbacks.append(gc_callback)
        argv = ["--manifest", str(manifest), "--out", str(root), "--branch", "normal", "--n-fft", "1024", "--hop", "256", "--chunk-frames", "4", "--allow-misaligned", "--quiet"]
        report["engine_argv"] = argv
        report["execution"] = "STARTED"
        try:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exit_code = engine.main(argv)
        finally:
            try:
                final = tracker.snapshot("after_main_return_or_exception")
                report["observation"] = {"after_processing": tracker.post_processing, "after_main": final,
                                         "events": tracker.events, "coverage": tracker.coverage, "instrumentation_errors": tracker.errors,
                                         "gc_collections": collections, "gc_disabled_during_observation": not gc.isenabled()}
                report["exit_code"] = exit_code
                report["verdicts"] = verdicts(tracker, exit_code, len(collections))
            finally:
                gc.callbacks.remove(gc_callback)
        report["execution"] = "COMPLETED" if exit_code == 0 else "ENGINE_ERROR"
    except BaseException as exc:
        report["execution"] = "ERROR"
        report["exception"] = {**error_text(exc), "traceback": traceback.format_exc()}
        if tracker is not None:
            report["verdicts"] = {"F-A": {"status": "UNKNOWN"}, "F-B": {"status": "UNKNOWN"}, "global_engine_status": "UNKNOWN"}
    finally:
        if original_sf is not None:
            sf.SoundFile = original_sf
        if gc_was_enabled:
            gc.enable()
        report["stdout"] = stdout.getvalue()
        report["stderr"] = stderr.getvalue()
        hashes = {}
        for directory, _, files in os.walk(root):
            for filename in sorted(files):
                file_path = Path(directory) / filename
                if file_path.name != "harness_report.json" and file_path.is_file():
                    try:
                        hashes[str(file_path.relative_to(root))] = sha256_file(file_path)
                    except OSError as exc:
                        hashes[str(file_path.relative_to(root))] = {"error": error_text(exc)}
        report["file_sha256"] = hashes
        if any(not isinstance(value, str) for value in hashes.values()):
            report["verdicts"] = {"F-A": {"status": "UNKNOWN"}, "F-B": {"status": "UNKNOWN"}, "global_engine_status": "UNKNOWN"}
        if args.confirm_report:
            try:
                report["comparison"] = compare_runs(report, Path(args.confirm_report))
            except Exception as exc:
                report["comparison"] = {"error": error_text(exc)}
                report["execution"] = "ERROR"
                report["verdicts"] = {"F-A": {"status": "UNKNOWN"}, "F-B": {"status": "UNKNOWN"}, "global_engine_status": "UNKNOWN"}
        report_path = root / "harness_report.json"
        with open(report_path, "x", encoding="utf-8") as output:
            json.dump(report, output, indent=2, ensure_ascii=False, sort_keys=True)
            output.write("\n")
    print("Informe:", report_path)
    for case in ("F-A", "F-B"):
        print(case + ":", report["verdicts"].get(case, {}).get("status", "UNKNOWN"))
    if report["stderr"]:
        print(report["stderr"], file=sys.stderr, end="")
    if "exception" in report:
        print(report["exception"]["traceback"], file=sys.stderr, end="")
    if "error" in report.get("comparison", {}):
        print("Error de comparación:", report["comparison"]["error"], file=sys.stderr)
    if report["execution"] != "COMPLETED":
        return 1
    return 2 if any(report["verdicts"][case]["status"] == "FAIL" for case in ("F-A", "F-B")) else 0


if __name__ == "__main__":
    sys.exit(main())
