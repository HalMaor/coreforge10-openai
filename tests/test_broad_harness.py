"""Focused harness orchestration tests. All model/SSH/engine operations mocked."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('broad_harness',Path(__file__).with_name('run_gpt_broad_use_probes.py'))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)

class HarnessTests(unittest.TestCase):
 def setUp(self):
  self.cases=[dict(id='U01',category='test',expected_route='direct',kind='fields',prompt='hello {ROOT}',expected={'x':1}),dict(id='U02',category='test2',expected_route='direct',kind='fields',prompt='world',expected={'x':2})]
 def test_full_nine_model_matrix(self):
  cases=[dict(self.cases[0],id=f'U{i:02}') for i in range(1,37)]
  jobs=h.build_jobs(cases,[f'model-{i}' for i in range(9)])
  self.assertEqual(len(jobs),324)
  self.assertEqual(len(h.build_jobs(cases,['a','b'],['U01'],['U02'])),74)
 def test_legacy_matrix(self):
  self.assertEqual([(m,a,c['id']) for m,a,c in h.build_jobs(self.cases,None,['U01'],['U02'])],[('gpt-6.1-sol','baseline','U01'),('gpt-6.1-sol','plugin','U01'),('gpt-6.1-sol','plugin','U02'),('gpt-6.3-astra','plugin','U02')])
 def test_exact_terminal_resume(self):
  raw={'measurement':dict(model='a',arm='plugin',task='U01',returncode=0,ok=True)}
  self.assertIsNotNone(h.terminal_measurement(raw,'a','plugin','U01'))
  self.assertIsNone(h.terminal_measurement(raw,'b','plugin','U01'))
  self.assertIsNone(h.terminal_measurement({'measurement':dict(model='a',arm='plugin',task='U01')},'a','plugin','U01'))
 def test_unavailable_is_explicit(self):
  self.assertTrue(h.unavailable_reason({'measurement':{'returncode':1},'stderr':'The model gpt-nope is not supported for this account'}))
  self.assertIsNone(h.unavailable_reason({'measurement':{'returncode':0},'stderr':'The model is unavailable'}))
  self.assertIsNone(h.unavailable_reason({'measurement':{'returncode':1},'stderr':'Invoice source is unavailable'}))
 def simulated(self,args,raw=None):
  raw={} if raw is None else raw;saved={};calls=[]
  temp=tempfile.TemporaryDirectory();root=Path(temp.name);(root/'fixture').write_text('synthetic')
  before={'fixture':h.native.sha(root/'fixture')};realsha=h.native.sha
  def sha(p):return 'engine-frozen' if str(p)=='/Users/ryanpaulpetersen/.local/bin/cf10' else realsha(p)
  def run(model,arm,name,task,rule):
   self.assertNotEqual(h.native.P,h.P)
   self.assertEqual(h.package_hashes(h.native.P),h.package_hashes(h.P))
   calls.append((model,name))
   r=dict(model=model,arm=arm,task=name,ok=True,returncode=0)
   if model=='slow':r=dict(model=model,arm=arm,task=name,ok=False,error='native_timeout_90s')
   if model=='absent':r=dict(model=model,arm=arm,task=name,ok=False,returncode=1)
   raw[h.raw_name('unit',model,arm,name)]={'measurement':r,'stderr':'model not found' if model=='absent' else ''}
   return r
  def persist(name,r):raw.setdefault(name,{})['measurement']=dict(r)
  with patch.object(h,'stage',return_value=(self.cases,temp,root,before)),patch.object(h.native,'run',side_effect=run),patch.object(h.native,'sha',side_effect=sha),patch.object(h.native,'save',side_effect=lambda n,v:saved.update({n:v})),patch.object(h,'remote_measurements',side_effect=lambda names:{n:raw[n] for n in names if n in raw}),patch.object(h,'persist_measurement',side_effect=persist),patch.object(sys,'argv',['h','--tag','unit']+args):
   h.main()
  return calls,saved,raw
 def test_timeouts_do_not_stop_other_models(self):
  calls,saved,_=self.simulated(['--models','slow','good','--workers','2'])
  self.assertEqual(len(calls),4)
  completion=saved['unit-completion.json'];self.assertTrue(completion['complete'])
  self.assertEqual(completion['model_states']['slow']['timeouts'],2)
  self.assertEqual(completion['passed'],2)
  self.assertTrue(completion['engine_binary_unchanged'])
 def test_model_unavailable_jobs_are_recorded(self):
  calls,saved,raw=self.simulated(['--models','absent','good','--workers','1'])
  self.assertEqual(len(calls),3)
  self.assertEqual(len(raw),4)
  self.assertEqual(raw['unit-absent-U02-plugin.json']['measurement']['error'],'blocked_model_unavailable')
  self.assertTrue(saved['unit-completion.json']['complete'])
 def test_resume_skips_exact_completed_jobs(self):
  _,_,raw=self.simulated(['--models','good'])
  calls,saved,_=self.simulated(['--models','good','--resume'],raw)
  self.assertEqual(calls,[])
  complete=next(v for k,v in saved.items() if k.endswith('-completion.json'))
  self.assertEqual(complete['resumed_jobs'],2)
 def test_existing_raw_cannot_be_overwritten(self):
  raw={'unit-good-U01-plugin.json':{'measurement':dict(model='good',arm='plugin',task='U01',returncode=0)}}
  with self.assertRaisesRegex(RuntimeError,'preserve historical'):self.simulated(['--models','good'],raw)

if __name__=='__main__':unittest.main()
