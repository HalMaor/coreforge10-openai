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

    def test_ask_copy_stays_off_legacy_activation_path(self):
        raw = (ROOT/"skills"/b.SLUG/"references/trial.md").read_text()
        copy = raw[raw.index("CoreForge 10 is installed"):raw.index("\n\nPath A")]+ "\n"
        self.assertEqual(hashlib.sha256(copy.encode()).hexdigest(),
                         "86632321d5c15fc31e8be2d0ac22a82ec99280976cfc5b8ab13708bb617c256e")
        self.assertNotIn("authorize me",str(self.exchange([init(),call()])))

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
