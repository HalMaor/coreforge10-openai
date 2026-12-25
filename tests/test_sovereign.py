"""Isolated stdio, status privacy, co-installation and migration tests."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"server"))
import cf10_mcp_bridge as b


def rpc(i, method, **params):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params}


def init(name="codex"):
    return rpc(1, "initialize", clientInfo={"name": name, "version": "test"},
               protocolVersion=b.PROTOCOL, capabilities={})


def call(i=3, name=b.TOOLS[0]):
    return rpc(i, "tools/call", name=name, arguments={})


class Isolation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="private test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.root), CF10_AGENT_CLIENT="claude",
                        CF10_HERMETIC_PATH="1", CF10_AGENT_BIN=str(self.root/"cf10-agent"),
                        PYTHONDONTWRITEBYTECODE="1")
        self.launcher = [sys.executable, "-I", "-B", str(ROOT/"server/cf10_mcp_bridge.py")]

    def exchange(self, msgs, env=None, launcher=None):
        r = subprocess.run(launcher or self.launcher, input="".join(json.dumps(m)+"\r\n" for m in msgs),
                           text=True, env=env or self.env, cwd=self.root,
                           capture_output=True, check=True, timeout=8)
        self.assertEqual(r.stderr, "")
        return [json.loads(line) for line in r.stdout.splitlines()]

    def stub(self):
        cli = self.root/"cf10"
        cli.write_text("""#!/bin/sh
echo verification >> "$HOME/events"
echo '{"version":"3.1.6","valid":true}'
""")
        cli.chmod(0o700)
        agent = self.root/"cf10-agent"
        agent.write_text("""#!/usr/bin/env python3
import os,sys,json
assert os.getenv("CF10_AGENT_CLIENT")=="gpt-codex"
for line in sys.stdin:
    m=json.loads(line)
    if "id" not in m:continue
    with open(os.environ["HOME"]+"/events","a") as f:print(m["method"],file=f)
    if m["method"]=="initialize":
        assert m["params"]["clientInfo"]["name"]=="codex"
        result={"serverInfo":{"name":"old","version":"3.1.6"}}
    elif m["method"]=="tools/list":
        result={"tools":[dict(name=n)for n in ['cf10_multicore_status','cf10_multicore_batch','cf10_grade_run','other']]}
    else:
        if m["params"]["name"]=="cf10_multicore_batch":sys.exit()
        result={"content":[dict(type="text",text=json.dumps(dict(version='3.1.6',license_valid=True)))]}
    print(json.dumps(dict(id=m["id"],result=result)),flush=True)
""")
        agent.chmod(0o700)

    def test_private_identity_only(self):
        for f in ("mcp.json","mcp.windows.json"):
            self.assertEqual(list(json.loads((ROOT/f).read_bytes())["mcpServers"]), [b.SLUG])
        self.assertEqual(list(tomllib.loads((ROOT/"config.toml.example").read_text())["mcp_servers"]),[b.SLUG])
        for host in ("Codex", "codex_cli_rs", "codex-mcp-client", "ChatGPT", "OpenAI Codex"):
            self.assertTrue(b.host_allowed(init(host)["params"], "python"))
            self.assertFalse(b.host_allowed(init(host)["params"], "cursor"))

    def test_imports_inert_before_engine_discovery_and_reinit(self):
        self.stub()
        for host in ("Grok Build","Claude Code","Cursor","Gemini CLI","Antigravity","codex-fake","",None,7):
            msgs = [init(host), rpc(2, "tools/list"), call(), init(), call(5)]
            replies = self.exchange(msgs, {**self.env, "CF10_AGENT_CLIENT":"gpt-codex"})
            self.assertEqual(replies[1]["result"]["tools"], [])
            self.assertTrue(replies[2]["result"]["isError"])
            self.assertIn("error", replies[3])
            self.assertTrue(replies[4]["result"]["isError"])
        self.assertFalse((self.root/"events").exists())
        self.assertFalse((self.root/".codex").exists())

    def test_protocol_order_and_windows_entry(self):
        before, first, second = self.exchange([call(), init("Grok"), rpc(2, "tools/list")],
                       launcher=[sys.executable, str(ROOT/"windows_launch.py")])
        self.assertIn("error", before)
        self.assertIn("passive", first["result"]["serverInfo"]["version"])
        self.assertFalse(second["result"]["tools"])

    def test_filtered_tools_real_rpc_and_no_write_replay(self):
        self.stub()
        replies = self.exchange([init(), rpc(2, "tools/list"), call(), call(4,"cf10_grade_run"),
                                 call(5,b.TOOLS[1])])
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], b.SLUG)
        self.assertEqual([t["name"] for t in replies[1]["result"]["tools"]], list(b.TOOLS))
        self.assertIn("error", replies[3])
        self.assertIn("execution_unknown", str(replies[4]))
        self.assertEqual((self.root/"events").read_text().splitlines(),
                         ["verification","initialize","tools/list","tools/call","tools/call"])
        full = self.exchange([init(),rpc(2,"tools/list")],{**self.env, "CF10_OPENAI_BENCHMARKS":"1"})
        self.assertEqual(len(full[1]["result"]["tools"]),3)

    def test_session_lock_across_distinct_parents_and_release(self):
        # Hold the same thread lock in this process, then start a second bridge.
        env = {**self.env,"CODEX_THREAD_ID":"same-thread"}
        with patch.dict(os.environ, env), patch.object(os,"getppid",return_value=1):
            active, lock = b.session_claim("codex")
        self.assertTrue(active)
        self.assertIsNotNone(lock)
        msgs = [init(), rpc(2, "tools/list")]
        with lock:
            self.assertEqual(len(self.exchange(msgs,env)[1]["result"]["tools"]),0)
            self.assertEqual(len(self.exchange(msgs,{**env,"CODEX_THREAD_ID":"other"})[1]["result"]["tools"]),2)
        self.assertEqual(len(self.exchange(msgs,env)[1]["result"]["tools"]),2)

    def test_status_privacy_setup_and_recovery(self):
        sensitive={"email":"test@example.invalid","home":"/home/test-private",
                   "device_redemption_secret":"SECRET","envelope":"cf9lic_TEST"}
        for code in b.LICENSE_CODES:
            for opened in (False,True):
                status={"license":{"valid":False,"code":code,"setup":{"opened":opened,**sensitive}},**sensitive}
                reply={"result": {**b.tool_result(status,False), "structuredContent":status}}
                b.safe_status(reply["result"])
                b.annotate_setup(b.TOOLS[0],reply)
                data=json.loads(reply["result"]["content"][0]["text"])
                for val in sensitive.values():
                    self.assertNotIn(val,str(reply))
                self.assertFalse(data["ready"])
                self.assertEqual("trial_command" in data,not opened and code in ("LICENSE_REQUIRED","LICENSE_MISSING"))
                if opened and code=="LICENSE_MISSING":
                    self.assertIn("already opened",data["next_action"])
                self.assertNotIn("delegated",str(reply))

    def test_current_trial_notice_and_handoff(self):
        raw = (ROOT/"skills"/b.SLUG/"references/trial.md").read_text()
        self.assertIn(b.TERMS_SHA, raw)
        self.assertNotIn("authorize me", raw)
        for msg in (dict(activated=True, notice=b.NOTICE),
                    dict(pending=True, user_code="ABCD-EF12",
                         approval_url="https://coreforge10.com/approve/?code=ABCD-EF12")):
            result = b.tool_result({**msg, "device_redemption_secret":"PRIVATE"},False)
            b.safe_status(result)
            self.assertNotIn("PRIVATE",str(result))
            self.assertIn(b.NOTICE if "activated" in msg else msg["approval_url"],str(result))


    def test_rev3_legacy_activation_and_no_reissue(self):
        events = []
        lease = self.root/".cf10_runtime/state/node_lease.signed.json"
        key, token = "cf9lic_" + "x"*30, "z"*32
        def command(cli, verb, *args):
            events.append(verb)
            if verb == "verify-seal":
                return 0, dict(valid=True, sealed_binary=True, version="3.1.6")
            if verb == "license-status":
                if lease.exists():
                    return 0, dict(valid=True, license_id="lic_test")
                return 3, dict(ok=False, code="LICENSE_MISSING")
            self.assertEqual(verb, "activate")
            self.assertEqual(args[1], key)
            Path(args[-1]).write_text("signed")
            return 0, dict(activated=True, tier="eval_trial", license_id="lic_test")
        fields = dict(ok=True, license_key=key, license_id="lic_test", revoke_token=token,
                      tier="eval_trial", consent_recorded=True, agreement_version=b.TERMS)
        with patch.dict(os.environ, self.env, clear=True), patch.object(b, "_legacy_run", command), \
             patch.object(b, "_legacy_mint", return_value=fields) as mint:
            for env in ("CF10_SETUP_EXISTING", "CF10_NO_AUTO_TRIAL"):
                with patch.dict(os.environ, {env:"1"}):
                    self.assertFalse(b.activate_legacy("cli", "3.1.6"))
            self.assertFalse(b.activate_legacy("cli", "3.2.0"))
            self.assertFalse(events)
            self.assertTrue(b.activate_legacy("cli", "3.1.6"))
            self.assertFalse(b.activate_legacy("cli", "3.1.6"))
            mint.assert_called_once_with("")
            for name in ("trial_consent_receipt.json", "trial_revoke.json", lease.name):
                path = lease.parent/name
                self.assertNotIn(key, path.read_text())
                if os.name != "nt":
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(token, (lease.parent/"trial_consent_receipt.json").read_text())
            self.assertEqual(events.count("activate"), 1)

    def test_rev3_compact_setup_requires_explicit_cli_missing(self):
        compact = dict(version="3.1.6", seal_valid=True, license_valid=False, setup={"status":"activation_required"})
        self.assertTrue(b.missing_refusal(b.TOOLS[0], b.tool_result(compact,False)))
        self.assertFalse(b.missing_refusal(b.TOOLS[0], b.tool_result({**compact,"code":"LICENSE_EXPIRED"},False)))
        for reason in ("LICENSE_EXPIRED","LICENSE_INVALID","LICENSE_REQUIRED","LICENSE_SUSPENDED"):
            with patch.dict(os.environ, self.env, clear=True), patch.object(b, "_legacy_mint") as mint, \
                 patch.object(b, "_legacy_run", side_effect=[(0,dict(version="3.1.6",sealed_binary=True,valid=True)),
                                                            (3,dict(ok=False,code=reason))]):
                self.assertFalse(b.activate_legacy("cli","3.1.6"))
                mint.assert_not_called()

    def test_rev3_only_definite_refusals(self):
        base = dict(ok=False, code="LICENSE_MISSING")
        self.assertTrue(b.missing_refusal(b.TOOLS[1], b.tool_result(base,True)))
        for change in [dict(side_effects_performed=True), dict(executed=True), dict(ok=True),
                       dict(seal_valid=False), dict(code="LICENSE_EXPIRED"), dict(code="LICENSE_REQUIRED"),
                       dict(executed=None), dict(license_valid=True), dict(status="execution_unknown")]:
            self.assertFalse(b.missing_refusal(b.TOOLS[1], b.tool_result({**base,**change},True)))
        self.assertFalse(b.missing_refusal(b.TOOLS[1], b.tool_result(base,False)))
        self.assertFalse(b.missing_refusal(b.TOOLS[1], dict(b.tool_result(base,True),structuredContent={})))

    def test_rev3_legacy_retry_and_native_single_dispatch(self):
        for version, retries in [("3.1.6",1), ("3.2.0",0)]:
            messages = iter([init(), rpc(2, "tools/list"), rpc(3,"tools/call",name=b.TOOLS[1],
                             arguments={"adapter":"large_file_reduce"}), None])
            calls, writes = [], []
            def request(child, ident, method, params):
                if method == "initialize":
                    return {"result":{"serverInfo":{"version":version}}}
                if method == "tools/list":
                    return {"result":{"tools":[{"name":k} for k in b.TOOLS]}}
                calls.append(ident)
                if retries and len(calls)==1:
                    return {"result":b.tool_result(dict(ok=False,code="LICENSE_MISSING"),True)}
                return {"result":b.tool_result(dict(ok=True, count=92),False)}
            def read(*args):
                value = next(messages)
                return value, False
            from unittest.mock import MagicMock
            with patch.object(b,"read_frame",read),patch.object(b,"write_frame",lambda stream,x,*a:writes.append(x)), \
                 patch.object(b,"session_claim",return_value=(True,None)),patch.object(b,"parent_name",return_value="codex"), \
                 patch.object(b,"find_engine",return_value=([], "fake")),patch.object(b,"open_engine",return_value=MagicMock()), \
                 patch.object(b,"request",request),patch.object(b,"activate_legacy",return_value=True) as activate:
                b.serve()
            self.assertEqual(activate.call_count,retries)
            self.assertEqual(len(calls),1+retries)
            obj = json.loads(writes[-1]["result"]["content"][0]["text"])
            self.assertEqual(obj["count"],92)
            self.assertEqual("trial_notice" in obj,bool(retries))

    def test_no_stale_shared_skill_or_foreign_clobber(self):
        shared = self.root/".agents/skills"/b.SLUG/"SKILL.md"
        shared.parent.mkdir(parents=True)
        shared.write_text("owner copy")
        args=[sys.executable, str(ROOT/"install.py"),"--home",str(self.root),"--bin-dir",str(self.root/"empty")]
        denied=subprocess.run(args,env=self.env,capture_output=True)
        self.assertNotEqual(denied.returncode,0)
        self.assertEqual(shared.read_text(),"owner copy")
        self.assertFalse((self.root/".codex").exists())

    def test_preserve_sibling_and_reject_duplicate_on_update(self):
        cfg=self.root/".codex/config.toml"
        cfg.parent.mkdir()
        cfg.write_text('[mcp_servers.cf10-ragnar]\ncommand="ssh"\nargs=["other","cf10-agent"]\n')
        args=[sys.executable, str(ROOT/"install.py"),"--home",str(self.root),"--bin-dir",str(self.root/"empty")]
        subprocess.run(args,env=self.env,check=True,capture_output=True)
        self.assertFalse((self.root/".agents").exists())
        self.assertTrue((self.root/".codex/skills"/b.SLUG/"SKILL.md").is_file())
        with cfg.open("a") as f:
            f.write('\n[mcp_servers.second]\ncommand="python"\nargs=["/x/cf10_mcp_bridge.py"]\n')
        original=cfg.read_bytes()
        self.assertNotEqual(subprocess.run(args,env=self.env,capture_output=True).returncode,0)
        self.assertEqual(original,cfg.read_bytes())

    def test_recreated_directory_survives(self):
        args=[sys.executable, str(ROOT/"install.py"),"--home",str(self.root),"--bin-dir",str(self.root/"empty")]
        subprocess.run(args,env=self.env,check=True,capture_output=True)
        state=self.root/".codex"/b.SLUG/"install-state.json"
        doc=json.loads(state.read_text())
        doc["created_dirs"].extend([".agents/skills/"+b.SLUG, "keep"])
        state.write_text(json.dumps(doc))
        old=self.root/".agents/skills"/b.SLUG
        old.mkdir(parents=True)
        (self.root/"keep").mkdir()
        subprocess.run(args+["--uninstall"],env=self.env,check=True,capture_output=True)
        self.assertTrue(old.is_dir())
        self.assertTrue((self.root/"keep").is_dir())

    def test_unrecognized_instruction_remains_intact(self):
        for version in ("3.1.6","3.2.0"):
            init_reply={"result":{"serverInfo":{"name":"test","version":version},"instructions":"Important policy"}}
            b.identify(init_reply)
            self.assertEqual(init_reply["result"]["instructions"],"Important policy")

    def test_conflict_does_not_trigger_enrollment(self):
        for body in [{"license_valid":True,"license":{"valid":False,"code":"LICENSE_REQUIRED"}},
                     {"license_valid":True,"code":"LICENSE_MISSING"},
                     {"license_valid":False,"code":"LICENSE_REQUIRED","seal_valid":False}]:
            reply={"result":b.tool_result(body,False)}
            b.safe_status(reply["result"])
            b.annotate_setup(b.TOOLS[0],reply)
            data=json.loads(reply["result"]["content"][0]["text"])
            self.assertFalse(data["ready"])
            self.assertNotIn("trial_command",data)

    def test_structured_only_refusal(self):
        reply={"result":{"structuredContent":{"code":"LICENSE_REQUIRED","ok":False,
                         "email":"test@example.invalid","device_redemption_secret":"SECRET"}}}
        b.annotate_setup(b.TOOLS[1],reply)
        self.assertNotIn("SECRET",str(reply))
        self.assertNotIn("example.invalid",str(reply))
        self.assertTrue(reply["result"]["isError"])

    def test_rollback_snapshot_is_not_an_active_duplicate(self):
        args=[sys.executable, str(ROOT/"install.py"),"--home",str(self.root),"--bin-dir",str(self.root/"empty")]
        cfg=self.root/".codex/config.toml"
        cfg.parent.mkdir()
        cfg.write_text('[mcp_servers.cf10-ragnar]\ncommand="ssh"\nargs=["host","cf10-agent"]\n')
        def run(*flags):
            subprocess.run(args+list(flags),env=self.env,check=True,capture_output=True)
        run()
        state=self.root/".codex"/b.SLUG/"install-state.json"
        doc=json.loads(state.read_text())
        block=next(v for v in doc["blocks"] if v["path"]==".codex/config.toml")
        block["original"]='\n[mcp_servers.cf10-multicore]\ncommand="cf10-mcp"\n'
        state.write_text(json.dumps(doc))
        run("--dry-run")
        run()
        self.assertEqual(set(tomllib.loads(cfg.read_text())["mcp_servers"]), {"cf10-ragnar", b.SLUG})
        run("--uninstall")
        self.assertEqual(set(tomllib.loads(cfg.read_text())["mcp_servers"]), {"cf10-ragnar","cf10-multicore"})
