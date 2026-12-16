#!/usr/bin/env python3
"""Final source-copy/rollback and native prompt checks; no inference or live install."""
import argparse,hashlib,json,os,shlex,subprocess,sys,tempfile,tomllib
from pathlib import Path
import tiktoken

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--bins',type=Path,default=Path.home()/'.local/bin');args=ap.parse_args()
 P=args.package.resolve();source=json.loads((P/'plugin.json').read_text());rule=(P/'routing-rule.md').read_text()
 counts={n:len(tiktoken.get_encoding(n).encode(rule)) for n in ['o200k_base','cl100k_base']};assert max(counts.values())<=200
 guards=[Path.home()/'.codex/config.toml',Path.home()/'.codex/AGENTS.md'];before={str(p):sha(p) for p in guards}
 with tempfile.TemporaryDirectory(prefix='cf10-final-six-file-') as td:
  root=Path(td)/'home';(root/'.codex').mkdir(parents=True)
  cfg=root/'.codex/config.toml';agent=root/'.codex/AGENTS.md'
  original_cfg=b'# preserve sibling\r\n[mcp_servers.dummy]\r\ncommand="dummy"\r\n'
  original_rule=b'# preserve user guidance\r\n'
  cfg.write_bytes(original_cfg);agent.write_bytes(original_rule)
  def setup(*flags):
   p=subprocess.run([sys.executable,str(P/'install.py'),'--home',str(root),'--bin-dir',str(args.bins),*flags],capture_output=True,text=True,check=True);return json.loads(p.stdout)
  setup('--dry-run');assert cfg.read_bytes()==original_cfg and agent.read_bytes()==original_rule
  installed=setup();state=json.loads((root/'.local/share/coreforge10/openai-codex/install-state.json').read_text())
  files={}
  for rel,h in state['files'].items():
   target=root/rel;src=P/'skills/coreforge-cf10-openai'/target.relative_to(root/'.agents/skills/coreforge-cf10-openai')
   assert target.read_bytes()==src.read_bytes() and sha(target)==h
   files[rel]=h
  assert len(files)==6,files
  model_ref=root/'.agents/skills/coreforge-cf10-openai/references/model-guidance.md';assert model_ref.is_file()
  assert 'references/model-guidance.md' in (root/'.agents/skills/coreforge-cf10-openai/SKILL.md').read_text()
  server=tomllib.loads(cfg.read_text())['mcp_servers']['cf10-multicore']
  assert server['enabled_tools']==['cf10_multicore_status','cf10_multicore_batch'] and server['tools']['cf10_multicore_batch']['approval_mode']=='approve'
  cli='/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex';prompt_checks=[]
  def strings(v):
   if isinstance(v,str):yield v
   elif isinstance(v,dict):
    for a in v.values():yield from strings(a)
   elif isinstance(v,list):
    for a in v:yield from strings(a)
  for _ in range(2):
   r=subprocess.run([cli,'--no-daemon','-C',str(root/'.codex'),'debug','prompt-input','Verify instruction availability only.'],capture_output=True,text=True,timeout=45,check=True)
   found=any(rule.rstrip() in s for s in strings(json.loads(r.stdout)));assert found;prompt_checks.append({'exact_rule_discovered':True,'scope':'sandbox project instructions, not default home or actual compaction'})
  assert setup()['action']=='already_installed'
  foreign=root/'.agents/skills/coreforge-cf10-openai/foreign-user-note.txt';foreign.write_text('preserve this')
  setup('--uninstall','--dry-run');setup('--uninstall')
  assert cfg.read_bytes()==original_cfg and agent.read_bytes()==original_rule and foreign.read_text()=='preserve this'
  assert all(not(root/rel).exists() for rel in files)
 assert before=={str(p):sha(p) for p in guards}
 license_bytes=(P/'LICENSE').read_bytes();assert len(license_bytes)==1100 and license_bytes.startswith(b'MIT License\n')
 assert hashlib.sha256(license_bytes).hexdigest()=='0f04f99b0b0938c1c5797ec51f2ae5ab5e12a886c2e482ed153aba02e36a1a2f'
 assert source['license']=='MIT' and source['author']['email']=='admin@coreforge10.com'
 out={'schema':'coreforge10.openai-final-package-validation.v3','ok':True,'package_version':source['version'],'rule_tokens':counts,'owned_skill_file_count':len(files),'all_owned_bytes_match_source':True,'owned_file_hashes':files,'model_guidance_link_resolves':True,'native_prompt_checks':prompt_checks,'original_config_and_rules_restored':True,'foreign_file_preserved':True,'all_owned_skill_files_removed':True,'live_config_hashes_unchanged':True,'live_config_guard_hashes':before,'license_bytes':len(license_bytes),'license_sha256':hashlib.sha256(license_bytes).hexdigest(),'manifest_license':'MIT','contact':'admin@coreforge10.com','paid_model_calls':0,'actual_compaction_exercised':False,'default_user_home_discovery_exercised':False,'git_commit_performed':False}
 code='from pathlib import Path;import sys;Path("/home/ryan/a7-workbench/cf10-openai-plugin-20261216/package/acceptance/CURRENT-PACKAGE-VALIDATION.json").write_text(sys.stdin.read())'
 subprocess.run(['ssh','-o','BatchMode=yes','ryan@ragnar','python3 -c '+shlex.quote(code)],input=json.dumps(out,indent=2)+'\n',text=True,check=True)
 print(json.dumps({'ok':True,'owned_files':len(files),'rule_tokens':counts,'fresh_prompts':len(prompt_checks),'license_bytes':len(license_bytes),'live_configs_unchanged':True}))
if __name__=='__main__':main()
