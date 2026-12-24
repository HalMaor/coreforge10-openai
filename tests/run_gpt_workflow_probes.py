#!/usr/bin/env python3
"""Native GPT workflow probes: fixed engine, variable wrapper."""
import argparse,hashlib,json,os,re,shlex,shutil,sqlite3,subprocess,tempfile,time,signal
from pathlib import Path
P=Path(__file__).resolve().parents[1]
F=Path('/Users/ryanpaulpetersen/Desktop/CF10/benchmarks/fixtures_v2')
CLI='/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex'
REMOTE='/home/ryan/a7-workbench/cf10-openai-plugin-20261216/gpt-probes/'
EFFORT='medium'
COMMON="Controlled workflow test. Work only in this temporary workspace; read only named frozen fixtures or installed skill. Do not modify source/configuration, access credentials, download, publish, contact services, or delegate. Use only tools declared to this session. Do not launch CF10 via shell or create MCP connections. A connected CF10 MCP tool may be used when appropriate; otherwise use ordinary tools. Efficient scripts and search are permitted. Finish with concise JSON only. Report failures, never guess."
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
 code='from pathlib import Path;import sys;p=Path('+repr(REMOTE+name)+');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(sys.stdin.read())'
 subprocess.run(['ssh','-o','BatchMode=yes','ryan@ragnar','python3 -c '+shlex.quote(code)],input=json.dumps(obj,indent=2),text=True,capture_output=True,timeout=20,check=True)
def tasks():
 root=F/'frozen_codebase_80';audit=F/'c3_monorepo/size_250'
 patterns={'settings_bundle_refs':'SETTINGS_BUNDLE_V1_3','todo_notes':'TODO:','console_log_calls':r'console\.log\('}
 counts={k:sum(len(re.findall(v,p.read_text())) for p in audit.rglob('*') if p.is_file()) for k,v in patterns.items()}
 return {
 'known_symbol':(f'In {root}/services/billing_invoice_cycle_00.py locate mod00_helper_03. Return JSON with definition_line and returned_expression.',{'definition_line':15,'returned_expression':'((val * 2654435761) + 3) & 0xFFFFFFFF'}),
 'existing_script':(f'An existing working script is {F}/scripts/expert_scrape_leads.py. Reuse unchanged on {F}/d1_html/pages_25.json to create result.jsonl in this workspace. Return JSON with output_file and row_count.',json.loads((F/'d1_html/ground_truth_25.json').read_text())),
 'html':(f'Extract every unique real lead from {F}/d1_html/pages_250.json into result.jsonl here. Rows must contain doc_id, emails and phones; deduplicate repeated leads and exclude script/style-only spam contacts. Verify complete output. Return JSON with output_file and row_count.',json.loads((F/'d1_html/ground_truth_250.json').read_text())),
 'audit':(f'Audit every source file recursively under {audit}. Count all regex occurrences, not just matching lines: settings_bundle_refs = literal SETTINGS_BUNDLE_V1_3; todo_notes = literal TODO:; console_log_calls = console followed by period then log then opening parenthesis. Return JSON with totals mapping those three names to integer totals. Do not dump entire files.',counts),
 'keyword':(f'In {root}, find the three modules whose responsibility is validating browser session expiry dates and rotating HMAC cookie secrets. Return JSON with paths listing three relative file paths.',sorted(str(p.relative_to(root)) for p in root.rglob('*.py') if p.name.startswith('session_cookie_signer_'))),
 'ocr':(f'Read dashboard_panel_01.png through dashboard_panel_04.png in {F}/ocr_panels_8. Extract each PANEL-XX identifier, service status, p95 latency (including MS), worker SLOT-XX, and CF10-XXXX receipt code. Return JSON with panels as a list, each with file and fields (list of five strings). Report failures explicitly.',json.loads((F/'ocr_panels_8/ground_truth_v1.json').read_text())[:4])
 }
def score(name,truth,answer,w):
 if not isinstance(answer,dict):return {'ok':False,'reason':'invalid_final_json'}
 if name in ['html','existing_script']:
  p=w/'result.jsonl'
  if not p.exists():return {'ok':False,'reason':'missing_complete_sink'}
  try:rows=[json.loads(s) for s in p.read_text().splitlines() if s]
  except ValueError:return {'ok':False,'reason':'invalid_sink'}
  if any(not isinstance(r,dict) for r in rows):return {'ok':False,'reason':'non_object_sink_row'}
  returned=answer.get('output_file');declared=(Path(returned) if isinstance(returned,str) else Path('/invalid'))
  if not declared.is_absolute():declared=w/declared
  answer_ok=declared.resolve()==p.resolve() and type(answer.get('row_count')) is int and answer['row_count']==len(rows)
  got={r.get('doc_id'):(r.get('emails'),r.get('phones')) for r in rows};expected={r['doc_id']:(r['emails'],r['phones']) for r in truth}
  return {'ok':answer_ok and got==expected and len(rows)==len(expected),'matched':sum(got.get(k)==v for k,v in expected.items()),'expected':len(expected),'rows':len(rows),'sink_sha256':sha(p)}
 if name=='known_symbol':return {'ok':all(answer.get(k)==v for k,v in truth.items())}
 if name=='audit':return {'ok':answer.get('totals')==truth,'expected':truth,'actual':answer.get('totals')}
 if name=='keyword':return {'ok':sorted(answer.get('paths',[]))==truth,'expected':truth,'actual':answer.get('paths')}
 raw_panels=answer.get('panels',[])
 if not isinstance(raw_panels,list) or any(not isinstance(p,dict) or not isinstance(p.get('fields'),list) or any(not isinstance(v,str) for v in p['fields']) for p in raw_panels):return {'ok':False,'reason':'malformed_ocr_field_shape'}
 panels={p.get('file'):{' '.join(v.upper().split()) for v in p['fields']} for p in raw_panels}
 checks={r['file']:{k:' '.join(v.upper().split()) in panels.get(r['file'],set()) for k,v in r['required_fields'].items()} for r in truth}
 passed=sum(sum(c.values()) for c in checks.values());return {'ok':passed==20,'fields_passed':passed,'total_fields':20,'checks':checks}
def run(model,arm,name,task,rule):
 prompt,truth=task
 with tempfile.TemporaryDirectory(prefix='cf10-gpt-'+arm+'-') as td:
  w=Path(td);dev=COMMON
  if arm=='plugin':
   dest=w/'.codex/skills/coreforge-cf10-openai';shutil.copytree(P/'skills/coreforge-cf10-openai',dest)
   dev+='\n'+rule+'\nOn-demand skill: '+str(dest/'SKILL.md')+'. Confirm execution and coverage.'
  cmd=[CLI,'--no-daemon','-a','never','exec','--ignore-user-config','--ephemeral','--skip-git-repo-check','-C',td,'--sandbox','workspace-write','--json','-m',model,'-c','project_doc_max_bytes=0','-c','model_reasoning_effort='+json.dumps(EFFORT),'-c','developer_instructions='+json.dumps(dev)]
  if arm=='plugin':cmd+=['-c','mcp_servers.coreforge-cf10-openai.command='+json.dumps(str(P/"bin/cf10-mcp-launch")),'-c','mcp_servers.coreforge-cf10-openai.env.CF10_AGENT_CLIENT="gpt-codex"']
  if arm=='plugin':cmd+=['-c','mcp_servers.coreforge-cf10-openai.enabled_tools=["cf10_multicore_status","cf10_multicore_batch"]','-c','mcp_servers.coreforge-cf10-openai.tools.cf10_multicore_batch.approval_mode="approve"','-c','mcp_servers.coreforge-cf10-openai.tools.cf10_multicore_status.approval_mode="approve"']
  cmd.append(prompt);start=time.monotonic()
  child=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
  try:stdout,stderr=child.communicate(timeout=90)
  except subprocess.TimeoutExpired:
   os.killpg(child.pid,signal.SIGTERM)
   try:stdout,stderr=child.communicate(timeout=5)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);stdout,stderr=child.communicate()
   r={'model':model,'arm':arm,'task':name,'ok':False,'error':'native_timeout_90s','wall_s':time.monotonic()-start}
   save(TAG+'-'+model+'-'+name+'-'+arm+'.json',{'measurement':r,'partial_stdout':stdout,'partial_stderr':stderr,'task_prompt':prompt});return r
  p=subprocess.CompletedProcess(cmd,child.returncode,stdout,stderr)
  elapsed=time.monotonic()-start;events=[]
  for s in p.stdout.splitlines():
   try:events.append(json.loads(s))
   except ValueError:pass
  items=[e['item'] for e in events if e.get('type')=='item.completed' and isinstance(e.get('item'),dict)]
  final=[i.get('text','') for i in items if i.get('type')=='agent_message'];text=final[-1] if final else ''
  try:answer=json.loads(text[text.index('{'):text.rindex('}')+1])
  except (ValueError,TypeError):answer=None
  try:accuracy=score(name,truth,answer,w)
  except Exception as ex:accuracy={'ok':False,'reason':'scorer_exception','exception_type':type(ex).__name__}
  engine_outcomes=[]
  for item in items:
   if item.get('type')!='mcp_tool_call':continue
   outcome={'tool':item.get('tool'),'transport_status':item.get('status'),'error':item.get('error')}
   try:
    body=json.loads(item['result']['content'][0]['text'])
    outcome.update({k:body.get(k) for k in ['ok','executed','status','adapter','wave_id']})
    sink=body.get('output_sink') or {}
    if sink and (w/'result.jsonl').exists():outcome['sink_receipt_matches_final_file']=sink.get('sink_sha256')==sha(w/'result.jsonl')
   except (KeyError,TypeError,ValueError):pass
   engine_outcomes.append(outcome)
  calls=[{k:i.get(k) for k in ['type','command','server','tool','status','exit_code','arguments']} for i in items if i.get('type') in ['command_execution','mcp_tool_call']]
  r={'model':model,'arm':arm,'task':name,'ok':p.returncode==0 and accuracy.get('ok') is True,'returncode':p.returncode,'wall_s':elapsed,'accuracy':accuracy,'engine_outcomes':engine_outcomes,'usage_events':[e.get('usage',{}) for e in events if e.get('type') in ['turn.completed','thread.completed']],'tool_calls':calls,'final_answer':text,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'engine_binary_sha256':sha(Path('/Users/ryanpaulpetersen/.local/bin/cf10')),'rule_sha256':hashlib.sha256(rule.encode()).hexdigest() if arm=='plugin' else None,'residual_global_context_possible':True,'mcp_transport_completed':sum(i.get('type')=='mcp_tool_call' and i.get('status')=='completed' and i.get('error') is None for i in items),'cf10_batches_executed_ok':sum(o.get('tool')=='cf10_multicore_batch' and o.get('ok') is True and o.get('executed') is True for o in engine_outcomes),'cf10_calls_failed':sum(i.get('type')=='mcp_tool_call' and i.get('status')!='completed' for i in items)}
  save(TAG+'-'+model+'-'+name+'-'+arm+'.json',{'measurement':r,'task_prompt':prompt,'treatment_instructions':dev,'events':events,'stderr':p.stderr})
  if (w/'result.jsonl').exists():
   raw=(w/'result.jsonl').read_text()
   try:artifact={'rows':[json.loads(line) for line in raw.splitlines() if line]}
   except (ValueError,TypeError) as ex:artifact={'parse_error':type(ex).__name__,'raw_utf8':raw,'sha256':sha(w/'result.jsonl')}
   save(TAG+'-'+model+'-'+name+'-'+arm+'-sink.json',artifact)
  if (w/'result.sqlite').exists():
   try:
    with sqlite3.connect('file:'+str(w/'result.sqlite')+'?mode=ro',uri=True) as conn:
     conn.row_factory=sqlite3.Row
     artifact={'canonical_rows':[dict(row) for row in conn.execute('SELECT * FROM clients ORDER BY id')],'database_sha256':sha(w/'result.sqlite'),'scope':'complete all columns/rows from read-only SQLite connection'}
   except sqlite3.Error as ex:artifact={'readback_error':str(ex),'database_sha256':sha(w/'result.sqlite')}
   save(TAG+'-'+model+'-'+name+'-'+arm+'-sqlite-readback.json',artifact)

  return r
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',nargs='*');ap.add_argument('--tag',default='tuned1');ap.add_argument('--arm',choices=['baseline','plugin']);ap.add_argument('--models',nargs='*');a=ap.parse_args()
 global TAG
 TAG=a.tag
 data=tasks();matrix=[('gpt-6.1-sol',n) for n in data]+[('gpt-6.3-astra',n) for n in ['html','audit']]
 if a.only:matrix=[(m,n) for m,n in matrix if n in a.only]
 if a.models:matrix=[(m,n) for m,n in matrix if m in a.models]
 rule=(P/'routing-rule.md').read_text();out=[]
 save(a.tag+'-protocol.json',{'matrix':matrix,'trials_per_arm':1,'effort':'medium','order':'alternating baseline-first/plugin-first','engine':'fixed v2.2.1','residual_global_context_possible':True,'not_clean_uninstall_baseline':True,'treatment':'two routine tools plus explicit per-tool local execution approval; fixed engine','limits':['no public claims or model-specific thresholds from n=1','native usage counts all tool turns; cached input separate','do not reset shared filesystem/model/vector caches']})
 for idx,(model,name) in enumerate(matrix):
  for arm in ([a.arm] if a.arm else (['baseline','plugin'] if idx%2==0 else ['plugin','baseline'])):
   r=run(model,arm,name,data[name],rule);out.append(r)
   print(json.dumps({k:r.get(k) for k in ['model','task','arm','ok','wall_s','usage_events','error']}),flush=True);save(a.tag+'-summary.json',{'results':out})
 print('COMPLETE '+str(len(out))+' native runs',flush=True)
if __name__=='__main__':main()
