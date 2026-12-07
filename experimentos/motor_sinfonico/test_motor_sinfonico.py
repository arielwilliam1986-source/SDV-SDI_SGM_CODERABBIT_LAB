"""Pruebas sintéticas reproducibles; no usan archivos musicales."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def evidence(self):
        result = self.cli("diagnosticar")
        self.assertEqual(result.returncode, 0, result.stderr)
        diag = json.loads(result.stdout)
        self.assertEqual(diag["estado_alineacion"], "UNKNOWN")
        evidence = diag["plantilla_evidencia_externa"]
        evidence.update(metodo="Construcción muestra a muestra", referencia="Fixture determinista")
        for guide in evidence["guias"].values():
            guide["desplazamiento_L_R"] = [0, 0]
        path = self.root / "evidencia.json"
        path.write_text(json.dumps(evidence), encoding="utf-8")
        return path, diag

    def execute(self, evidence, profile, *options):
        result = self.cli("ejecutar", "--perfil", profile, "--evidencia", evidence, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = Path(result.stdout.strip())
        self.assertEqual(out.parent, self.root)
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
        evidence, diag = self.evidence()
        windows = diag["observaciones"]["karaoke/1"]
        self.assertEqual(len(windows), 24)
        self.assertGreater(windows[-1]["inicio"], 30 * motor.RATE)
        self.assertEqual([windows[-1][c]["lag_muestras"] for c in ("L", "R")], [0, 0])

        def fraction(a):
            a = np.asarray(a)
            return a**POWER / (a**POWER + (1-a)**POWER)

        expected_base = np.mean([fraction(a) for a in self.scales], axis=0)
        observed = {}
        for profile in ("base-sola", "denso-duro", "voces-multiples"):
            out, report = self.execute(evidence, profile)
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
        evidence, _ = self.evidence()
        before = {p.name: motor.sha256(p) for p in self.root.iterdir()}
        _, default = self.execute(evidence, "voces-multiples")
        _, explicit = self.execute(evidence, "voces-multiples", "--estimador-base", "M0")
        for stem in ("SDV", "SDI"):
            key = "sha256_muestras_f32le"
            self.assertEqual(default["salidas"][stem][key], explicit["salidas"][stem][key])
        out, m1 = self.execute(evidence, "voces-multiples", "--estimador-base", "M1")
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
        evidence, _ = self.evidence()
        first, report = self.execute(evidence, "base-sola")
        second, repeat = self.execute(evidence, "base-sola")
        self.assertNotEqual(first, second)
        self.assertEqual(report["entradas"]["sub-roformer/vocal"]["formato"], "FLAC")
        for stem in ("SDV", "SDI"):
            key = "sha256_muestras_f32le"
            self.assertEqual(report["salidas"][stem][key], repeat["salidas"][stem][key])
        self.assertTrue((first / "Björk - Jóga.v2 (SDV).wav").exists())

    def test_stale_or_contradicted_alignment(self):
        mix, data = self.fixture(65536)
        evidence, _ = self.evidence()
        guide = self.root / data["karaoke"][0]["archivo"]
        signal = mix * [.8, .2]
        signal[1:, 1] = signal[:-1, 1]
        signal[0, 1] = 0
        sf.write(guide, signal, motor.RATE, subtype="FLOAT")
        run = ["ejecutar", "--perfil", "voces-multiples", "--evidencia", evidence]
        result = self.cli(*run)
        self.assertEqual(result.returncode, 1)
        self.assertIn("SHA-256", result.stderr)
        self.evidence()
        result = self.cli(*run)
        self.assertEqual(result.returncode, 1)
        self.assertIn("indicio de retardo o polaridad opuesta en R", result.stderr)
        self.assertFalse(any(self.root.glob("SDV_SDI_*")))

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
