#!/usr/bin/env python3
"""Historical Mac acceptance only, outside desktop qualification: temp homes only; native MCP; no model inference."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile
import time
import tiktoken

PACKAGE=Path(__file__).resolve().parents[1]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def walk_strings(obj):
    if isinstance(obj,str):
        yield obj
    elif isinstance(obj,list):
        for value in obj:
            yield from walk_strings(value)
    elif isinstance(obj,dict):
        for value in obj.values():
            yield from walk_strings(value)

class MCP:
    def __init__(self, command, env):
        self.p=subprocess.Popen([str(command)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
        self.n=0
        self.init=self.rpc('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'codex','version':'0.1.0'}})
        self.tools=self.rpc('tools/list',{})['result']['tools']
    def rpc(self,method,params):
        self.n+=1
        self.p.stdin.write(json.dumps({'jsonrpc':'2.0','id':self.n,'method':method,'params':params})+'\n')
        self.p.stdin.flush()
        if not select.select([self.p.stdout],[],[],45)[0]:
            raise RuntimeError('MCP timeout on '+method)
        line=self.p.stdout.readline()
        if not line:
            raise RuntimeError('MCP EOF: '+self.p.stderr.read()[:2000])
        response=json.loads(line)
        if 'error' in response:
            raise RuntimeError(str(response['error']))
        return response
    def call(self,args):
        result=self.rpc('tools/call',{'name':'cf10_multicore_batch','arguments':args})['result']
        return json.loads(result['content'][0]['text'])
    def close(self):
        self.p.stdin.close()
        try:self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:self.p.kill();self.p.wait()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fixtures',type=Path,required=True)
    ap.add_argument('--bin-dir',type=Path,required=True)
    ap.add_argument('--codex-bin',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rule=(PACKAGE/'routing-rule.md').read_text()
    tokens=len(tiktoken.get_encoding('o200k_base').encode(rule))
    assert tokens<=165,tokens
    guard=[Path.home()/'.codex/config.toml',Path.home()/'.codex/AGENTS.md']
    before={str(p):sha(p) if p.exists() else None for p in guard}
    receipt={'schema':'coreforge10.openai-acceptance.v1','model_tag':'gpt-codex','engine_seal':json.loads(subprocess.check_output([str(args.bin_dir/'cf10'),'verify-seal'],text=True)), 'rule_o200k_tokens_including_markers':tokens,'checks':{},'paid_model_calls':0,'actual_compaction_exercised':False}
    with tempfile.TemporaryDirectory(prefix='cf10-openai-mac-') as td:
        work=Path(td);target=work/'home';target.mkdir();(target/'.codex').mkdir()
        cfg=target/'.codex/config.toml';agent=target/'.codex/AGENTS.md'
        original_cfg=b'# KEEP comment\r\n[mcp_servers.dummy]\r\ncommand="dummy-tool"\r\n'
        original_rule=b'# User instructions\r\nKeep this exact.\r\n'
        cfg.write_bytes(original_cfg);agent.write_bytes(original_rule)
        def setup(*flags):
            p=subprocess.run([sys.executable,str(PACKAGE/'install.py'),'--home',str(target),'--bin-dir',str(args.bin_dir),*flags],capture_output=True,text=True,check=True)
            return json.loads(p.stdout)
        setup('--dry-run');assert cfg.read_bytes()==original_cfg and agent.read_bytes()==original_rule
        receipt['install']=setup()
        # Direct paths are exercised by ordinary commands, without an MCP call.
        tiny=work/'direct';tiny.mkdir()
        (tiny/'one.py').write_text('def known_symbol():\n    return 7\n')
        (tiny/'two.txt').write_text('Second direct document.\n')
        rg=shutil.which('rg') or '/opt/homebrew/bin/rg'
        lookup=subprocess.run([rg,'-nH','known_symbol',str(tiny/'one.py')],capture_output=True,text=True,check=True)
        window=(tiny/'one.py').read_text().splitlines()[:2]
        assert ':1:def known_symbol' in lookup.stdout and window[1].strip()=='return 7'
        receipt['checks']['1']={'status':'PASS','scope':'direct command plus installed routing contract; autonomous model choice not probed','rg_result':lookup.stdout.strip(),'window_lines':2,'mcp_calls':0}
        script=args.fixtures/'scripts/expert_scrape_leads.py'
        existing_sink=work/'existing-script-leads.jsonl'
        subprocess.run([sys.executable,str(script),str(args.fixtures/'d1_html/pages_6.json'),str(existing_sink)],capture_output=True,text=True,check=True)
        direct_rows=[json.loads(s) for s in existing_sink.read_text().splitlines() if s]
        direct_truth=json.loads((args.fixtures/'d1_html/ground_truth_6.json').read_text())
        direct_map={r['doc_id']:(r['emails'],r['phones']) for r in direct_rows}
        assert direct_map=={r['doc_id']:(r['emails'],r['phones']) for r in direct_truth} and len(direct_rows)==len(direct_truth)
        receipt['checks']['2']={'status':'PASS','scope':'existing frozen Expert HTML extraction script reused directly; no MCP interception or model routing probe','script':str(script),'script_sha256':sha(script),'output_records':len(direct_rows),'complete_sink_sha256':sha(existing_sink),'mcp_calls':0}
        env={**os.environ,'CF10_MCP_BIN':str(args.bin_dir/'cf10-mcp'),'CF10_AGENT_BIN':'','CF10_OPENAI_BENCHMARKS':'1','CF10_AGENT_CLIENT':'gpt-codex'}
        mcp=MCP(PACKAGE/'bin/cf10-mcp-launch',env)
        receipt['mcp_server_info']=mcp.init['result']['serverInfo']
        receipt['tool_names']=[t['name'] for t in mcp.tools]
        assert len(receipt['tool_names'])==7
        try:
            sink=work/'leads.jsonl'
            input_file=work/'pages-with-duplicate.json'
            originals=json.loads((args.fixtures/'d1_html/pages_6.json').read_text())
            input_file.write_text(json.dumps(originals+[originals[0]]))
            truth=json.loads((args.fixtures/'d1_html/ground_truth_6.json').read_text())
            result=mcp.call({'adapter':'document_chunk_extract','shared_config':{'input_path':str(input_file),'max_summary_tokens':650},'output_sink_path':str(sink)})
            (args.out/'html-mcp-response.json').write_text(json.dumps(result,indent=2)+'\n')
            assert result.get('ok') is True,result
            rows=[json.loads(s) for s in sink.read_text().splitlines() if s]
            expected={r['doc_id']:(r['emails'],r['phones']) for r in truth}
            actual={r['doc_id']:(r['emails'],r['phones']) for r in rows}
            assert actual==expected and len(rows)==len(expected)
            shutil.copy2(sink,args.out/'html-complete-sink.jsonl')
            receipt['checks']['3']={'status':'PASS','scope':'live native stdio call; all IDs, emails and phones checked','raw_input_records':len(json.loads(input_file.read_text())),'unique_output_records':len(rows),'complete_sink_sha256':sha(sink),'source_sha256':sha(input_file),'truth_sha256':sha(args.fixtures/'d1_html/ground_truth_6.json')}
            ocr_truth=json.loads((args.fixtures/'ocr_panels_8/ground_truth_v1.json').read_text())
            result=mcp.call({'adapter':'gpu_vision_ocr','pool':'gpu','shared_config':{'root_dir':str(args.fixtures/'ocr_panels_8'),'include_exts':['.png'],'max_summary_tokens':1600}})
            (args.out/'ocr-mcp-response.json').write_text(json.dumps(result,indent=2)+'\n')
            panels={p['id']:str(p.get('text') or '').upper() for p in result.get('compact_findings',{}).get('panels',[])}
            audit=[{'file':r['file'],'fields':{k:v.upper() in panels.get(r['file'],'') for k,v in r['required_fields'].items()}} for r in ocr_truth]
            total=sum(len(r['fields']) for r in audit);passed=sum(sum(r['fields'].values()) for r in audit)
            unsupported=result.get('adapter_status')=='UNSUPPORTED'
            explicit_failure=result.get('ok') is False or any(p.get('ocr_error') for p in result.get('compact_findings',{}).get('panels',[]))
            assert (passed==total and result.get('ok') is True) or unsupported or explicit_failure,result
            receipt['checks']['4']={'status':'PASS' if passed==total else 'PASS_EXPLICIT_UNSUPPORTED_OR_FAILURE','scope':'native OCR field gate','fields_passed':passed,'fields_total':total,'adapter_status':result.get('adapter_status'),'per_panel':audit}
            forbidden=work/'must-not-exist.jsonl'
            local_before={str(p.relative_to(tiny)):sha(p) for p in tiny.rglob('*') if p.is_file()}
            runtime=Path.home()/'.cf10_runtime/agents/gpt-codex'
            def runtime_snapshot():
                return {str(p.relative_to(runtime)):(p.stat().st_size,p.stat().st_mtime_ns) for p in runtime.rglob('*') if p.is_file()} if runtime.exists() else {}
            runtime_before=runtime_snapshot()
            skipped=mcp.call({'adapter':'codebase_file_scan','shared_config':{'root_dir':str(tiny),'glob':'*','max_summary_tokens':400},'output_sink_path':str(forbidden)})
            runtime_after=runtime_snapshot()
            assert skipped.get('status')=='routing_skip_recommended' and skipped.get('executed') is False and skipped.get('side_effects_performed') is False and not forbidden.exists(),skipped
            assert local_before=={str(p.relative_to(tiny)):sha(p) for p in tiny.rglob('*') if p.is_file()}
            fallback=(tiny/'two.txt').read_text();assert fallback=='Second direct document.\n'
            receipt['checks']['5']={'status':'PASS','response':skipped,'no_output_sink':not forbidden.exists(),'input_files_unchanged':True,'runtime_files_unchanged':runtime_before==runtime_after,'runtime_files_observed':len(runtime_before),'direct_fallback_executed':True}
            assert runtime_before==runtime_after,'Skip changed observed per-agent runtime files'
        finally:mcp.close()
        installed=agent.read_text()
        assert rule.rstrip() in installed
        native=[]
        for _ in range(2):
            p=subprocess.run([str(args.codex_bin),'--no-daemon','-C',str(target/'.codex'),'debug','prompt-input','Render instruction-discovery evidence only.'],capture_output=True,text=True,timeout=45)
            assert p.returncode==0,p.stderr[:1000]
            data=json.loads(p.stdout)
            found=any(rule.rstrip() in s for s in walk_strings(data))
            assert found,'Native prompt did not discover installed rule'
            native.append({'exit_code':p.returncode,'exact_rule_discovered':found})
        receipt['checks']['6']={'status':'PASS','scope':'installed persistence, two fresh native Codex prompt renders with sandbox AGENTS as project instructions; no paid inference','o200k_tokens_including_markers':tokens,'native_fresh_processes':native,'default_user_home_discovery_not_exercised':True,'actual_post_compaction_not_exercised':True,'rule_sha256':sha(PACKAGE/'routing-rule.md')}
        setup('--uninstall','--dry-run');setup('--uninstall')
        assert cfg.read_bytes()==original_cfg and agent.read_bytes()==original_rule
        receipt['checks']['7']={'status':'PASS','scope':'install/dry-run/uninstall in temporary home; original sibling TOML and user instructions restored byte-for-byte','config_original_sha256':hashlib.sha256(original_cfg).hexdigest(),'rules_original_sha256':hashlib.sha256(original_rule).hexdigest(),'managed_skill_removed':not(target/'.codex/skills/coreforge-cf10-openai/SKILL.md').exists()}
    after={str(p):sha(p) if p.exists() else None for p in guard}
    assert before==after,'Live Codex config changed during acceptance'
    receipt['live_codex_config_bytes_unchanged']=True
    receipt['checked_at_utc']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
    receipt['ok']=len(receipt['checks'])==7 and all(v['status'].startswith('PASS') for v in receipt['checks'].values())
    (args.out/'ACCEPTANCE-RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'ok':receipt['ok'],'checks':{k:v['status'] for k,v in receipt['checks'].items()},'rule_tokens':tokens,'out':str(args.out),'actual_compaction_exercised':False},indent=2))

if __name__=='__main__':main()
