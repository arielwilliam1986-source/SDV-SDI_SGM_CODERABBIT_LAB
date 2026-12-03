#!/usr/bin/env python3
# Pruebas generadas por CodeRabbit; los datos se crean en un directorio temporal.
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from motor_comun import run


class EnginesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sr = 16000
        t = np.arange(8192) / self.sr
        self.v = np.column_stack([.2*np.sin(2*np.pi*375*t), .11*np.sin(2*np.pi*375*t+.4)])
        self.i = np.column_stack([.3*np.sin(2*np.pi*1750*t), .23*np.sin(2*np.pi*1750*t-.2)])
        self.mix = self.v + self.i
        for name, data in (("mix", self.mix), ("v", self.v), ("i", self.i)):
            sf.write(str(self.root / (name + ".wav")), data, self.sr, subtype="FLOAT")
        self.pairs = [(self.root/"v.wav", self.root/"i.wav")]

    def tearDown(self):
        self.tmp.cleanup()

    def check_engine(self, engine):
        out = self.root / engine
        report = run(engine, self.root/"mix.wav", self.pairs, out, n_fft=1024, chunk_frames=7)
        v, sr = sf.read(str(out/"SDV.wav"), always_2d=True)
        i, _ = sf.read(str(out/"SDI.wav"), always_2d=True)
        mix, _ = sf.read(str(self.root/"mix.wav"), always_2d=True)
        self.assertEqual((sr, v.shape, i.shape), (self.sr, self.mix.shape, self.mix.shape))
        self.assertLess(np.max(np.abs(v + i - mix)), 1e-6)
        self.assertGreater(report["metrics"]["reconstruction_snr_db"], 120.0)
        separation_snr = 10*math.log10(np.square(self.v).sum()/np.square(v-self.v).sum())
        self.assertGreater(separation_snr, 15.0)
        data = json.loads((out/"procedencia.json").read_text())
        self.assertEqual(data["engine"], engine)
        self.assertEqual(data["input_mix"]["channels"], 2)
        self.assertEqual(len(data["guide_pairs"]), 1)
        self.assertEqual(len(data["outputs"]["SDV"]["sha256"]), 64)

    def test_fusion_reconstruction_and_known_sources(self):
        self.check_engine("fusion")

    def test_propio_reconstruction_and_known_sources(self):
        self.check_engine("propio")

    def test_chunk_independence(self):
        for engine in ("fusion", "propio"):
            with self.subTest(engine=engine):
                a, b = self.root/(engine+"_a"), self.root/(engine+"_b")
                run(engine, self.root/"mix.wav", self.pairs, a, n_fft=1024, chunk_frames=1)
                run(engine, self.root/"mix.wav", self.pairs, b, n_fft=1024, chunk_frames=19)
                for name in ("SDV.wav", "SDI.wav"):
                    x, _ = sf.read(str(a/name), always_2d=True)
                    y, _ = sf.read(str(b/name), always_2d=True)
                    self.assertLess(np.max(np.abs(x-y)), 1e-6)

    def test_incompatible_geometry_rejected_before_output_creation(self):
        sf.write(str(self.root/"wrong.wav"), self.i[:-1], self.sr, subtype="FLOAT")
        for engine in ("fusion", "propio"):
            out = self.root/(engine+"_bad")
            with self.subTest(engine=engine):
                with self.assertRaisesRegex(ValueError, "Geometría incompatible"):
                    run(engine, self.root/"mix.wav", [(self.root/"v.wav", self.root/"wrong.wav")], out, n_fft=1024)
                self.assertFalse(out.exists())

    def test_mono_and_wrong_rate_rejected(self):
        sf.write(str(self.root/"mono.wav"), self.v[:, 0], self.sr, subtype="FLOAT")
        sf.write(str(self.root/"rate.wav"), self.i, 22050, subtype="FLOAT")
        with self.assertRaisesRegex(ValueError, "estéreo"):
            run("fusion", self.root/"mix.wav", [(self.root/"mono.wav", self.root/"i.wav")], self.root/"mono_out", n_fft=1024)
        with self.assertRaisesRegex(ValueError, "Geometría incompatible"):
            run("propio", self.root/"mix.wav", [(self.root/"v.wav", self.root/"rate.wav")], self.root/"rate_out", n_fft=1024)

    def test_existing_output_is_not_overwritten(self):
        out = self.root/"existing"
        out.mkdir()
        sentinel = out/"SDV.wav"
        sentinel.write_bytes(b"contenido protegido")
        with self.assertRaises(FileExistsError):
            run("fusion", self.root/"mix.wav", self.pairs, out, n_fft=1024)
        self.assertEqual(sentinel.read_bytes(), b"contenido protegido")

    def test_nan_rejected(self):
        bad = self.v.copy()
        bad[100, 1] = np.nan
        sf.write(str(self.root/"nan.wav"), bad, self.sr, subtype="FLOAT")
        with self.assertRaisesRegex(ValueError, "NaN o infinito"):
            run("propio", self.root/"mix.wav", [(self.root/"nan.wav", self.root/"i.wav")], self.root/"nan_out", n_fft=1024)
        self.assertFalse((self.root/"nan_out"/"procedencia.json").exists())

    def test_short_signals_and_boundary_impulses(self):
        for length in (1, 2, 1023, 1024, 1025):
            signal = np.zeros((length, 2))
            signal[0] = (0.4, -0.3)
            signal[-1] += (0.1, 0.2)
            guide_v = signal * 0.6
            guide_i = signal * 0.4
            for name, data in (("short_mix", signal), ("short_v", guide_v), ("short_i", guide_i)):
                sf.write(str(self.root/(name+".wav")), data, self.sr, subtype="FLOAT")
            for engine in ("fusion", "propio"):
                with self.subTest(length=length, engine=engine):
                    out = self.root/f"short_{length}_{engine}"
                    run(engine, self.root/"short_mix.wav", [(self.root/"short_v.wav", self.root/"short_i.wav")], out, n_fft=1024, chunk_frames=1)
                    v, _ = sf.read(str(out/"SDV.wav"), always_2d=True)
                    i, _ = sf.read(str(out/"SDI.wav"), always_2d=True)
                    self.assertEqual(v.shape, (length, 2))
                    self.assertLess(np.max(np.abs(v+i-signal)), 1e-6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
