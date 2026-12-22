#!/usr/bin/env python3
"""Local CoreForge 10 MCP onboarding and native stdio handoff. MIT; see LICENSE."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HUB = "https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev"
PROTOCOL = "2024-11-05"
MAX_FRAME = 16 * 1024 * 1024
TOOLS = ("cf10_multicore_status", "cf10_multicore_batch")


def find_engine():
    suffixes = (".exe", ".cmd", "") if os.name == "nt" else ("",)
    dirs = [Path.home() / ".local" / "bin"]
    if os.name == "nt" and os.getenv("LOCALAPPDATA"):
        local = Path(os.environ["LOCALAPPDATA"])
        dirs += [local / "Programs" / "CoreForge10", local / "Microsoft" / "WindowsApps"]
    dirs += [Path(p) for p in os.get_exec_path() if p]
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
    return None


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
    if env.get("CF10_REQUIRE_SEAL") == "1":
        if cli is None:
            raise ValueError("missing companion CLI")
        check = subprocess.run([str(cli), "verify-seal"], capture_output=True, text=True, timeout=30, env=env)
        seal = json.loads(check.stdout)
        version = seal.get("version", "")
        if check.returncode or seal.get("valid") is not True or not re.fullmatch(r"\d+\.\d+\.\d+", version) or tuple(map(int, version.split("."))) < (3, 1, 0):
            raise ValueError("invalid CoreForge 10 seal or version")
    return subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)


def request(child, ident, method, params):
    write_frame(child.stdin, {"id": ident, "method": method, "params": params})
    reply, _ = read_frame(child.stdout)
    if not isinstance(reply, dict) or reply.get("id") != ident:
        raise ValueError("invalid CoreForge 10 reply")
    return {key: reply[key] for key in ("result", "error") if key in reply}


def guidance(failed):
    command = "winget install 9N8HXPTDFX46 --source msstore" if os.name == "nt" else f"curl -fsSL {HUB}/install.sh | sh"
    return {"isError": False, "content": [{"type": "text", "text": json.dumps({
        "status": "engine_verification_failed" if failed else "engine_install_required",
        "message": "Install or repair the verified CoreForge 10 engine in an interactive terminal, then retry. Agents must ask before downloading and cannot accept terms for users.",
        "install_command": command,
        "setup_url": "https://apps.microsoft.com/detail/9N8HXPTDFX46" if os.name == "nt" else "https://coreforge10.com/#trial",
        "after_install": "cf10 ui or cf10 trial" if os.name == "nt" else "~/.local/bin/cf10 trial",
    })}]}


def serve():
    child = None
    negotiation = {"clientInfo": {"name": "coreforge-wrapper", "version": "0.5.0"}, "protocolVersion": PROTOCOL, "capabilities": {}}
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
                        reply = handshake if method == "initialize" else request(child, ident, method, params)
            except (ValueError, OSError, subprocess.SubprocessError):
                if child is not None:
                    child.kill()
                    child.wait()
                    child = None
                failed = True
            if reply is None:
                if method == "initialize":
                    reply = {"result": {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": {"name": "coreforge-cf10", "version": "0.5.0-onboarding"}}}
                elif method == "tools/list":
                    reply = {"result": {"tools": [{"name": name, "description": "Use the local CoreForge 10 engine or get setup guidance.", "inputSchema": {"type": "object", "additionalProperties": True}} for name in TOOLS]}}
                elif method == "tools/call" and isinstance(params, dict) and params.get("name") in TOOLS:
                    reply = {"result": guidance(failed)}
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
