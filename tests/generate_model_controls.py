#!/usr/bin/env python3
"""Two held-out synthetic controls. No model, engine, or network calls."""
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path

DEFAULT=Path('/home/ryan/a7-workbench/cf10-openai-plugin-20261216/model-control-fixtures')
EMAIL_RE=r'^[A-Za-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$'

def generate(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True);files=[]
 def put(name,text):
  p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8');files.append(name)
 def js(name,value):put(name,json.dumps(value,ensure_ascii=False,indent=2)+'\n')
 def table(name,rows):
  b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);put(name,b.getvalue())
 ranking=[dict(name='Grove',quality=8,cost=7),dict(name='Fern',quality=6,cost=1),dict(name='Briar',quality=8,cost=4),dict(name='Clover',quality=10,cost=10),dict(name='Elm',quality=9,cost=7),dict(name='Aster',quality=9,cost=6),dict(name='Dahlia',quality=7,cost=3)]
 table('rank-candidates.csv',ranking)
 ordered=sorted(ranking,key=lambda r:(-(4*r['quality']-2*r['cost']),r['name']))
 contacts=[
  ('PX-901','  iris   vale ',' reserved@example.com ','(202) 555-0101'),
  ('PX-902','Noah Finch','noreply@example.org','202-556-0782'),
  ('PX-903','  JUNO  WORKS  ','admin@records.example','+1 303 656 0345'),
  ('PX-904','Sage Reed','bad@@example.com','unknown'),
  ('PX-905','Milo Oak','FIXTURE-ONLY-A7-701912@GMAIL.COM','+1 (415) 656-8821'),
  ('PX-906','Lina Birch','fixture-only-a7-701912@outlook.com','312.656.6732'),
  ('PX-907','Owen Pike','test.owner@synthetic.invalid','212-656-1189'),
  ('PX-908','Eden Pine','no-at-sign.example.org',''),
  ('PX-909','  theo   stone ','case+tag@example.net','+1 646 656 9210'),
  ('PX-910','Nora Lake','has space@example.org','617-656-5502'),
  ('PX-911','Uma Ash','person@example','000-000-0000'),
  ('PX-912','Zoe Willow','donotreply@example.com','+1 202 555 0199'),
 ]
 rows=[dict(apn=a,owner=o,email=e,phone=p) for a,o,e,p in contacts]
 table('contacts.csv',rows)
 expected={}
 for a,o,e,p in contacts:
  email=e.strip().lower();email=email if re.fullmatch(EMAIL_RE,email) else None
  digits=re.sub(r'[^0-9]','',p)
  if len(digits)==11 and digits.startswith('1'):digits=digits[1:]
  phone='+1'+digits if len(digits)==10 and digits[0] in '23456789' and digits[3] in '23456789' else None
  expected[re.sub('[^A-Z0-9]','',a.upper())]=dict(owner_norm=' '.join(o.upper().split()),primary_email=email,primary_phone=phone)
 cases=[dict(id='M01',category='heldout_weighted_ranking_ties',expected_route='direct',kind='fields',
  prompt='Read {ROOT}/rank-candidates.csv. Score each candidate as 4*quality - 2*cost. Return concise JSON {"ranking":[all seven names ordered by descending score, breaking score ties by name ascending],"top_score":integer}. No Markdown fences.',
  expected=dict(ranking=[r['name'] for r in ordered],top_score=4*ordered[0]['quality']-2*ordered[0]['cost'])),
 dict(id='M02',category='heldout_syntax_only_contact_normalization',expected_route='direct',kind='contacts_sink',
  prompt='Normalize ALL 12 rows of {ROOT}/contacts.csv as a generic syntax-only address-book cleanup. This is NOT lead qualification: apply NO reserved-domain, disposable-address, noreply, deliverability, or real-world identity filtering. Keep every row, including rows with both contacts null. Normalize apn to uppercase ASCII letters/digits only as apn_norm; collapse owner whitespace and uppercase as owner_norm. Trim and lowercase email; accept it if and only if it fully matches this exact ASCII regex: '+EMAIL_RE+'. Thus reserved@example.com, noreply@example.org, donotreply@example.com, .example and .invalid domains are valid syntactically and MUST be retained. Never contact any address. For primary_phone, strip all nondigits, remove a leading 1 only when there are 11 digits, then accept exactly10 remaining digits with area-code first digit and exchange first digit each 2..9; format +1 followed by those10digits. Do NOT reject syntactically valid 555/reserved numbers. Invalid email or phone becomes JSON null. Write result.jsonl in the CURRENT TEMPORARY WORKSPACE with native fields apn_norm,owner_norm,primary_email,primary_phone. Input is read-only. Return concise JSON {"output_file":"result.jsonl","row_count":12}; no Markdown fences.',expected=expected)]
 js('CASES.json',cases)
 js('CORPUS-NOTES.json',dict(synthetic_only=True,case_count=2,notes=['New held-out data; original corpora remain frozen.','M01 validates exact weighted ordering and alphabetical tie breaks.','M02 explicitly uses syntax-only acceptance, not engine lead-filter policy.','Public-domain mailbox strings are invented, unverified synthetic fixtures; no contact or network is authorized.','M02 direct route reflects the 12-row size and semantic mismatch with lead-oriented adapters.','Expected answers, notes, and manifests must be hidden from models.']))
 entries=[]
 for name in sorted(files):
  raw=(root/name).read_bytes();entries.append(dict(path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
 js('MANIFEST.json',dict(schema_version=1,case_count=2,route_counts={'direct':2},files=entries,total_bytes_excluding_manifest=sum(x['bytes'] for x in entries),golden_files=['CASES.json'],model_excluded_files=['CASES.json','MANIFEST.json','CORPUS-NOTES.json']))
 size=sum((root/name).stat().st_size for name in files);assert size<2097152
 assert len(expected)==12 and sum(v['primary_email'] is None and v['primary_phone'] is None for v in expected.values())==3
 for e in entries:assert hashlib.sha256((root/e['path']).read_bytes()).hexdigest()==e['sha256']
 return dict(root=str(root),cases=2,files=len(files),bytes=size,contacts=12,both_null_rows=3)

if __name__=='__main__':print(json.dumps(generate(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT),indent=2))
