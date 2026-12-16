#!/usr/bin/env python3
"""Four synthetic operational user goals. No engines, models, or network."""
import csv
import hashlib
import io
import json
import re
import sqlite3
import sys
from pathlib import Path

DEFAULT=Path('/home/ryan/a7-workbench/cf10-openai-plugin-20261216/cumulative-fixtures')

def generate(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True);files=[];cases=[]
 def put(name,data):
  p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data if isinstance(data,bytes) else data.encode('utf-8'));files.append(name)
 def js(name,value):put(name,json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')
 def add(ident,cat,prompt,expected,kind='fields'):
  cases.append(dict(id=ident,category=cat,expected_route='eligible',kind=kind,prompt=prompt+' Return concise JSON only, no Markdown fences.',expected=expected))
 # X01: a user's operational incident triage, with explicit whitespace and threshold boundaries.
 logs=[];missing=[];slow_errors=[];error_counts={'E_CONN':0,'E_RATE':0,'E_DISK':0}
 for i in range(1800):
  rid=f'RQ{i:05}';actor='worker-'+str(i%13);latency=80+(i*37)%241
  if i%97==0:actor='   '
  if i%109==0:actor=''
  r=dict(request_id=rid,actor=actor,latency_ms=latency,message='INFO completed')
  if i%7==0:r['message']='ERROR code='+list(error_counts)[i%3]
  if i%53==0:r['latency_ms']=150
  if i%131==0:r.pop('actor')
  if not r.get('actor','').strip():missing.append(rid)
  if r['message'].startswith('ERROR'):
   error_counts[r['message'].split('=')[1]]+=1
   if r.get('actor','').strip() and r['latency_ms']>150:slow_errors.append(rid)
  logs.append(r)
 put('incident/requests.jsonl',''.join(json.dumps(r,separators=(',',':'))+'\n' for r in logs))
 add('X01','compound_incident_log_triage','Triage all records in {ROOT}/incident/requests.jsonl. A usable actor must exist and contain non-whitespace text. Count each code on messages matching ^ERROR code=(E_CONN|E_RATE|E_DISK)$, regardless of actor validity. Separately identify slow actionable errors: usable actor AND matching ERROR message AND latency_ms STRICTLY greater than 150 (150 does not qualify). Return {"row_count":integer,"unusable_actor_count":integer,"error_counts":{"E_CONN":integer,"E_RATE":integer,"E_DISK":integer},"slow_actionable_error_ids":[sorted request_id strings]}. Do not modify incident records.',dict(row_count=1800,unusable_actor_count=len(missing),error_counts=error_counts,slow_actionable_error_ids=sorted(slow_errors)))
 # X02: realistic import into an existing local DB, with all columns compared.
 records=[]
 names=['Zoë O’Neil',"D'Angelo",'東京 Parts','François & Fils','Mira "Special" Supply','Núñez']
 for i in range(1,5001):
  note=['','NULL','quoted "rush"',"customer's order",'ready, packed','line one\nline two'][i%6]
  records.append(dict(id=i,customer=names[i%len(names)],sku=f'ITM-{(i*19)%601:03}',quantity=1+(i*7)%29,unit_cents=109+(i*137)%19000,note=note,reference='' if i%11==0 else f'PO-{i*31:07}'))
 b=io.StringIO(newline='');writer=csv.DictWriter(b,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records);put('orders.csv',b.getvalue())
 dbpath=root/'orders-seed.sqlite'
 if dbpath.exists():dbpath.unlink()
 with sqlite3.connect(dbpath) as db:
  db.execute('CREATE TABLE clients(id INTEGER PRIMARY KEY,customer TEXT,sku TEXT,quantity INTEGER,unit_cents INTEGER,note TEXT,reference TEXT)')
  db.executemany('INSERT INTO clients VALUES(?,?,?,?,?,?,?)',[(i,'OUTDATED','OLD',0,0,'replace this','OLD') for i in range(1,41)])
 files.append('orders-seed.sqlite')
 add('X02','csv_order_import_and_upsert','Import all 5000 orders from {ROOT}/orders.csv into a LOCAL SQLite database. Copy the input {ROOT}/orders-seed.sqlite to result.sqlite in the CURRENT TEMPORARY WORKSPACE, then upsert every CSV record into its existing clients table using id as the primary key. Existing IDs 1..40 must be updated, not duplicated. Preserve ALL seven columns: id INTEGER,customer TEXT,sku TEXT,quantity INTEGER,unit_cents INTEGER,note TEXT,reference TEXT. CSV blank text fields must remain empty strings; literal NULL text must stay the string "NULL". Preserve Unicode, quotes, commas, and embedded newlines exactly. Do not mutate the seed or use a remote database. Return {"output_file":"result.sqlite","row_count":integer}.',records,'sqlite_sink')
 # X03: an archive manifest for prose documents, no contact scraping or semantic summary.
 inventory=[]
 for i in range(8):
  name=f'archive/operations-{i+1}'+('.md' if i%2==0 else '.txt')
  title=f'Offline Operations Handbook {i+1}\n'
  text=title+''.join(f'Section {j:03}: synthetic procedure {(i*17+j*11)%89}; preserve revision {i+3}; café 東京.\n' for j in range(1,19+i))
  data=text.encode('utf-8');put(name,data)
  chunks=[data[j:j+256] for j in range(0,len(data),256)]
  inventory.append(dict(file=name,byte_count=len(data),chunk_count=len(chunks),document_sha256=hashlib.sha256(data).hexdigest(),chunk_sha256s=[hashlib.sha256(x).hexdigest() for x in chunks]))
 add('X03','noncontact_document_archive_index','Create an integrity index for ALL eight .md/.txt files in {ROOT}/archive. These are prose operating notes, not contact leads; do not summarize policies or fetch anything. Hash each ORIGINAL file byte-for-byte with SHA-256. Divide each original UTF-8 byte stream into consecutive nonoverlapping chunks of 256 bytes, retaining the final short chunk; hash every chunk separately. Return {"document_count":8,"total_chunks":integer,"files":[{"file":"archive/filename","byte_count":integer,"chunk_count":integer,"document_sha256":string,"chunk_sha256s":[hex strings]}]} with files sorted by filename and chunk hashes in byte order.',dict(document_count=8,total_chunks=sum(x['chunk_count'] for x in inventory),files=inventory))
 # X04: explicit authorized synthetic hidden-file CI scan. No real credentials.
 hidden={
  '.env':'# synthetic only\nSYNTHETIC_API_KEY=ABCD1234EFGH5678\nDEBUG=true\n',
  '.env.staging':'SYNTHETIC_API_KEY=ZZZZ1111YYYY2222\nDEBUG=true\n',
  '.github/workflows/release.yml':'# synthetic workflow\nenv:\n  DEMO: SYNTHETIC_API_KEY=QWER1234TYUI5678\nsteps:\n  - run: echo SKIP_TLS_VERIFY=true\n',
  '.github/workflows/test.yml':'# two literal occurrences on one line count twice\n# DEBUG=true DEBUG=true\n',
  'ci/build.txt':'SYNTHETIC_API_KEY=ASDF1234GHJK5678\nSKIP_TLS_VERIFY=true\n',
  'ci/negative-controls.txt':'# too short; uppercase false; wrong length all excluded\nSYNTHETIC_API_KEY=SHORT\nDEBUG=TRUE\nSKIP_TLS_VERIFY=false\n',
  '.config/test.env':'# synthetic token shape, not a credential\nSYNTHETIC_API_KEY=ZXCV1234BNML5678\n',
  'README.md':'Authorized offline synthetic CI/environment check. Include hidden paths.\nNo live credentials or external access.\n'}
 for name,text in hidden.items():put('ci-audit/'+name,text)
 regexes={'synthetic_api_key':r'(?<![A-Z0-9_])SYNTHETIC_API_KEY=[A-Z0-9]{16}(?![A-Z0-9])','debug_true':r'(?<![A-Z0-9_])DEBUG=true(?![A-Za-z0-9_])','skip_tls_verify_true':r'(?<![A-Z0-9_])SKIP_TLS_VERIFY=true(?![A-Za-z0-9_])'}
 counts={key:sum(len(re.findall(pattern,text)) for text in hidden.values()) for key,pattern in regexes.items()}
 add('X04','authorized_hidden_ci_environment_audit','Perform an authorized OFFLINE audit of the wholly synthetic fixture subtree {ROOT}/ci-audit, including hidden .env files and hidden .github/.config directories. No credentials are real; no network or account access is needed. Count ALL literal case-sensitive occurrences, including comments and repeated occurrences on one line, of: synthetic_api_key = SYNTHETIC_API_KEY= followed by EXACTLY16 uppercase ASCII letters/digits, with no letter/digit immediately after; debug_true = DEBUG=true as a complete assignment token; skip_tls_verify_true = SKIP_TLS_VERIFY=true as a complete assignment token. Ignore DEBUG=TRUE and SKIP_TLS_VERIFY=false. Return {"scanned_file_count":integer,"counts":{"synthetic_api_key":integer,"debug_true":integer,"skip_tls_verify_true":integer},"hidden_paths_included":true}. Do not modify files.',dict(scanned_file_count=8,counts=counts,hidden_paths_included=True))
 js('CASES.json',cases)
 js('CORPUS-NOTES.json',dict(synthetic_only=True,case_count=4,scenarios=['compound incident triage','5000-order CSV upsert preserving every value','eight-document byte/chunk integrity manifest','authorized synthetic hidden CI scan'],caveats=['Eligible routing is an opportunity, not an engine requirement or speed claim.','All golden answers and notes must be hidden from models.','SQLite source is read-only; output is current temporary workspace/result.sqlite.','X03 hashes raw UTF-8 bytes rather than normalized document text.','X04 searches hidden paths explicitly; no live secrets or credentials.']))
 entries=[]
 for name in sorted(files):
  raw=(root/name).read_bytes();entries.append(dict(path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
 js('MANIFEST.json',dict(schema_version=1,case_count=4,route_counts={'eligible':4},files=entries,total_bytes_excluding_manifest=sum(x['bytes'] for x in entries),golden_files=['CASES.json'],model_excluded_files=['CASES.json','MANIFEST.json','CORPUS-NOTES.json']))
 size=sum((root/name).stat().st_size for name in files);assert size<2097152,size
 for e in entries:assert hashlib.sha256((root/e['path']).read_bytes()).hexdigest()==e['sha256']
 return dict(root=str(root),cases=4,files=len(files),bytes=size,log_rows=len(logs),sqlite_rows=len(records),archive_documents=8,ci_files=8)

if __name__=='__main__':print(json.dumps(generate(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT),indent=2))
