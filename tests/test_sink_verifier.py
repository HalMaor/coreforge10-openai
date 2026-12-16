import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'skills/coreforge-cf10-openai/scripts/verify_sink.py'
spec=importlib.util.spec_from_file_location('sink_verifier',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class SinkChecks(unittest.TestCase):
 def check_data(self,rows,**overrides):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'out.jsonl';raw=b''.join((json.dumps(x)+'\n').encode() for x in rows);p.write_bytes(raw)
   args={'path':str(p),'expected_rows':len(rows),'expected_sha':hashlib.sha256(raw).hexdigest(),'required':['doc_id','emails','phones'],'unique_key':'doc_id','list_fields':['emails','phones']};args.update(overrides)
   before=p.read_bytes();r=m.verify(**args);self.assertEqual(p.read_bytes(),before);return r
 def test_correct_read_only(self):
  self.assertTrue(self.check_data([{'doc_id':'a','emails':['a@x.test'],'phones':[]}])['ok'])
 def test_wrong_hash(self):
  r=self.check_data([{'doc_id':'a','emails':[],'phones':[]}],expected_sha='0'*64);self.assertFalse(r['ok']);self.assertIn('sha256_mismatch',r['errors_preview'])
 def test_wrong_count(self):
  self.assertFalse(self.check_data([{'doc_id':'a','emails':[],'phones':[]}],expected_rows=2)['ok'])
 def test_duplicates(self):
  self.assertFalse(self.check_data([{'doc_id':'a','emails':[],'phones':[]}]*2)['ok'])
 def test_required_and_list_types(self):
  self.assertFalse(self.check_data([{'doc_id':'a','emails':'wrong'}])['ok'])
 def test_non_objects(self):
  self.assertFalse(self.check_data([1,None])['ok'])
 def test_error_preview_is_bounded(self):
  r=self.check_data([None]*1000);self.assertEqual(r['errors_count'],1000);self.assertEqual(len(r['errors_preview']),10)
 def test_invalid_json(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'bad';raw=b'{broken\n';p.write_bytes(raw)
   self.assertFalse(m.verify(str(p),1,hashlib.sha256(raw).hexdigest(),[],None,[])['ok'])
if __name__=='__main__':unittest.main(verbosity=2)
