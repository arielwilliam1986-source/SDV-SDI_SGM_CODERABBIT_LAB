# Generado por CodeRabbit. Solo audio sintético.
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

import evaluar

v2 = evaluar.load_motor('elis')


class FullSongTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='sgm sintético ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def fixture(self, frames, shift=False):
        rng = np.random.default_rng(473)
        signal = rng.normal(0, .05, (frames, 2))
        guide = signal.copy()
        if shift:
            guide[5:, 1] = signal[:-5, 1]
            guide[:5, 1] = 0
        for i, data in enumerate((signal, guide)):
            sf.write(self.root / f'guia {i}.wav', data, 44100, subtype='FLOAT')
        for n in range(2, 17):
            # Rutas distintas; el mismo contenido es válido para una fixture.
            copyfile(self.root / 'guia 0.wav', self.root / f'guia {n}.wav')
        names = [f'guia {i}.wav' for i in range(17)]
        self.manifest = self.root/'entradas.json'
        self.manifest.write_text(json.dumps(dict(
            mix=names[0], reverb=[dict(zip(('nombre','A','B','D'), (f'r{k}', *names[1+k*3:4+k*3]))) for k in range(2)],
            karaoke=[dict(zip(('nombre','C','D','E'), (f'k{k}', *names[7+k*3:10+k*3]))) for k in range(2)],
            apoyo_sdv=names[13:15], apoyo_sdi=names[15:17])))

    def cli(self, song, command, *args, ok=True):
        p = subprocess.run([sys.executable, '-B', str(evaluar.HERE/'evaluar.py'),
                            song, command, *map(str, args)], cwd=self.root,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if ok else 1, p.stderr)
        return json.loads(p.stdout) if ok else p.stderr

    def test_long_geometry(self):
        for seconds in (258.773, 540, 3600):
            n = round(seconds * 44100)
            starts = evaluar.regions_for(n, v2.WINDOW, v2.LAG)
            self.assertEqual(len(starts), 24)
            self.assertEqual(starts[0], v2.LAG)
            self.assertEqual(starts[-1] + v2.WINDOW + v2.LAG, n)
            self.assertTrue(all(b-a >= v2.WINDOW for a, b in zip(starts, starts[1:])))

    def test_real_reads_bounded_deterministic_and_stereo(self):
        self.fixture(31*44100 + 17, shift=True)
        read = sf.SoundFile.read
        def bounded(handle, frames, *args, **kwargs):
            self.assertGreater(frames, 0)
            self.assertLessEqual(frames, v2.BLOCK)
            return read(handle, frames, *args, **kwargs)
        original = v2.base.digest(self.root/'guia 1.wav')
        with patch.object(sf.SoundFile, 'read', bounded):
            result = evaluar.diagnose(v2, self.manifest)
            self.assertEqual(result, evaluar.diagnose(v2, self.manifest))
        self.assertEqual(result['estado_alineacion'], 'UNKNOWN')
        regions = result['diagnostico'][0]['ventanas']
        self.assertEqual(len(regions), 24)
        for region in regions:
            self.assertEqual(region['L']['lag_muestras'], 0)
            self.assertEqual(region['R']['lag_muestras'], 5)
            self.assertEqual(region['R']['estado'], 'INDICIO')
        self.assertEqual(original, v2.base.digest(self.root/'guia 1.wav'))
        self.assertEqual(result['plantilla_evidencia_externa']['guias'][0]['desplazamiento_L_R'], [None, None])

    def test_short_and_silent(self):
        self.fixture(120)
        result = evaluar.diagnose(v2, self.manifest)
        self.assertEqual(result['diagnostico'][0]['ventanas'], [])
        self.assertEqual(evaluar.estimate(np.zeros(768), np.zeros(512), 128)['estado'], 'UNKNOWN')

    def test_reject_geometry_and_format(self):
        self.fixture(256)
        for rate, channels, frames, fmt in ((48000,2,256,'WAV'), (44100,1,256,'WAV'),
                                           (44100,2,255,'WAV'), (44100,2,256,'AIFF')):
            with self.subTest(rate=rate, channels=channels, frames=frames, fmt=fmt):
                sf.write(self.root/'guia 1.wav', np.zeros((frames,channels)), rate, format=fmt)
                with self.assertRaises(ValueError):
                    evaluar.diagnose(v2, self.manifest)

    def test_both_profiles_and_stale_hashes(self):
        self.fixture(v2.BLOCK + 17)
        evidence = self.root/'externa.json'
        report = self.cli('elis', 'diagnosticar', '--manifiesto', self.manifest.name)
        template = report['plantilla_evidencia_externa']
        evidence.write_text(json.dumps(template))
        self.cli('elis', 'ejecutar', '--manifiesto', self.manifest.name, '--alineacion',
                 evidence.name, '--salida', 'sin evidencia', ok=False)
        template.update(metodo='Construcción sintética', referencia='Copias exactas del Mix')
        for guide in template['guias']:
            guide['desplazamiento_L_R'] = [0, 0]
        evidence.write_text(json.dumps(template))
        for song in evaluar.PROFILES:
            target = self.root/song
            result = self.cli(song, 'ejecutar', '--manifiesto', self.manifest.name,
                              '--alineacion', evidence.name, '--salida', target.name)
            checked = self.cli(song, 'verificar', '--mix', 'guia 0.wav', '--corrida', target.name)
            self.assertEqual(checked['metricas'], result['metricas'])
            self.assertEqual(checked['muestras'], v2.BLOCK + 17)
            with (target/'SDV_F.wav').open('ab') as changed:
                changed.write(b'xx')
            self.assertIn('SHA-256', self.cli(song, 'verificar', '--mix', 'guia 0.wav',
                                             '--corrida', target.name, ok=False))
        with (self.root/'guia 1.wav').open('ab') as changed:
            changed.write(b'xx')
        self.assertIn('evidencia no corresponde', self.cli(
            'epica', 'ejecutar', '--manifiesto', self.manifest.name, '--alineacion',
            evidence.name, '--salida', 'modificada', ok=False))
        self.assertFalse((self.root/'modificada').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
