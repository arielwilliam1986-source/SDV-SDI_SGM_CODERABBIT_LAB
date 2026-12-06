#!/usr/bin/env python3
# Pruebas sintéticas generadas por CodeRabbit.
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

import motor_dual_v2 as v2


class DualV2Test(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.manifest = self.root/'manifest.json'
        self.evidence = self.root/'evidence.json'
        rng = np.random.default_rng(78)
        self.voice = rng.normal(0, .07, (60000, 2))
        self.instrument = rng.normal(0, .12, self.voice.shape)
        self.instrument[0, 0] = 2.8
        self.make_inputs()

    def wav(self, name, samples, **options):
        path = self.root/name
        sf.write(str(path), samples, options.pop('rate', 44100), **options)
        return name

    def make_inputs(self):
        def w(name, data):
            return self.wav(name+'.wav', data, subtype='FLOAT')
        i, v = self.instrument, self.voice
        m = {'mix': w('mix', i+v), 'reverb': [], 'karaoke': [], 'apoyo_sdv': [], 'apoyo_sdi': []}
        for k, gain in enumerate((.65, .93)):
            m['reverb'].append({'nombre': f'R{k}', 'A': w(f'A{k}', gain*i+.1*v),
                   'B': w(f'B{k}', gain*i), 'D': w(f'N{k}', .17*v)})
            m['karaoke'].append({'nombre': f'K{k}', 'C': w(f'C{k}', .1*v),
                   'D': w(f'D{k}', gain*.8*v), 'E': w(f'E{k}', gain*v)})
            m['apoyo_sdv'].append(w(f'AI{k}', gain*i))
            m['apoyo_sdi'].append(w(f'AV{k}', gain*v))
        self.manifest_data = m
        self.sync_manifest()

    def sync_manifest(self):
        self.manifest.write_text(json.dumps(self.manifest_data), encoding='utf8')

    def certify(self):
        _, _, template, _ = v2.inventory(self.manifest)
        template.update(metodo='Señales generadas sobre los mismos índices',
                        referencia='Construcción del fixture sintético')
        for guide in template['guias']:
            guide['desplazamiento_L_R'] = [0, 0]
        self.evidence.write_text(json.dumps(template), encoding='utf8')
        return template

    def audio(self, path):
        return sf.read(str(path), always_2d=True)[0]

    def test_two_v2_entrypoints_and_reconstruct_exported_wavs(self):
        self.certify()
        mix = self.audio(self.root/'mix.wav')
        for engine, vocal, factor in [('propio', 'menos-res', 0), ('fusion', 'mas-res', 2)]:
            with self.subTest(engine=engine):
                out = self.root/engine
                args = [sys.executable, '-B', str(Path(v2.__file__).with_name(f'motor_{engine}_dual_v2.py')),
                        '--manifiesto', str(self.manifest), '--alineacion', str(self.evidence),
                        '--out', str(out), '--vocal', vocal]
                op = subprocess.run(args, capture_output=True, text=True)
                self.assertEqual(op.returncode, 0, op.stderr)
                sdv = self.audio(out/'base'/'SDV.wav')
                sdi = self.audio(out/'base'/'SDI.wav')
                res = self.audio(out/'base'/'residual.wav')
                self.assertGreater(np.max(np.abs(res)), 1e-4)
                v = self.audio(out/'SDV_F.wav')
                i_eq = self.audio(out/'SDI_F.wav')
                i_pair = self.audio(out/'SDI_F_dos_stems.wav')
                np.testing.assert_allclose(v, sdv+factor*res, rtol=0, atol=5e-8)
                np.testing.assert_allclose(i_eq, sdi-factor*res, rtol=0, atol=5e-8)
                np.testing.assert_allclose(v+i_eq+res, mix, rtol=0, atol=1e-14)
                np.testing.assert_allclose(v+i_pair, mix, rtol=0, atol=1e-14)
                self.assertGreater(max(np.max(np.abs(v)), np.max(np.abs(i_pair))), 1.)
                self.assertTrue(all(sf.info(str(out/name)).subtype == 'DOUBLE' for name in
                                    ('SDV_F.wav', 'SDI_F.wav', 'SDI_F_dos_stems.wav')))
                report = json.loads((out/'procedencia.json').read_text())
                self.assertEqual(report['estado'], 'validado_para_finalizacion')
                self.assertEqual(set(report['metricas']), {'con_res_original', 'dos_stems'})
                self.assertEqual(report['archivos']['SDV_F.wav']['sha256'], v2.base.digest(out/'SDV_F.wav'))
                self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)

    def test_reuse_validated_base_and_reject_changed_residual(self):
        source = self.root/'legacy'
        original = v2.base.run('fusion', self.manifest, source, n_fft=1024)
        mix_path = self.root/'mix.wav'
        out = self.root/'reused'
        report = v2.reuse('fusion', mix_path, source, out, 'mas-res')
        self.assertEqual(report['alineacion']['modo'], 'salidas_sincronas_de_corrida_base')
        self.assertEqual(report['procedencia_base'], str(source/'procedencia.json'))
        v, i = [self.audio(out/name) for name in ('SDV_F.wav', 'SDI_F_dos_stems.wav')]
        np.testing.assert_allclose(v+i, self.audio(mix_path), rtol=0, atol=1e-14)
        reject = self.root/'reuse_reject'
        with self.assertRaisesRegex(ValueError, 'no corresponde'):
            v2.reuse('propio', mix_path, source, reject, 'menos-res')
        path = source/'residual.wav'
        sf.write(str(path), self.audio(path)*2, 44100, subtype='FLOAT')
        with self.assertRaisesRegex(ValueError, 'alterado'):
            v2.reuse('fusion', mix_path, source, reject, 'mas-res')
        original['outputs']['residual.wav'] = v2.base.digest(path)
        (source/'procedencia.json').write_text(json.dumps(original))
        with self.assertRaisesRegex(ValueError, 'no es la diferencia'):
            v2.reuse('fusion', mix_path, source, reject, 'mas-res')
        self.assertFalse(reject.exists())

    def test_unverified_or_stale_evidence_blocks_audio(self):
        proof = self.certify()
        proof['guias'][0]['desplazamiento_L_R'] = [None, 0]
        self.evidence.write_text(json.dumps(proof))
        out = self.root/'reject'
        with self.assertRaisesRegex(ValueError, 'Alineación sin verificar'):
            v2.run('propio', self.manifest, self.evidence, out, 'menos-res')
        self.certify()
        self.wav('A0.wav', self.instrument, subtype='FLOAT')
        with self.assertRaisesRegex(ValueError, 'evidencia no corresponde'):
            v2.run('propio', self.manifest, self.evidence, out, 'menos-res')
        self.assertFalse(out.exists())

    def test_detect_one_sample_shift_in_one_channel(self):
        mix = self.audio(self.root/'mix.wav')
        mix[1:, 1] = mix[:-1, 1]
        mix[0, 1] = 0.
        self.wav('A0.wav', mix, subtype='FLOAT')
        self.certify()  # Simula una declaración errónea con hashes actualizados.
        out = self.root/'reject'
        with self.assertRaisesRegex(ValueError, 'correlación contradice'):
            v2.run('fusion', self.manifest, self.evidence, out, 'mas-res')
        self.assertFalse(out.exists())

    def test_input_contract(self):
        for data, options, expected in (
            (self.voice, {'rate': 48000, 'subtype': 'FLOAT'}, '44.100'),
            (self.voice[:-1], {'subtype': 'FLOAT'}, 'número exacto'),
            (self.voice, {'format': 'WAV', 'subtype': 'ULAW'}, 'FLAC real'),
            (self.voice*np.nan, {'subtype': 'FLOAT'}, 'NaN o Inf'),
        ):
            with self.subTest(expected=expected):
                self.wav('A0.wav', data, **options)
                with self.assertRaisesRegex(ValueError, expected):
                    v2.inventory(self.manifest)
        self.manifest_data['reverb'][0]['A'] = self.wav('A0.flac', self.voice*0, subtype='PCM_24')
        self.sync_manifest()
        _, entries, _, _ = v2.inventory(self.manifest)
        self.assertEqual(entries[1]['bits'], 24)
        self.assertEqual(entries[1]['senal']['silencio_L_R'], [True, True])


if __name__ == '__main__':
    unittest.main(verbosity=2)
