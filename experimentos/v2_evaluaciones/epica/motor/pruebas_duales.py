#!/usr/bin/env python3
# Pruebas sintéticas generadas por CodeRabbit; no validan calidad musical.
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import soundfile as sf
from motor_dual import run, branch_masks
from motor_base import own_mask, fusion_mask


class DualTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.sr=16000
        t=np.arange(4597)/self.sr
        self.v=np.stack((.2*np.sin(2*np.pi*375*t),.1*np.sin(2*np.pi*375*t+.4)),axis=1)
        self.i=np.stack((.3*np.sin(2*np.pi*1750*t),.21*np.sin(2*np.pi*1750*t-.2)),axis=1)
        self.mix=self.v+self.i
        self.mix[0]=(.2,-.1)
        self.mix[-1]=(.05,-.07)
        def wav(name,a):
            p=self.root/(name+'.wav')
            sf.write(str(p),a,self.sr,subtype='FLOAT')
            return str(p)
        manifest={'mix':wav('mix',self.mix),'reverb':[], 'karaoke':[],
                  'apoyo_sdv':[], 'apoyo_sdi':[]}
        for k,scale in enumerate((.7,.9)):
            manifest['reverb'].append({'nombre':f'r{k}',
                'A':wav(f'a{k}',self.i*scale+self.v*.15),
                'B':wav(f'b{k}',self.i*scale),
                'D':wav(f'd{k}',self.v*.15)})
            manifest['karaoke'].append({'nombre':f'k{k}',
                'C':wav(f'c{k}',self.v*.2*scale),
                'D':wav(f'lead{k}',self.v*.7*scale),
                'E':wav(f'e{k}',self.v*scale)})
        for k in range(2):
            manifest['apoyo_sdv'].append(wav(f'support_i{k}',self.i*(.8+k*.1)))
            manifest['apoyo_sdi'].append(wav(f'support_v{k}',self.v*(.7+k*.1)))
        self.manifest=self.root/'manifest.json'
        self.manifest.write_text(json.dumps(manifest),encoding='utf8')

    def tearDown(self): self.tmp.cleanup()

    def test_both_engines_stereo_edges_residual_and_provenance(self):
        for engine in ('propio','fusion'):
            with self.subTest(engine=engine):
                out=self.root/engine
                report=run(engine,self.manifest,out,n_fft=1024,chunk_frames=7)
                mix,sr=sf.read(str(self.root/'mix.wav'),always_2d=True)
                v,_=sf.read(str(out/'SDV.wav'),always_2d=True)
                i,_=sf.read(str(out/'SDI.wav'),always_2d=True)
                r,_=sf.read(str(out/'residual.wav'),always_2d=True)
                self.assertEqual((sr,v.shape,i.shape,r.shape),(self.sr,mix.shape,mix.shape,mix.shape))
                self.assertLess(np.max(np.abs(mix-v-i-r)),1e-6)
                self.assertEqual(len(report['inputs']),17)
                self.assertGreater(np.max(np.abs(r)),1e-6)
                self.assertTrue((out/'procedencia.json').is_file())
                with self.assertRaises(FileExistsError):
                    run(engine,self.manifest,out,n_fft=1024,chunk_frames=7)

    def test_chunk_boundaries_do_not_change_results(self):
        for engine in ('propio','fusion'):
            out1=self.root/(engine+'1')
            out2=self.root/(engine+'2')
            run(engine,self.manifest,out1,n_fft=1024,chunk_frames=3)
            run(engine,self.manifest,out2,n_fft=1024,chunk_frames=17)
            for name in ('SDV.wav','SDI.wav'):
                a,_=sf.read(str(out1/name),always_2d=True)
                b,_=sf.read(str(out2/name),always_2d=True)
                np.testing.assert_allclose(a,b,rtol=0,atol=1e-7)

    def test_branch_grouping_and_pure_principal(self):
        x=np.full((2,5,3),2+0j)
        spectra=[x]+[np.full_like(x,.3+.05*j) for j in range(1,17)]
        for fn in (own_mask,fusion_mask):
            v0,i0=branch_masks(spectra,fn,1.8,1.0)
            changed=[a.copy() for a in spectra]
            changed[13:]=[np.full_like(x,50)]*4
            v1,i1=branch_masks(changed,fn,1.8,1.0)
            np.testing.assert_allclose(v0,v1)
            np.testing.assert_allclose(i0,i1)
            changed=[a.copy() for a in spectra]
            changed[1]=np.full_like(x,1.2)
            v2,i2=branch_masks(changed,fn,1.8,1.0)
            self.assertGreater(np.max(np.abs(v0-v2)),1e-5)
            np.testing.assert_allclose(i0,i2)
            changed=[a.copy() for a in spectra]
            changed[9]=np.full_like(x,1.1)
            v3,i3=branch_masks(changed,fn,1.8,1.0)
            np.testing.assert_allclose(v0,v3)
            self.assertGreater(np.max(np.abs(i0-i3)),1e-5)

    def test_channels_are_independent(self):
        rng=np.random.default_rng(12)
        spectra=[rng.normal(size=(2,5,3))+1j*rng.normal(size=(2,5,3)) for _ in range(17)]
        changed=[a.copy() for a in spectra]
        for a in changed:
            a[0] *= 3
        for fn in (own_mask,fusion_mask):
            v0,i0=branch_masks(spectra,fn,1.8,.75)
            v1,i1=branch_masks(changed,fn,1.8,.75)
            np.testing.assert_allclose(v0[1],v1[1],rtol=0,atol=0)
            np.testing.assert_allclose(i0[1],i1[1],rtol=0,atol=0)

    def test_short_silent_inputs(self):
        manifest=json.loads(self.manifest.read_text())
        paths=[manifest['mix']]
        for item in manifest['reverb']:
            paths.extend(item[k] for k in ('A','B','D'))
        for item in manifest['karaoke']:
            paths.extend(item[k] for k in ('C','D','E'))
        paths+=manifest['apoyo_sdv']+manifest['apoyo_sdi']
        for path in paths:
            sf.write(path,np.zeros((17,2)),self.sr,subtype='FLOAT')
        for engine in ('propio','fusion'):
            out=self.root/('silent_'+engine)
            run(engine,self.manifest,out,n_fft=1024,chunk_frames=7)
            for name in ('SDV.wav','SDI.wav','residual.wav'):
                data,_=sf.read(str(out/name),always_2d=True)
                self.assertEqual(data.shape,(17,2))
                np.testing.assert_array_equal(data,0)

    def test_geometry_and_duplicate_input_rejected(self):
        manifest=json.loads(self.manifest.read_text())
        manifest['apoyo_sdv'][0]=manifest['mix']
        self.manifest.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'17 archivos'):
            run('propio',self.manifest,self.root/'duplicate',n_fft=1024)
        manifest['apoyo_sdv'][0]=str(self.root/'short.wav')
        sf.write(str(self.root/'short.wav'),np.zeros((123,2)),self.sr,subtype='FLOAT')
        self.manifest.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError,'mismas muestras'):
            run('propio',self.manifest,self.root/'short_out',n_fft=1024)

    def test_nonfinite_rejected(self):
        sf.write(str(self.root/'a0.wav'),np.full((4597,2),np.nan),self.sr,subtype='FLOAT')
        with self.assertRaisesRegex(ValueError,'NaN'):
            run('fusion',self.manifest,self.root/'nonfinite',n_fft=1024)


if __name__=='__main__':
    unittest.main(verbosity=2)
