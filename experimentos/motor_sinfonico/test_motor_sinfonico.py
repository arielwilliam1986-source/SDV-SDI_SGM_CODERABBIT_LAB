"""Pruebas sintéticas reproducibles; no usan archivos musicales."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

import motor_sinfonico as motor
from mascaras import MODELS, POWER, consensus

SCRIPT = Path(motor.__file__).resolve()


class MotorTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="audio sintético ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "Entradas de prueba.json"

    def fixture(self, frames=8193):
        mix = np.random.default_rng(291).uniform(-.35, .35, (frames, 2)).astype(np.float32)
        mix[-1] = [1.75, -2.5]
        mix[0] = [.7, -.6]
        data = {"esquema": 1, "base": {}}

        def write(name, signal, support=False):
            path = self.root / (name + ".wav")
            sf.write(path, signal, motor.RATE, subtype="FLOAT")
            result = {"archivo": path.name, "modelo": name, "servicio": "sintético", "version": "1"}
            if support:
                result["modo"] = "extract-vocals-first"
            return result

        data["mix"] = write("Elis - Die Stadt", mix)
        self.scales = []
        for idx, name in enumerate(MODELS):
            scales = np.array([.19 + .03 * idx, .81 - .03 * idx])
            self.scales.append(scales)
            data["base"][name] = {"vocal": write(name + " v", mix * scales),
                                 "instrumental": write(name + " i", mix * (1 - scales))}
        data["reverb"] = [write("reverb Instrument", mix * [.61, .43], True)]
        data["karaoke"] = [write("karaoke Vocals Full", mix * [.8, .2], True)]
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        return mix, data

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--carpeta", str(self.root),
                               "--manifiesto", str(self.manifest), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def execute(self, profile, *options):
        result = self.cli("ejecutar", "--perfil", profile, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = Path(result.stdout.strip())
        self.assertTrue(out.is_relative_to(self.root / motor.RESULTS_DIR))
        title = Path(json.loads(self.manifest.read_text(encoding="utf-8"))["mix"]["archivo"]).stem
        expected = {stem: f"{title} ({stem}).wav" for stem in ("SDV", "SDI")}
        self.assertEqual(set(p.name for p in out.iterdir()), {*expected.values(), "procedencia.json"})
        report = json.loads((out / "procedencia.json").read_text())
        for stem in expected:
            self.assertEqual(report["salidas"][stem]["archivo"], expected[stem])
        return out, report

    def test_full_song_cli_profiles_and_float32(self):
        frames = 32 * motor.RATE + 17
        mix, _ = self.fixture(frames)

        def fraction(a):
            a = np.asarray(a)
            return a**POWER / (a**POWER + (1-a)**POWER)

        expected_base = np.mean([fraction(a) for a in self.scales], axis=0)
        observed = {}
        for profile in ("base-sola", "denso-duro", "voces-multiples"):
            out, report = self.execute(profile)
            v, i = [sf.read(out / report["salidas"][s]["archivo"], dtype="float64")[0]
                    for s in ("SDV", "SDI")]
            for stem in ("SDV", "SDI"):
                output = out / report["salidas"][stem]["archivo"]
                info = sf.info(output)
                self.assertEqual((info.frames, info.samplerate, info.channels, info.format, info.subtype),
                                 (frames, motor.RATE, 2, "WAV", "FLOAT"))
                self.assertEqual(report["salidas"][stem]["sha256"], motor.sha256(output))
            for name, signal in (("SDV", v), ("SDI", i)):
                digest = hashlib.sha256(signal.astype("<f4").tobytes()).hexdigest()
                self.assertEqual(report["salidas"][name]["sha256_muestras_f32le"], digest)
            weights = {"base-sola": (0., 0.), "denso-duro": (.25, .25),
                       "voces-multiples": (.25, 1/3)}
            rv, ka = weights[profile]
            expected_v = (1-rv)*expected_base + rv*(1-fraction([.61, .43]))
            expected_i = (1-ka)*(1-expected_base) + ka*(1-fraction([.8, .2]))
            np.testing.assert_allclose(v, mix * expected_v, atol=4e-6, rtol=0)
            np.testing.assert_allclose(i, mix * expected_i, atol=4e-6, rtol=0)
            residual = mix-v-i
            np.testing.assert_allclose(np.sqrt(np.mean(residual**2, axis=0)),
                                       report["metricas_por_canal"]["residual"]["rms_L_R"], atol=1e-15)
            self.assertEqual(motor.sha256(self.root / "Elis - Die Stadt.wav"),
                             report["entradas"]["mix"]["sha256"])
            self.assertGreater(abs(v[-1, 1]), 1)
            observed[profile] = (out, report)
        a, b = observed["denso-duro"][1]["salidas"], observed["voces-multiples"][1]["salidas"]
        self.assertEqual(a["SDV"]["sha256_muestras_f32le"], b["SDV"]["sha256_muestras_f32le"])
        self.assertNotEqual(a["SDI"]["sha256_muestras_f32le"], b["SDI"]["sha256_muestras_f32le"])

    def test_m1_cli_with_supports_and_unchanged_sources(self):
        mix, _ = self.fixture(32 * motor.HOP + 17)
        before = {p.name: motor.sha256(p) for p in self.root.iterdir()}
        _, default = self.execute("voces-multiples")
        _, explicit = self.execute("voces-multiples", "--estimador-base", "M0")
        for stem in ("SDV", "SDI"):
            key = "sha256_muestras_f32le"
            self.assertEqual(default["salidas"][stem][key], explicit["salidas"][stem][key])
        out, m1 = self.execute("voces-multiples", "--estimador-base", "M1")
        self.assertEqual(m1["estimador_base"], "M1")
        self.assertEqual(m1["parametros"], default["parametros"])
        self.assertEqual(m1["entradas"], default["entradas"])
        self.assertNotEqual(m1["salidas"]["SDV"]["sha256_muestras_f32le"],
                            default["salidas"]["SDV"]["sha256_muestras_f32le"])
        v, i = [sf.read(out / m1["salidas"][stem]["archivo"], dtype="float64")[0]
                for stem in ("SDV", "SDI")]
        for stem in ("SDV", "SDI"):
            info = sf.info(out / m1["salidas"][stem]["archivo"])
            self.assertEqual((info.frames, info.samplerate, info.channels, info.format, info.subtype),
                             (len(mix), motor.RATE, 2, "WAV", "FLOAT"))
        np.testing.assert_allclose(np.sqrt(np.mean((mix-v-i)**2, axis=0)),
                                   m1["metricas_por_canal"]["residual"]["rms_L_R"], atol=1e-15)
        self.assertEqual(before, {name: motor.sha256(self.root / name) for name in before})

    def complete_layout(self):
        mix, data = self.fixture(1025)
        for group, letters, active, folder in (
                ("reverb", ("A", "B", "D"), "B", "Stems Masks Reverb Removal"),
                ("karaoke", ("C", "E", "D"), "E", "Stems Masks MVSep Karaoke")):
            spec = data[group][0]
            data[group] = {active: spec}
            for letter in letters:
                if letter != active:
                    name = f"{group} [{letter}].wav"
                    sf.write(self.root / name, -mix, motor.RATE, subtype="FLOAT")
                    data[group][letter] = dict(spec, archivo=name)
            (self.root / folder).mkdir()
            for info in data[group].values():
                original = self.root / info["archivo"]
                relative = Path(folder) / original.name
                original.rename(self.root / relative)
                info["archivo"] = str(relative)
        folder = self.root / "Stems Masks Simples"
        folder.mkdir()
        for pair in data["base"].values():
            for info in pair.values():
                original = self.root / info["archivo"]
                original.rename(folder / original.name)
                info["archivo"] = str(Path(folder.name) / original.name)
        data["esquema"] = 2
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        return data

    def test_complete_layout_matches_legacy_for_both_estimators(self):
        data = self.complete_layout()
        result = self.cli("diagnosticar")
        self.assertEqual(result.returncode, 0, result.stderr)
        diag = json.loads(result.stdout)
        self.assertEqual(len(diag["entradas"]), 15)
        expected = {"reverb/A": "restored", "reverb/B": "instrumental",
                    "reverb/D": "no-reverb-vocal", "karaoke/C": "vocals-back",
                    "karaoke/E": "vocals-full", "karaoke/D": "vocals-lead"}
        for role, component in expected.items():
            self.assertEqual(diag["entradas"][role]["componente"], component)
        self.assertNotIn("plantilla_evidencia_externa", diag)
        destination = self.root / motor.RESULTS_DIR / "Comparación"
        destination.mkdir(parents=True)
        sentinel = destination / "resultado anterior.wav"
        sentinel.write_bytes(b"conservar")
        sources = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        result_paths, current = {}, {}
        for estimator in ("M0", "M1"):
            path, report = self.execute("voces-multiples", "--estimador-base", estimator,
                                        "--variante-auxiliar", "historico",
                                        "--salida", destination if estimator == "M0"
                                        else destination.relative_to(self.root))
            self.assertEqual(path.parent, destination)
            self.assertTrue(path.name.startswith(f"{estimator}_"))
            self.assertEqual(report["directorio_salida"], str(path))
            self.assertEqual(report["estimador_base"], estimator)
            self.assertEqual({role: {k: v for k, v in meta.items() if k != "uso"}
                              for role, meta in report["entradas"].items()}, diag["entradas"])
            result_paths[estimator], current[estimator] = path, report
        prior = {p: p.read_bytes() for path in result_paths.values() for p in path.iterdir()}
        repeat, _ = self.execute("voces-multiples", "--estimador-base", "M1",
                                 "--salida", destination)
        self.assertNotEqual(repeat, result_paths["M1"])
        self.assertTrue(all(p.read_bytes() == raw for p, raw in prior.items()))
        self.assertEqual(sources, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()
                                   and (not p.is_relative_to(self.root / motor.RESULTS_DIR)
                                        or p == sentinel)})
        data.update(esquema=1, reverb=[data["reverb"]["B"]], karaoke=[data["karaoke"]["E"]])
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        for estimator in ("M0", "M1"):
            _, legacy = self.execute("voces-multiples", "--estimador-base", estimator)
            for stem in ("SDV", "SDI"):
                key = "sha256_muestras_f32le"
                self.assertEqual(current[estimator]["salidas"][stem][key], legacy["salidas"][stem][key])
            self.assertEqual(current[estimator]["metricas_por_canal"], legacy["metricas_por_canal"])

    def test_complete_layout_rejects_missing_and_incorrect_roles(self):
        original = json.dumps(self.complete_layout())
        for group, missing, wrong in (("reverb", "D", "C"), ("karaoke", "E", "B"),
                                      ("base", "sub-roformer", "multichannel")):
            for replace in (False, True):
                data = json.loads(original)
                spec = data[group].pop(missing)
                if replace:
                    data[group][wrong] = spec
                with self.subTest(group=group, replace=replace):
                    self.manifest.write_text(json.dumps(data), encoding="utf-8")
                    result = self.cli("diagnosticar")
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("roles" if group != "base" else "Sub Roformer", result.stderr)
        data = json.loads(original)
        data["reverb"]["D"]["archivo"] = data["reverb"]["A"]["archivo"]
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        result = self.cli("diagnosticar")
        self.assertEqual(result.returncode, 1)
        self.assertIn("más de un rol", result.stderr)

    def test_output_rejects_input_folders_and_escape(self):
        self.complete_layout()
        reserved = self.root / motor.RESULTS_DIR
        reserved.mkdir()
        alias = reserved / "escape"
        alias.symlink_to(self.root / "Stems Masks Simples", target_is_directory=True)
        for destination in (".", "../fuera", "Stems Masks Simples", "Stems Masks Reverb Removal",
                            alias):
            with self.subTest(destination=destination):
                result = self.cli("ejecutar", "--perfil", "base-sola",
                                  "--salida", destination)
                self.assertEqual(result.returncode, 1)
                self.assertIn("La salida debe estar dentro", result.stderr)
        self.assertEqual(list(reserved.iterdir()), [alias])
        self.assertFalse(list(self.root.rglob("*.pendiente")))

    def test_fresh_folders_for_same_profile(self):
        _, data = self.fixture(1)
        mix = self.root / data["mix"]["archivo"]
        mix_signal, mix_rate = sf.read(mix, always_2d=True)
        data["mix"]["archivo"] = "Björk - Jóga.v2.FLAC"
        sf.write(self.root / data["mix"]["archivo"], np.clip(mix_signal, -.9, .9),
                 mix_rate, format="FLAC", subtype="PCM_24")
        spec = data["base"]["sub-roformer"]["vocal"]
        signal, rate = sf.read(self.root / spec["archivo"])
        spec["archivo"] = "guía sub-roformer.flac"
        sf.write(self.root / spec["archivo"], np.clip(signal, -.9, .9), rate, subtype="PCM_24")
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        first, report = self.execute("base-sola")
        second, repeat = self.execute("base-sola")
        self.assertNotEqual(first, second)
        self.assertEqual(report["entradas"]["sub-roformer/vocal"]["formato"], "FLAC")
        for stem in ("SDV", "SDI"):
            key = "sha256_muestras_f32le"
            self.assertEqual(report["salidas"][stem][key], repeat["salidas"][stem][key])
        self.assertTrue((first / "Björk - Jóga.v2 (SDV).wav").exists())

    def test_no_alignment_gate(self):
        mix, data = self.fixture(4097)
        guide = self.root / data["karaoke"][0]["archivo"]
        signal = np.zeros_like(mix)
        signal[1:] = -mix[:-1]
        sf.write(guide, signal, motor.RATE, subtype="FLOAT")
        _, report = self.execute("voces-multiples")
        self.assertEqual(report["entradas"]["karaoke/1"]["sha256"], motor.sha256(guide))
        for key in ("evidencia", "evidencia_sha256", "observaciones_alineacion"):
            self.assertNotIn(key, report)

    def test_entry_and_manifest_mutations_still_detected(self):
        _, data = self.fixture(1025)
        for path in (self.manifest, self.root / data["karaoke"][0]["archivo"]):
            entries, _, digest = motor.inventory(self.root, self.manifest)
            content = path.read_bytes()
            try:
                path.write_bytes(content + b" ")
                with self.assertRaisesRegex(ValueError, "cambió"):
                    motor.assert_unchanged(entries, self.manifest, digest)
            finally:
                path.write_bytes(content)

    def test_schema2_active_auxiliaries_for_m0_and_m1(self):
        data = self.complete_layout()
        # El impulso está en las primeras tres ventanas, fuera de la cuarta.
        frames, impulse = 1025, 512
        mix = np.zeros((frames, 2))
        mix[impulse] = [1., -.75]
        scales = np.array([[.125, .875], [.25, .75], [.375, .625], [.75, .5]])

        def write(info, signal):
            sf.write(self.root / info["archivo"], signal, motor.RATE, subtype="FLOAT")

        def q(a):
            a = np.asarray(a)
            return a**POWER / (a**POWER + (1-a)**POWER)

        # Oráculos escalares: no invocan las funciones de máscara del motor.
        logits = np.log(scales / (1-scales))
        distances = np.abs(logits - np.median(logits, axis=0))
        weights = 1 / (1 + distances)
        center = (logits * weights).sum(axis=0) / weights.sum(axis=0)
        bases = {"M0": q(scales).mean(axis=0), "M1": 1 / (1 + np.exp(-POWER*center))}
        counts_per_frame = motor.FFT // 2 + 1
        valid = 3 * counts_per_frame
        cells = 4 * counts_per_frame
        previous_left = {}

        for partial in (False, True):
            source = mix.copy()
            if partial:
                source[:, 1] = 0
            write(data["mix"], source)
            for model, scale in zip(MODELS, scales, strict=True):
                write(data["base"][model]["vocal"], source * scale)
                write(data["base"][model]["instrumental"], source * (1-scale))
            # Incluso cuando X_R=0, B/E tienen energía en R, pero A-D/C+D no.
            for group, letter, signal in (
                ("reverb", "B", mix * [.625, .5]),
                ("reverb", "A", source * [.625, .5]),
                ("reverb", "D", source * [.25, .125]),
                ("karaoke", "E", mix * [.75, .25]),
                ("karaoke", "C", source * [.125, .125]),
                ("karaoke", "D", source * [.375, .5]),
            ):
                write(data[group][letter], signal)

            for estimator, base in bases.items():
                for variant in ("S", "M"):
                    for policy in ("estricta", "renormalizada"):
                        case = (estimator, variant, policy)
                        with self.subTest(case=case, partial=partial):
                            out, report = self.execute(
                                "denso-duro", "--estimador-base", estimator,
                                "--variante-auxiliar", variant, "--politica-cobertura", policy)
                            self.assertEqual(report["esquema_entradas"], 2)
                            self.assertEqual(report["estimador_base"], estimator)
                            self.assertEqual(report["variante_auxiliar"], variant)
                            self.assertEqual(report["politica_cobertura"], policy)
                            self.assertEqual(len(report["entradas"]), 15)

                            for stem, keep, first, second in (
                                ("SDV", base, np.array([.625, .5]), np.array([.375, .375])),
                                ("SDI", 1-base, np.array([.75, .25]), np.array([.5, .625])),
                            ):
                                support = (q((first+second)/2) if variant == "S"
                                           else (q(first)+q(second))/2)
                                signal, _ = sf.read(out / report["salidas"][stem]["archivo"])
                                expected = source * (.75*keep + .25*(1-support))
                                np.testing.assert_allclose(signal, expected, atol=4e-6, rtol=0)
                                # Cambiar solo R no puede alterar ninguna muestra de L.
                                if partial:
                                    np.testing.assert_array_equal(
                                        signal[:, 0], previous_left[case, stem])
                                    np.testing.assert_array_equal(signal[:, 1], 0.)
                                else:
                                    previous_left[case, stem] = signal[:, 0].copy()

                            for group in ("reverb", "karaoke"):
                                for channel in ("L", "R"):
                                    entry = report["cobertura_auxiliar"][group][channel]
                                    only_first = partial and channel == "R"
                                    both = 0 if only_first else valid
                                    support_count = both if policy == "estricta" else valid
                                    expected_counts = {"primera": valid, "segunda": both,
                                                       "interseccion": both, "apoyo": support_count}
                                    if variant == "S":
                                        expected_counts["media_compleja_S"] = support_count
                                    self.assertEqual(set(entry), {"N", *expected_counts})
                                    self.assertEqual(entry["N"], cells)
                                    for metric, count in expected_counts.items():
                                        self.assertEqual(entry[metric], {
                                            "celdas": count, "porcentaje": 100 * count / cells})

    def test_schema2_rejects_mixed_models(self):
        data = self.complete_layout()
        data["reverb"]["D"]["modelo"] = "modelo diferente"
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        result = self.cli("ejecutar", "--perfil", "base-sola")
        self.assertEqual(result.returncode, 1)
        self.assertIn("compartir modelo", result.stderr)

    def test_weight_zero_against_pinned_motor_per_stem_and_estimator(self):
        self.complete_layout()
        revision = "d163d135f3f5fb364b2570e1262419ca9124a0ac"
        reference = ModuleType("motor_base_auditado")
        content = subprocess.check_output([
            "git", "show", revision + ":experimentos/motor_sinfonico/motor_sinfonico.py"
        ], cwd=SCRIPT.parent)
        exec(compile(content, f"{revision}:motor_sinfonico.py", "exec"), reference.__dict__)
        entries, frames, _ = motor.inventory(self.root, self.manifest)
        old_entries, _, _ = reference.inventory(self.root, self.manifest)

        def samples(folder, stem):
            return sf.read(folder / (stem + ".pendiente"), dtype="float32")[0].astype("<f4").tobytes()

        for label, estimator in (("M0", motor.consensus), ("M1", motor.own_consensus)):
            previous = self.root / f"anterior-{label}"
            previous.mkdir()
            reference.render(previous, old_entries, frames, (0, 0), estimator=estimator)
            for variant in ("S", "M"):
                for weights, stems, active_groups in (
                    ((0, 0), ("SDV", "SDI"), ()),
                    ((0, 1/3), ("SDV",), ("karaoke",)),
                    ((.25, 0), ("SDI",), ("reverb",)),
                ):
                    with self.subTest(estimator=label, variant=variant, weights=weights):
                        current = Path(tempfile.mkdtemp(dir=self.root))
                        with patch.object(motor, "representations", wraps=motor.representations) as calls:
                            motor.render(current, entries, frames, weights, estimator=estimator,
                                         variant=variant, policy="renormalizada")
                        self.assertEqual({call.args[0] for call in calls.call_args_list},
                                         set(active_groups))
                        for stem in stems:
                            expected, actual = samples(previous, stem), samples(current, stem)
                            self.assertEqual(actual, expected)
                            self.assertEqual(hashlib.sha256(actual).hexdigest(),
                                             hashlib.sha256(expected).hexdigest())

    def test_reject_bad_geometry_and_nonfinite(self):
        mix, data = self.fixture()
        guide = self.root / data["reverb"][0]["archivo"]
        for signal, rate, pattern in (
            (mix[:, 0], motor.RATE, "estéreo"), (mix, 48000, "44.100"),
            (mix[1:], motor.RATE, "mismo número"),
            (np.full_like(mix, np.nan), motor.RATE, "NaN")):
            sf.write(guide, signal, rate, subtype="FLOAT")
            result = self.cli("diagnosticar")
            self.assertEqual(result.returncode, 1)
            self.assertIn(pattern, result.stderr)
        sf.write(guide, mix, motor.RATE, subtype="ULAW", format="WAV")
        result = self.cli("diagnosticar")
        self.assertEqual(result.returncode, 1)
        self.assertIn("sin pérdida real", result.stderr)

    def test_bounded_render_and_block_edges(self):
        self.fixture(3 * motor.CHUNK * motor.HOP + 11)
        entries, frames, _ = motor.inventory(self.root, self.manifest)
        original = motor.read_span
        result = []
        for chunk in (7, 32):
            folder = self.root / str(chunk)
            folder.mkdir()

            def read(handle, start, end):
                self.assertLessEqual(end - start, (chunk - 1)*motor.HOP + motor.FFT)
                self.assertLess(end - start, frames)
                return original(handle, start, end)

            with patch.object(motor, "read_span", side_effect=read) as calls:
                motor.render(folder, entries, frames, (.25, 1/3), chunk)
                self.assertGreater(calls.call_count, len(entries))
            result.append([sf.read(folder / (name + ".pendiente"))[0] for name in ("SDV", "SDI")])
        np.testing.assert_allclose(result[0], result[1], atol=1e-7, rtol=0)

    def test_missing_evidence_in_single_bin(self):
        base, valid = consensus(iter([(np.array([1., 0.]), np.zeros(2)),
                                      (np.zeros(2), np.zeros(2))]))
        np.testing.assert_array_equal(base, [1., .5])
        np.testing.assert_array_equal(valid, [True, False])


if __name__ == "__main__":
    unittest.main(verbosity=2)
