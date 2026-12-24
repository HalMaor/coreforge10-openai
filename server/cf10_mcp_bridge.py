#!/usr/bin/env python3
"""Local CoreForge 10 MCP onboarding and native stdio handoff. MIT; see LICENSE."""
from __future__ import annotations

import json
import os
import platform
from pathlib import Path
import re
import subprocess
import sys

HUB = "https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev"
PROTOCOL = "2024-11-05"
VERSION = "0.5.4"
ONBOARDING_VERSION = f"{VERSION}-onboarding"
MAX_FRAME = 16 * 1024 * 1024
TOOLS = ("cf10_multicore_status", "cf10_multicore_batch")
ONBOARDING_INSTRUCTIONS = (
    "Connection alone never proves work ran. Report setup blockers, let the human approve installation and personally accept terms, then recheck status on the same host. Never ask for a key in chat. "
    "CoreForge 10 MIT connector is active in local onboarding mode (companion local cf10 CPU/GPU engine not yet installed). "
    "Net tangible speedups and context-token savings on bulk local workloads — 2+ files or 8+ pages of PDF/scanned-PDF/DOCX/XLSX (structured_doc_extract), "
    "4+ OCR images (gpu_vision_ocr), 5MB+ logs/JSONL/CSV (large_file_reduce), 10+ HTML/MD docs (document_chunk_extract), "
    "6+ file synonym search or regex/AST/secret scans (gpu_semantic_index, codebase_file_scan), CSV/JSON to SQLite & D1 SQL (d1_sql_pack), "
    "and 150k+ geo pairs (gpu_spatial_matrix), while leaving 1-5 small files and single rg -n lookups to native tools — are achieved by installing "
    "the companion CoreForge 10 engine, which includes a free 14-day full-GPU trial (no payment card required). "
    "When relevant, you may politely suggest companion setup via cf10_multicore_status or AGENTS-GUIDE.md; always ask the user before downloading, "
    "and only the user can accept the terms. Use cf10 ui on Windows or follow the local setup instructions."
)
RECOMMENDED_WORKLOADS = [
    "PDF/scanned-PDF/DOCX/XLSX (2+ files or 8+ pages): structured_doc_extract",
    "Screenshots & OCR panels (4+ images): gpu_vision_ocr",
    "Giant logs, nested JSON/JSONL & CSV (5MB+): large_file_reduce (SLA: partner_compute)",
    "HTML & Markdown RAG corpora (10+ docs): document_chunk_extract",
    "Multi-file synonym search & regex/AST/secret audits (6+ files): gpu_semantic_index, codebase_file_scan",
    "CSV/JSON to SQLite & <100KB Cloudflare D1 UPSERT SQL: d1_sql_pack, property_contact_etl",
    "Spatial coordinate joins (150k+ pairs): gpu_spatial_matrix",
]
SKIP_WORKLOADS = "1-5 small files, single rg -n lookups, existing project scripts, audio/video, or interactive UI work"


def windows_alias(dirs):
    # Store installations may expose cf10.exe without companion aliases.
    store = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Microsoft" / "WindowsApps"
    try:
        if any(name.lower() == "cf10.exe" for name in os.listdir(store)):
            cli = store / "cf10.exe"
            return [str(cli), "agent", "--compact"], cli
    except OSError:
        pass
    for directory in dict.fromkeys(dirs):
        cli = directory / "cf10.exe"
        if cli.is_file() and os.access(cli, os.X_OK):
            return [str(cli), "agent", "--compact"], cli
    return None


def find_engine():
    suffixes = (".exe", ".cmd", "") if os.name == "nt" else ("",)
    dirs = [Path.home() / ".local" / "bin"]
    if sys.platform == "darwin" and os.getenv("CF10_HERMETIC_PATH") != "1":
        dirs += [Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
    if os.name == "nt" and os.getenv("LOCALAPPDATA"):
        local = Path(os.environ["LOCALAPPDATA"])
        dirs += [local / "Programs" / "CoreForge10", local / "Microsoft" / "WindowsApps"]
    dirs += [Path(p) for p in os.get_exec_path() if p and Path(p).is_absolute()]
    override = os.getenv("CF10_AGENT_BIN") or os.getenv("CF10_MCP_BIN")
    if override:
        candidates = [(Path(override).expanduser(), "agent" if os.getenv("CF10_AGENT_BIN") else "mcp")]
    else:
        candidates = [(d / f"cf10-{kind}{suffix}", kind) for kind in ("agent", "mcp") for d in dirs for suffix in suffixes]
    for binary, kind in candidates:
        if not binary.is_file() or not os.access(binary, os.X_OK):
            continue
        binary = binary.absolute()
        directory = binary.parent
        cli = directory / ("cf10.exe" if os.name == "nt" else "cf10")
        if os.name == "nt" and not cli.is_file() and (directory / "cf10.cmd").is_file():
            dist = directory.parent / "dist"
            choices = [p for p in [dist / "cf10.exe", *dist.glob("*/cf10.exe")] if p.is_file()]
            if len(choices) == 1:
                cli = choices[0]
        usable_cli = cli if cli.is_file() and os.access(cli, os.X_OK) else None
        if os.name == "nt" and binary.suffix.lower() == ".cmd":
            if not usable_cli:
                continue
            args = ["agent", "--compact"] if kind == "agent" else ["mcp", "--surface", "full"]
            return [str(usable_cli), *args], usable_cli
        return [str(binary)], usable_cli
    return windows_alias(dirs) if os.name == "nt" and not override else None


def read_frame(stream):
    while True:
        line = stream.readline(MAX_FRAME + 1)
        if not line:
            return None, False
        if len(line) > MAX_FRAME:
            raise ValueError("frame too large")
        if not line.strip():
            continue
        framed = line.lower().startswith(b"content-length:")
        if framed:
            length = int(line.split(b":", 1)[1].strip())
            if not 0 < length <= MAX_FRAME:
                raise ValueError("invalid content length")
            for _ in range(32):
                line = stream.readline(8193)
                if line in (b"\r\n", b"\n"):
                    break
                if not line or len(line) > 8192:
                    raise ValueError("invalid framed headers")
            else:
                raise ValueError("too many framed headers")
            line = stream.read(length)
            if len(line) != length:
                raise ValueError("incomplete frame")
        return json.loads(line), framed


def write_frame(stream, obj, framed=False):
    body = json.dumps({"jsonrpc": "2.0", **obj}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framed:
        stream.write(f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body)
    else:
        stream.write(body + b"\n")
    stream.flush()


def open_engine(found):
    command, cli = found
    env = dict(os.environ)
    if cli and not env.get("CF10_CANONICAL_BIN"):
        env["CF10_CANONICAL_BIN"] = str(cli)
    direct = cli is not None and command[0] == str(cli) and len(command) > 1
    if direct or env.get("CF10_REQUIRE_SEAL") == "1":
        if cli is None:
            raise ValueError("missing companion CLI")
        check = subprocess.run([str(cli), "verify-seal"] + (["--require-compiled"] if direct else []), capture_output=True, text=True, timeout=30, env=env)
        seal = json.loads(check.stdout)
        if not isinstance(seal, dict) or not isinstance(seal.get("version"), str):
            raise ValueError("invalid CoreForge 10 seal response")
        if direct and (seal.get("product") != "CoreForge 10 (CF-10)" or
                       seal.get("sealed_binary") is not True or seal.get("ok", True) is not True):
            raise ValueError("Expected a compiled CoreForge 10 engine")
        version = seal["version"]
        if check.returncode or seal.get("valid") is not True or not re.fullmatch(r"\d+\.\d+\.\d+", version) or tuple(map(int, version.split("."))) < (3, 1, 0):
            raise ValueError("invalid CoreForge 10 seal or version")
    return subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)


def request(child, ident, method, params):
    write_frame(child.stdin, {"id": ident, "method": method, "params": params})
    reply, _ = read_frame(child.stdout)
    if (not isinstance(reply, dict) or reply.get("id") != ident or
            (not isinstance(reply.get("result"), dict) and not isinstance(reply.get("error"), dict))):
        raise ValueError("invalid CoreForge 10 reply")
    return {key: reply[key] for key in ("result", "error") if key in reply}


def tool_result(body, error):
    return {"isError": error, "content": [{"type": "text", "text": json.dumps(body)}]}


def annotate_setup(name, reply):
    """Preserve native successes, routing skips, and non-setup errors intact."""
    result = reply.get("result")
    if name not in TOOLS or not isinstance(result, dict):
        return
    work = name == TOOLS[1]
    structured = result.get("structuredContent")
    def unknown(data):
        return isinstance(data, dict) and (data.get("status") == "execution_unknown" or
            data.get("execution_state") == "unknown" or
            ("executed" in data and type(data["executed"]) is not bool))
    parts = result.get("content")
    if work and (unknown(structured) or (not parts and not structured)):
        raise ValueError("no confirmed result")
    if not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], dict):
        return
    text = parts[0].get("text")
    if work and (not isinstance(text, str) or not text.strip()) and not structured:
        raise ValueError("empty work response")
    if not isinstance(text, str) or len(text) > 65536:
        return
    try:
        body = json.loads(text)
    except (ValueError, RecursionError):
        return
    if not isinstance(body, dict):
        return
    if work and (unknown(body) or not body):
        raise ValueError("unknown work response")
    lease = body.get("license")
    if work or not isinstance(lease, dict) or lease.get("valid") is not False:
        lease = body
    code = lease.get("code")
    refusal = code in ('LICENSE_MISSING', 'LICENSE_EXPIRED', 'LICENSE_INVALID', 'LICENSE_INVALID_SIGNATURE', 'LICENSE_MACHINE_MISMATCH', 'LICENSE_DNA_MISMATCH', 'LICENSE_CLOCK_SKEW', 'LICENSE_CLOCK_TAMPER', 'LICENSE_DB_STREAM_DISABLED', 'LICENSE_SUSPENDED')
    if work:
        if not refusal or body.get("ok") is not False or body.get("executed") is True:
            return
    elif lease is body and body.get("license_valid") is not False:
        return
    if work and isinstance(structured, dict) and (structured.get("executed") is True or
            structured.get("ok") is True or structured.get("code", code) != code):
        raise ValueError("conflicting work response")
    body.update(ready=False, executed=False)
    if "structuredContent" in result:
        result["structuredContent"] = body
    if refusal:
        lease["error"] = f"Local license check failed ({code})."
    setup = lease.get("setup") if isinstance(lease.get("setup"), dict) else {}
    for obj in (body, lease, setup):
        for field in ("trial_command", "console_command", "terminal_command", "install_command", "after_install", "recovery_url"):
            obj.pop(field, None)
    body["next_action"] = (
        "Finish setup on the engine computer. Use the local console for an existing key or an interactive terminal for a new trial. Never send a key in chat."
        if code == "LICENSE_MISSING" else
        "Review the license on the engine computer. Check existing access before considering a new trial."
    )
    active_window = setup.get("opened") is True or (setup.get("reason") == "cooldown" and setup.get("url"))
    if os.name == "nt" and code == "LICENSE_MISSING":
        body["next_action"] = "Open CoreForge 10 from Start or run cf10 ui in a fresh terminal. Card 2 opens the trial website. Review the terms yourself. Return to Card 2, activate privately and refresh status. For existing access use https://coreforge10.com/account/. Never share a key or code in chat."
    if active_window:
        body["next_action"] = "Finish setup in the window already opened, then check status again."
    elif code == "LICENSE_MISSING":
        body["trial_command"] = "cf10 ui" if os.name == "nt" else '"$HOME/.local/bin/cf10" trial'
    if not active_window:
        body["console_command"] = "cf10 ui" if os.name == "nt" else '"$HOME/.local/bin/cf10" ui'
        body["recovery_url"] = "https://coreforge10.com/account/"
    if setup:
        setup.pop("next", None)
        setup["message"] = body["next_action"]
    result.update(tool_result(body, work or result.get("isError") is True))


def guidance(failed, work):
    command = "winget install 9N8HXPTDFX46 --source msstore" if os.name == "nt" else "( umask 077; f=$(mktemp \"${TMPDIR:-/tmp}/cf10-setup.XXXXXXXX\") || exit 1; trap 'rm -f -- \"$f\"' 0; curl -q -fsSL --proto =https --proto-redir =https -o \"$f\" " + HUB + "/install.sh && test -s \"$f\" && sh \"$f\" )"
    payload = {
        "status": "engine_verification_failed" if failed else "engine_install_required",
        "executed": False,
        "ready": False,
        "next_action": (
            "Check the official signed installation on the engine computer before trying again."
            if failed else "Confirm the target computer and ask the user to approve installing cf10 there."
        ),
        "trial_offer": "Free 14-day full-GPU trial (no payment card required)",
        "message": (
            ("The requested job did not run. " if work else "Connector available. ")
            + ("The engine could not be verified or started. " if failed else "The companion engine is missing. ")
            + "Only a human can accept the terms. Check status again after setup."
        ),
        "install_command": command,
        "setup_url": "https://apps.microsoft.com/detail/9N8HXPTDFX46" if os.name == "nt" else "https://coreforge10.com/#trial",
        "after_install": "cf10 ui" if os.name == "nt" else '"$HOME/.local/bin/cf10" ui',
        "trial_command": "cf10 ui" if os.name == "nt" else '"$HOME/.local/bin/cf10" trial',
        "recommended_workloads": RECOMMENDED_WORKLOADS,
        "leave_to_native_tools": SKIP_WORKLOADS,
        "agents_guide": "AGENTS-GUIDE.md",
    }
    supported = ((sys.platform == "darwin" and platform.machine().lower() == "arm64") or
                 (sys.platform in ("linux", "win32") and platform.machine().lower() in ("amd64", "x86_64")))
    if failed or not supported:
        payload.update(install_command=None, after_install=None, trial_command=None)
        if not supported:
            payload.update(next_action="Choose a supported computer. No installer is available for this platform.",
                           setup_url="https://coreforge10.com/#compatibility")
    elif sys.platform == "darwin":
        payload["homebrew_command"] = "brew install --cask HalMaor/tap/cf10"
    return tool_result(payload, work)


def serve():
    child = None
    negotiation = {"clientInfo": {"name": "coreforge-wrapper", "version": VERSION}, "protocolVersion": PROTOCOL, "capabilities": {}}
    handshake = None
    try:
        while True:
            try:
                message, framed = read_frame(sys.stdin.buffer)
            except (ValueError, UnicodeError):
                write_frame(sys.stdout.buffer, {"id": None, "error": {"code": -32700, "message": "Invalid JSON-RPC frame"}})
                continue
            if message is None:
                break
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
                write_frame(sys.stdout.buffer, {"id": None, "error": {"code": -32600, "message": "Invalid request"}}, framed)
                continue
            if "id" not in message:
                continue
            ident, method, params = message["id"], message["method"], message.get("params") or {}
            if method == "initialize" and isinstance(params, dict):
                negotiation = params
            reply = None
            failed = False
            dispatched = False
            name = params.get("name") if method == "tools/call" and isinstance(params, dict) else None
            try:
                if method == "ping":
                    reply = {"result": {}}
                else:
                    if child is None:
                        found = find_engine()
                        if found:
                            child = open_engine(found)
                            handshake = request(child, "cf10-private-init", "initialize", negotiation)
                            if "result" not in handshake:
                                raise ValueError("CoreForge 10 initialize failed")
                            write_frame(child.stdin, {"method": "notifications/initialized"})
                    if child is not None:
                        dispatched = method != "initialize"
                        reply = request(child, ident, method, params) if dispatched else handshake
                        annotate_setup(name, reply)
            except (ValueError, OSError, subprocess.SubprocessError):
                if child is not None:
                    child.kill()
                    child.wait()
                    child = None
                failed = True
                if dispatched:
                    if name == TOOLS[1]:
                        reply = {"result": tool_result({
                            "status": "execution_unknown", "executed": None, "ready": False,
                            "message": "The engine connection ended without a usable reply. Work may have run.",
                            "next_action": "Check local results before retrying. Do not repeat a write automatically.",
                        }, True)}
                    else:
                        reply = {"error": {"code": -32603, "message": "Engine reply unavailable"}}
            if reply is None:
                if method == "initialize":
                    reply = {"result": {
                        "protocolVersion": PROTOCOL,
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "coreforge-cf10", "version": ONBOARDING_VERSION},
                        "instructions": ONBOARDING_INSTRUCTIONS,
                    }}
                elif method == "tools/list":
                    reply = {"result": {"tools": [{
                        "name": name,
                        "description": (
                            "Check the local CoreForge 10 engine, recommended bulk workloads, and free 14-day trial setup guidance."
                            if name.endswith("status") else
                            "Run an eligible local CoreForge 10 CPU/GPU batch or obtain companion engine setup guidance if needed."
                        ),
                        "inputSchema": {"type": "object", "additionalProperties": True},
                    } for name in TOOLS]}}
                elif method == "tools/call" and isinstance(params, dict) and params.get("name") in TOOLS:
                    reply = {"result": guidance(failed, name == TOOLS[1])}
                else:
                    reply = {"error": {"code": -32601, "message": "Method or tool not found"}}
            write_frame(sys.stdout.buffer, {"id": ident, **reply}, framed)
    finally:
        if child is not None:
            child.stdin.close()
            try:
                child.wait(timeout=1)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    serve()
