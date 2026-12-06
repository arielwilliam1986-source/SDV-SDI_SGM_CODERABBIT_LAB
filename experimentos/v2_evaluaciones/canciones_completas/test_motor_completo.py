# Generado por CodeRabbit. No usa audio de las canciones.
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

import evaluar

v2 = evaluar.load_motor('elis')


class NativeTests(unittest.TestCase):
    def test_windows_detect_shift_outside_original_three(self):
        frames = 500000
        starts = v2.alignment_starts(frames)
        self.assertEqual(len(starts), 23)
        self.assertEqual(starts[11], (frames-v2.WINDOW)//2)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mix = np.random.default_rng(84).normal(0, .05, (frames, 2))
            guide = mix.copy()
            for pos in starts[1:3]:
                guide[pos:pos+v2.WINDOW, 1] = mix[pos-5:pos+v2.WINDOW-5, 1]
            paths = [root/'mix.wav', root/'guia.wav']
            for path, data in zip(paths, (mix, guide), strict=True):
                sf.write(path, data, 44100, subtype='FLOAT')
            lags = v2.alignment_diagnostic(paths, frames)[str(paths[1])]
            self.assertEqual(lags[0], [0]*23)
            self.assertEqual([lags[1][i] for i in (0, 11, 22)], [0, 0, 0])
            self.assertEqual(lags[1][1:3], [5, 5])
            template = dict(mix_sha256='mix', muestras=frames, metodo='test', referencia='test',
                            guias=[dict(sha256='guide', desplazamiento_L_R=[0,0])])
            with self.assertRaisesRegex(ValueError, 'contradice'):
                v2.verify_alignment(template, template, [
                    {}, dict(ruta='guia', sha256='guide', retardos_indicativos_L_R=lags)])

    def test_native_entrypoints_beyond_thirty_seconds(self):
        for song, (engine, vocal) in evaluar.PROFILES.items():
            frames = (31 if song == 'elis' else 61)*44100 + 17
            with self.subTest(song=song), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                mix = root/'mix.wav'
                rng = np.random.default_rng(102)
                with sf.SoundFile(mix, 'x', 44100, 2, subtype='FLOAT') as writer:
                    for pos in range(0, frames, 65536):
                        writer.write(rng.normal(0, .04, (min(65536, frames-pos), 2)))
                names = [f'guia {i}.wav' for i in range(16)]
                for name in names:
                    copyfile(mix, root / name)
                manifest = root/'manifest.json'
                manifest.write_text(json.dumps(dict(
                    mix=mix.name, reverb=[dict(zip(('nombre','A','B','D'), (str(i), *names[i*3:i*3+3]))) for i in range(2)],
                    karaoke=[dict(zip(('nombre','C','D','E'), (str(i), *names[6+i*3:9+i*3]))) for i in range(2)],
                    apoyo_sdv=names[12:14], apoyo_sdi=names[14:16])))
                native = evaluar.HERE.parent/song/'motor'/f'motor_{engine}_dual_v2.py'
                cmd = [sys.executable, '-B', str(native), '--manifiesto', manifest.name]
                inventory = subprocess.run(cmd+['--inventario'], cwd=root, capture_output=True,
                                           check=True, text=True)
                evidence = json.loads(inventory.stdout)
                self.assertEqual(evidence['muestras'], frames)
                self.assertIn('Ventanas indicativas', inventory.stderr)
                evidence.update(metodo='Fixture sintética', referencia='Mismas muestras por construcción')
                for guide in evidence['guias']:
                    self.assertEqual(guide['desplazamiento_L_R'], [None, None])
                    guide['desplazamiento_L_R'] = [0, 0]
                (root/'evidencia.json').write_text(json.dumps(evidence))
                subprocess.run(cmd+['--alineacion', 'evidencia.json', '--vocal', vocal, '--out', 'salida'],
                               cwd=root, capture_output=True, check=True, text=True)
                checked = evaluar.verify(v2, engine, vocal, mix, root/'salida')
                self.assertEqual(checked['muestras'], frames)
                self.assertLessEqual(max(checked['metricas']['dos_stems']['error_max_L_R']), 1e-12)
                self.assertEqual(v2.base.digest(mix), evidence['mix_sha256'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
