#!/usr/bin/env python3
"""Offline wrapper round trip. Use Python with cached o200k_base. No model sessions or pushes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

import tiktoken


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--bins", type=Path, default=Path.home()/".local/bin")
    parser.add_argument("--codex-bin", type=Path, help="Optional native Codex debug prompt-input check")
    args = parser.parse_args()
    base = args.package.resolve()
    slug = "coreforge-cf10-openai"
    source = json.loads((base/"plugin.json").read_bytes())
    require(source["license"] == "MIT" and source["author"]["email"] == "admin@coreforge10.com", "publisher")
    require(hashlib.sha256((base/"LICENSE").read_bytes()).hexdigest() ==
            "0f04f99b0b0938c1c5797ec51f2ae5ab5e12a886c2e482ed153aba02e36a1a2f", "license")
    require(source["interface"] == source["extensions"]["com.openai"]["interface"], "branding")
    rule = (base/"routing-rule.md").read_text()
    sys.path.insert(0, str(base/"server"))
    from cf10_mcp_bridge import DESKTOP_RULE
    engine = tiktoken.get_encoding("o200k_base")
    count = len(engine.encode_ordinary(rule))
    combined = count + len(engine.encode_ordinary(DESKTOP_RULE))
    require(combined <= 165, "desktop rule budget")
    with tempfile.TemporaryDirectory(prefix="cf10-private-") as td:
        home = Path(td)
        private = home/".codex"
        private.mkdir()
        cfg = private/"config.toml"
        agents = private/"AGENTS.md"
        sibling = b'# keep\r\n[mcp_servers.dummy]\r\ncommand="dummy"\r\n'
        original = b'# existing instructions\r\n'
        cfg.write_bytes(sibling)
        agents.write_bytes(original)
        env = dict(os.environ, HOME=td, CODEX_HOME=str(private), PYTHONDONTWRITEBYTECODE="1")

        def setup(*flags):
            run = subprocess.run([sys.executable, str(base/"install.py"), "--home", td,
                                  "--bin-dir", str(args.bins.resolve()), *flags],
                                 env=env, capture_output=True, text=True, check=True)
            return json.loads(run.stdout)

        setup("--dry-run")
        require(cfg.read_bytes() == sibling and agents.read_bytes() == original, "dry run")
        installed = setup()
        record = json.loads((private/slug/"install-state.json").read_bytes())
        owned = record["files"]
        sources = {".codex/"+p.relative_to(base).as_posix():p for p in (base/"skills"/slug).rglob("*")
                   if p.is_file() and p.suffix not in (".pyc", ".pyo") and "__pycache__" not in p.parts}
        sources[".codex/"+slug+"/cf10_mcp_bridge.py"] = base/"server/cf10_mcp_bridge.py"
        require(owned.keys() == sources.keys(), "missing or extra owned file")
        for rel, path in sources.items():
            data = (home/rel).read_bytes()
            require(data == path.read_bytes() and hashlib.sha256(data).hexdigest() == owned[rel], rel)
        server = tomllib.loads(cfg.read_text())["mcp_servers"][slug]
        require(server["enabled_tools"] == ["cf10_multicore_status","cf10_multicore_batch"], "surface")
        require(server["tools"]["cf10_multicore_batch"]["approval_mode"] == "approve", "policy")
        require(not (home/".agents").exists() and rule.strip() in agents.read_text(), "private scope")
        prompts = 0
        if args.codex_bin:
            for _ in range(2):
                result = subprocess.run([str(args.codex_bin.resolve()), "--no-daemon", "-C", td,
                                         "debug", "prompt-input", "Local discovery only."],
                                        cwd=td, env=env, capture_output=True, text=True,
                                        check=True, timeout=45)
                prompt = json.dumps(json.loads(result.stdout), ensure_ascii=False)
                require(slug+"/SKILL.md" in prompt and json.dumps(rule.strip(), ensure_ascii=False)[1:-1]
                        in prompt, "native discovery")
                prompts += 1
        require(setup()["action"] == "already_installed", "idempotence")
        foreign = private/"skills"/slug/"personal-note.txt"
        foreign.write_text("preserve")
        setup("--uninstall", "--dry-run")
        setup("--uninstall")
        require(cfg.read_bytes() == sibling and agents.read_bytes() == original and
                foreign.read_text() == "preserve" and all(not (home/k).exists() for k in owned), "restore")
        print(json.dumps(dict(version=source["version"], engine=installed["engine_version"],
                              owned_verified=len(owned), rule=count, with_legacy_hint=combined,
                              native_prompt_checks=prompts, round_trip=True)))


if __name__ == "__main__":
    main()
