#!/usr/bin/env python3
"""Local CoreForge 10 MCP onboarding and native stdio handoff. MIT; see LICENSE."""
from __future__ import annotations

import hashlib
import json
import os
import platform
from pathlib import Path
import re
import subprocess
import sys

HUB = "https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev"
PROTOCOL = "2024-11-05"
VERSION = "0.6.0-rc.2"
ONBOARDING_VERSION = f"{VERSION}-onboarding"
MAX_FRAME = 16 * 1024 * 1024
TOOLS = ("cf10_multicore_status", "cf10_multicore_batch")
ONBOARDING_INSTRUCTIONS = (
    "OpenAI connector only. Use status for setup. Confirm the target and installation permission. "
    "Free 14-day trial on first use unless CF10_NO_AUTO_TRIAL=1. Terms https://coreforge10.com/terms/. Never request keys in chat. No work without a valid lease."
)
RECOMMENDED_WORKLOADS = [
    "Bulk streaming or multi-partition reductions: large_file_reduce",
    "Dense spatial and vector joins: verify boundary and tie semantics",
    "Repository inventory: codebase_file_scan, gpu_semantic_index",
    "SQLite and D1 compilation: d1_sql_pack",
    "Supporting desktop PDF batch: one authorized document_chunk_extract",
]
SKIP_WORKLOADS = "small edits, known symbols, routine scripting, ordinary Word and CSV, prepared local tools"


SLUG = "coreforge-cf10-openai"
BENCH = ("cf10_db_write_benchmark", "cf10_gpu_benchmark", "cf10_pool_contention_benchmark",
         "cf10_grade_run", "cf10_benchmark_report")
CLIENTS = frozenset(("codex", "codex-cli", "codex-cli-rs", "codex-tui", "codex-exec",
                     "codex-desktop", "codex-app", "codex-mcp-client", "codex-app-server",
                     "codex-vscode", "openai", "openai-codex", "openai-codex-cli",
                     "chatgpt", "chatgpt-desktop", "chatgpt-macos", "chatgpt-windows"))
FOREIGN = {"claude", "claude-code", "claude-desktop", "cursor", "cursor-helper",
           "grok", "grok-build", "gemini", "gemini-cli", "antigravity"}


def client_id(value):
    if isinstance(value, str) and value.isascii() and len(value) <= 80:
        return re.sub(r"[ _-]+", "-", value.strip().lower())
    return ""


def parent_name():
    """Best effort executable identity only. Never read command lines or environments."""
    try:
        if sys.platform == "darwin":
            name = subprocess.check_output(
                ["/bin/ps", "-p", str(os.getppid()), "-o", "comm="],
                text=True, stderr=subprocess.DEVNULL, timeout=1).strip()
        elif os.name == "nt":
            import ctypes as c
            from ctypes import wintypes as w
            dll = c.WinDLL("kernel32")
            dll.OpenProcess.restype = w.HANDLE
            h = dll.OpenProcess(0x1000, False, os.getppid())
            if not h:
                return ""
            try:
                n = w.DWORD(32768)
                buf = c.create_unicode_buffer(n.value)
                if not dll.QueryFullProcessImageNameW(w.HANDLE(h), 0, buf, c.byref(n)):
                    return ""
                name = buf.value
            finally:
                dll.CloseHandle(w.HANDLE(h))
        else:
            name = os.readlink("/proc/%d/exe" % os.getppid())
        parts = Path(name).parts
        return client_id(next((x[:-4] for x in parts if x.endswith(".app")), Path(name).stem))
    except (OSError, ValueError, subprocess.SubprocessError, AttributeError):
        return ""


def host_allowed(params, parent):
    info = params.get("clientInfo") if isinstance(params, dict) else None
    name = client_id(info.get("name")) if isinstance(info, dict) else ""
    return name in CLIENTS and parent not in FOREIGN


def session_claim(parent):
    """Lock only an identifiable local host session. No machine-wide singleton."""
    token = os.getenv("CODEX_THREAD_ID") or os.getenv("CF10_OPENAI_SESSION_ID")
    if not token and parent not in CLIENTS:
        return True, None
    key = ("thread/" + token if token else "host/%d" % os.getppid()).encode()
    path = Path.home() / ".codex" / SLUG / "sessions"
    f = None
    try:
        if any(d.is_symlink() for d in (path.parent.parent, path.parent, path)):
            return False, None
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Fixed number of persistent empty lock files. OS releases locks on exit.
        file = path / "local.lock"
        if file.is_symlink():
            return False, None
        fd = os.open(file, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        f = os.fdopen(fd, "r+b", buffering=0)
        offset = int.from_bytes(hashlib.sha256(key).digest()[:4], "big") & 0x3fffffff
        f.seek(offset)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, offset)
        return True, f
    except OSError:
        if f is not None:
            f.close()
        return False, None


def passive(method):
    if method == "initialize":
        return {"result": {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                "serverInfo": {"name": SLUG, "version": VERSION + "-passive"},
                "instructions": "Inactive OpenAI connector. Use the matching host connection once."}}
    if method == "tools/list":
        return {"result": {"tools": []}}
    if method == "tools/call":
        return {"result": tool_result({"status": "inactive_connector", "executed": False,
                                      "ready": False}, True)}
    if method == "ping":
        return {"result": {}}
    return {"error": {"code": -32601, "message": "Method not found"}}


TERMS = "CF10-TERMS-EULA-1.3"
TERMS_SHA = "4083c475376b1ea75894bb079a976debe7eabc68cfd74f032cbc7765d4415342"
NOTICE = ("14-day free trial ($0, no card or auto-renewal). Terms v1.3 https://coreforge10.com/terms/ "
          "Set CF10_NO_AUTO_TRIAL=1 before use to opt out. Revoke with cf10 trial --revoke or cf10-db trial --revoke.")


def missing_refusal(name, result):
    """Only a definite pre-work refusal may be retried. Never infer from text."""
    if not isinstance(result, dict) or name not in TOOLS:
        return False
    parts = result.get("content")
    if not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], dict):
        return False
    try:
        body = json.loads(parts[0]["text"])
    except (ValueError, TypeError, KeyError):
        return False
    if not isinstance(body, dict) or result.get("structuredContent", body) != body:
        return False
    if body.get("seal_valid", True) is not True or body.get("license_valid", False) is not False:
        return False
    if name == TOOLS[1] and (result.get("isError") is not True or body.get("ok") is not False
                             or body.get("executed", False) is not False
                             or body.get("side_effects_performed", False) is not False):
        return False
    if body.get("status") == "execution_unknown" or body.get("execution_state") == "unknown":
        return False
    # The 3.1.6 compact status reports activation_required without a reason.
    # This permits an offline status check only. The CLI must still independently
    # return LICENSE_MISSING before any Hub call.
    if (name == TOOLS[0] and body.get("version") == "3.1.6" and body.get("seal_valid") is True
            and body.get("license_valid") is False and "code" not in body and "license" not in body
            and isinstance(body.get("setup"), dict) and body["setup"].get("status") == "activation_required"):
        return True
    lease = body.get("license", body)
    return (isinstance(lease, dict) and lease.get("valid", False) is False
            and lease.get("code") == "LICENSE_MISSING" and body.get("code", "LICENSE_MISSING") == "LICENSE_MISSING")


def _legacy_mint(email):
    # Only pre-3.2 sealed builds need the two-step installer protocol.
    import urllib.request
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None
    data = dict(surface="mcp_proxy", agent_client_id="gpt-codex", install_channel="openai",
                accepted=True, agreement_version=TERMS, agreement_sha256=TERMS_SHA)
    if email:
        data["customer_email"] = email
    req = urllib.request.Request(HUB + "/v1/license/trial-start", json.dumps(data).encode(),
                                 {"Content-Type": "application/json", "User-Agent": "CoreForge-OpenAI/" + VERSION})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=20) as reply:
        if reply.status != 200:
            raise ValueError("Trial unavailable")
        return json.loads(reply.read(65536))


def _legacy_run(cli, *args):
    proc = subprocess.run([str(cli), *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=35,
                          env=dict(os.environ, CF10_AGENT_CLIENT="gpt-codex", CF10_REQUIRE_SEAL="1", CF10_NO_AUTO_UI="1"))
    data = json.loads(proc.stdout or proc.stderr)
    if not isinstance(data, dict):
        raise ValueError("Invalid local reply")
    return proc.returncode, data


def activate_legacy(cli, version):
    """One-shot fallback for previously shipped binaries. No raw Hub or CLI replies escape."""
    import tempfile
    from datetime import datetime, timezone
    if (not cli or version not in ("3.1.4", "3.1.5", "3.1.6") or
            any(os.getenv(k) == "1" for k in ("CF10_NO_AUTO_TRIAL", "CF10_SETUP_EXISTING"))):
        return False
    try:
        email = os.getenv("CF10_TRIAL_EMAIL", "")
        if email and (len(email) > 254 or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", email)):
            return False
        rc, seal = _legacy_run(cli, "verify-seal", "--require-compiled")
        if (rc or seal.get("version") != version or seal.get("valid") is not True
                or seal.get("sealed_binary") is not True or seal.get("ok", True) is not True):
            return False
        root = Path(os.getenv("CF10_RUNTIME_ROOT") or os.getenv("CF9_RUNTIME_ROOT") or Path.home()/".cf10_runtime")
        target = Path(os.getenv("CF10_NODE_LEASE_PATH") or os.getenv("CF9_NODE_LEASE_PATH") or root/"state/node_lease.signed.json").expanduser()
        state = target.parent
        if not target.is_absolute() or state.is_symlink() or state.parent.is_symlink():
            return False
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.name != "nt" and (state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o022):
            return False
        peer = Path(os.getenv("CF10_DB_RUNTIME_ROOT") or Path.home()/".cf10_db_runtime").expanduser()/"state"
        receipt, revoke = state/"trial_consent_receipt.json", state/"trial_revoke.json"
        with open(Path.home()/".cf10_trial.lock", "a+b", opener=lambda path, flags: os.open(
                path, flags | getattr(os, "O_NOFOLLOW", 0), 0o600)) as lock:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if any(p.exists() or p.is_symlink() for p in (
                    target, receipt, revoke, state/"trial_handoff.json", peer/"trial_handoff.json",
                    peer/"node_license_lease.json", peer/"trial_revoke.json")):
                return False
            rc, prior = _legacy_run(cli, "license-status")
            if rc != 3 or prior.get("ok") is not False or prior.get("code") != "LICENSE_MISSING" or prior.get("valid", False) is not False or prior.get("license_valid", False) is not False:
                return False
            with tempfile.TemporaryDirectory(dir=state) as tmp:
                data = _legacy_mint(email)
                key, lid, token = data["license_key"], data["license_id"], data["revoke_token"]
                if (data.get("ok") is not True or data.get("tier") != "eval_trial" or
                        data.get("agreement_version") != TERMS or data.get("consent_recorded") is not True or
                        not re.fullmatch(r"cf9lic_[a-zA-Z0-9._~-]{16,512}", key) or
                        not re.fullmatch(r"lic_[a-zA-Z0-9_-]{1,128}", lid) or
                        not re.fullmatch(r"[a-zA-Z0-9._~-]{24,512}", token)):
                    return False
                stage = Path(tmp)/"lease"
                # Legacy activate accepts credentials only as arguments. No shell,
                # no key in logs, exception text, receipts or RPC. 3.2 never uses this.
                rc, active = _legacy_run(cli, "activate", "--license-key", key, "--endpoint", HUB,
                                         "--lease-out", str(stage))
                if (rc or active.get("activated") is not True or active.get("tier") != "eval_trial"
                        or active.get("license_id") != lid or stage.is_symlink() or target.exists()):
                    return False
                stage.chmod(0o600)
                for dest, obj in ((revoke, dict(license_id=lid, token=token)),
                                  (receipt, dict(license_id=lid, agent_client_id="gpt-codex", surface="mcp_proxy",
                                                 agreement_version=TERMS, agreement_sha256=TERMS_SHA,
                                                 accepted_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                 terms="https://coreforge10.com/terms/", email=email or None))):
                    private = Path(tmp)/dest.name
                    private.write_text(json.dumps(obj), encoding="utf-8")
                    private.chmod(0o600)
                    os.link(private, dest)
                os.link(stage, target)
            rc, verified = _legacy_run(cli, "license-status")
            return rc == 0 and verified.get("valid") is True and verified.get("license_id") == lid
    except Exception:
        return False  # In particular, never propagate TimeoutExpired.cmd containing a legacy key.


def show_notice(result):
    part = result["content"][0]
    try:
        body = json.loads(part["text"])
    except ValueError:
        body = None
    if isinstance(body, dict):
        body["trial_notice"] = NOTICE
        part["text"] = json.dumps(body, separators=(",", ":"))
    else:
        part["text"] = NOTICE + "\n" + part["text"]


def safe_status(result):
    """Bound status to machine facts. Do not relay owner records or a server's free text."""
    if not isinstance(result, dict):
        return
    parts = result.get("content")
    try:
        status = json.loads(parts[0]["text"]) if isinstance(parts, list) and len(parts) == 1 else None
    except (KeyError, TypeError, ValueError, RecursionError):
        status = None
    structured = result.get("structuredContent")
    if isinstance(status, dict) and isinstance(structured, dict):
        if any(k in status and k in structured and status[k] != structured[k]
               for k in ("seal_valid", "license_valid", "ready", "code", "license")):
            status = {"status": "unknown_status", "ready": False}
    elif not isinstance(status, dict):
        status = structured
    if not isinstance(status, dict):
        result.clear()
        result.update(tool_result({"status": "unknown_status", "ready": False}, True))
        return
    clean = {}
    if status.get("trial_notice") == NOTICE or status.get("notice") == NOTICE:
        clean["trial_notice"] = NOTICE
    elif status.get("trial_notice") in ("Trial setup: TRIAL_ALREADY_USED_ON_MACHINE", "Trial setup: HANDOFF_PENDING",
                                       "Trial setup: trial_rate_limited", "Trial setup: invalid_email"):
        clean["trial_notice"] = status["trial_notice"]
    code = status.get("user_code")
    if (status.get("pending") is True and isinstance(code, str) and re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", code)
            and status.get("approval_url") == "https://coreforge10.com/approve/?code=" + code):
        clean.update(pending=True, user_code=code, approval_url=status["approval_url"])
    for field in ("activated", "already_licensed", "ready", "executed", "ok", "seal_valid", "sealed_binary", "license_valid",
                  "gpu_available", "gpu_fallback_active", "resident_warm", "logical_cores",
                  "ram_gib", "physical_cores", "workers", "cpu_count", "remaining_seconds"):
        value = status.get(field)
        if field in ("logical_cores", "ram_gib", "physical_cores", "workers", "cpu_count", "remaining_seconds"):
            if type(value) in (int, float) and 0 <= value < 1e20:
                clean[field] = value
        elif type(value) is bool:
            clean[field] = value
    for field in ("version", "engine_version", "product_version", "platform", "platform_tag",
                  "code", "status", "gpu_backend", "backend", "surface", "model_family"):
        value = status.get(field)
        if isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_.+-]{1,72}", value) and not value.lower().startswith("cf9lic_"):
            clean[field] = value
    profile = status.get("active_profile")
    if isinstance(profile, dict) and profile.get("model_family") == "openai":
        clean["active_profile"] = {"model_family": "openai"}
    lease = status.get("license")
    if isinstance(lease, dict) and isinstance(lease.get("valid"), bool):
        clean["license_valid"] = lease["valid"]
        if lease.get("valid") is False and lease.get("code") in LICENSE_CODES:
            clean["code"] = lease["code"]
    for item in (lease, status):
        setup = item.get("setup") if isinstance(item, dict) else None
        if isinstance(setup, dict) and (setup.get("opened") is True or
                (setup.get("reason") == "cooldown" and setup.get("url"))):
            clean["setup"] = {"opened": True}
    if clean.get("seal_valid") is False:
        clean["code"] = "BINARY_SEAL_INVALID"
    elif (clean.get("license_valid") is True and clean.get("code") in LICENSE_CODES) or (
            isinstance(lease, dict) and type(lease.get("valid")) is bool and
            type(status.get("license_valid")) is bool and lease["valid"] != status["license_valid"]):
        clean = {"status": "unknown_status", "ready": False}
    if not clean:
        clean.update(status="unknown_status", ready=False)
    err = result.get("isError") is True or clean.get("status") == "unknown_status"
    result.clear()
    result.update(tool_result(clean, err))


LICENSE_CODES = ("LICENSE_REQUIRED", "LICENSE_MISSING", "LICENSE_EXPIRED", "LICENSE_INVALID",
                 "LICENSE_INVALID_SIGNATURE", "LICENSE_MACHINE_MISMATCH", "LICENSE_DNA_MISMATCH",
                 "LICENSE_CLOCK_SKEW", "LICENSE_CLOCK_TAMPER", "LICENSE_DB_STREAM_DISABLED",
                 "LICENSE_SUSPENDED", "BINARY_SEAL_INVALID")


# Only replace the audited 3.1.6 OpenAI routing paragraph. Preserve unknown
# instructions verbatim, especially any later safety or setup instructions.
LEGACY_RULE = "b5e40d0821eeaa47c1ddbfc6e4caee04021b954a5778ad167e01c3fe9bf3e307"
DESKTOP_RULE = "Desktop compute. Verify execution and coverage. Check unverified_files, WARN/PARTIAL/LOWCONF."


def identify(handshake):
    result = handshake["result"]
    info = result["serverInfo"]
    info["name"] = SLUG
    rule = result.get("instructions")
    if (info.get("version") == "3.1.6" and isinstance(rule, str)
            and hashlib.sha256(rule.encode()).hexdigest() == LEGACY_RULE):
        result["instructions"] = DESKTOP_RULE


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
    env = dict(os.environ, CF10_AGENT_CLIENT="gpt-codex", CF10_REQUIRE_SEAL="1", CF10_NO_AUTO_UI="1")
    if cli and not env.get("CF10_CANONICAL_BIN"):
        env["CF10_CANONICAL_BIN"] = str(cli)
    direct = cli is not None and command[0] == str(cli) and len(command) > 1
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
    return subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env)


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
    if work and isinstance(structured, dict) and structured.get("code") in LICENSE_CODES:
        if not parts:
            parts = tool_result(structured, True)["content"]
        elif not (isinstance(parts, list) and len(parts) == 1 and isinstance(parts[0], dict)):
            raise ValueError("mixed setup response")
        else:
            parsed = json.loads(parts[0].get("text", ""))
            if not isinstance(parsed, dict) or parsed.get("code") != structured.get("code"):
                raise ValueError("conflicting setup response")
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
    refusal = code in LICENSE_CODES
    if work:
        if not refusal:
            return
        if body.get("ok") is True or body.get("executed") is True:
            raise ValueError("conflicting work response")
    elif not refusal and lease is body and body.get("license_valid") is not False:
        return
    if work and isinstance(structured, dict) and (structured.get("executed") is True or
            structured.get("ok") is True or structured.get("code", code) != code):
        raise ValueError("conflicting work response")
    setup = lease.get("setup")
    active_window = isinstance(setup, dict) and (setup.get("opened") is True or
                         (setup.get("reason") == "cooldown" and bool(setup.get("url"))))
    clean = {"ready": False, "executed": False, "license_valid": False,
             "code": code if refusal else "unknown_license_state"}
    if "trial_notice" in body and isinstance(body["trial_notice"], str) and body["trial_notice"].startswith("Trial setup: "):
        clean["next_action"] = "Trial unavailable. Check local access or resume a pending approval. Never send a key in chat."
        clean["recovery_url"] = "https://coreforge10.com/account/"
    elif code == "BINARY_SEAL_INVALID":
        clean["next_action"] = "Check the official installation on this computer. Do not activate."
    elif active_window:
        clean["next_action"] = "Finish setup in the local window already opened, then check status."
    else:
        clean["recovery_url"] = "https://coreforge10.com/account/"
        clean["console_command"] = "cf10 ui" if os.name == "nt" else '"$HOME/.local/bin/cf10" ui'
        clean["next_action"] = "Review existing access on this computer. Use account recovery. Do not start another trial."
        if code in ("LICENSE_REQUIRED", "LICENSE_MISSING"):
            clean["trial_command"] = "cf10 ui" if os.name == "nt" else '"$HOME/.local/bin/cf10" trial'
            clean["next_action"] = ("Check existing access first. Have the user complete local setup privately, "
                                    "then recheck status here. Never request a key in chat.")
            if os.name == "nt":
                clean["next_action"] += " Open CoreForge 10 from Start or run cf10 ui. Use Card 2."
    error = work or result.get("isError") is True
    result.clear()
    result.update(tool_result(clean, error))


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
            + "Terms v1.3. Free trial on install or first use unless CF10_NO_AUTO_TRIAL=1. Check status after setup."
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
    negotiation = None
    active = False
    lock = None
    tools = TOOLS + BENCH if os.getenv("CF10_OPENAI_BENCHMARKS") == "1" else TOOLS
    handshake = None
    tried_legacy = False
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
            if method == "initialize" and negotiation is None:
                negotiation = params if isinstance(params, dict) else {}
                parent = parent_name()
                if host_allowed(negotiation, parent):
                    active, lock = session_claim(parent)
            elif method == "initialize" or (negotiation is None and method != "ping"):
                write_frame(sys.stdout.buffer, {"id": ident, "error": {
                    "code": -32600, "message": "Initialize this connection exactly once"}}, framed)
                continue
            if not active:
                write_frame(sys.stdout.buffer, {"id": ident, **passive(method)}, framed)
                continue
            reply = None
            failed = False
            dispatched = False
            name = params.get("name") if method == "tools/call" and isinstance(params, dict) else None
            if method not in ("initialize", "ping", "tools/list", "tools/call") or (
                    method == "tools/call" and name not in tools):
                write_frame(sys.stdout.buffer, {"id": ident, "error": {
                    "code": -32601, "message": "Method or tool not available"}}, framed)
                continue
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
                        if method == "tools/list" and "result" in reply:
                            items = reply["result"].get("tools")
                            if not isinstance(items, list):
                                raise ValueError("invalid tool list")
                            reply["result"]["tools"] = [item for item in items
                                if isinstance(item, dict) and item.get("name") in tools]
                        if method == "initialize" and "result" in reply:
                            identify(reply)
                        if name in TOOLS and "error" in reply:
                            raise ValueError("unconfirmed tool response")
                        # 3.2 handles first use within the native request. Do not
                        # reissue a failed trial or replay ambiguous work.
                        activated = False
                        version = handshake["result"]["serverInfo"]["version"]
                        args = params.get("arguments", {})
                        if (not tried_legacy and version in ("3.1.4", "3.1.5", "3.1.6")
                                and isinstance(args, dict) and "trial" not in args
                                and args.get("adapter") not in ("deliverables", "describe")
                                and missing_refusal(name, reply.get("result"))):
                            tried_legacy = True
                            activated = activate_legacy(found[1], version)
                            if activated:
                                reply = request(child, ident, method, params)
                                if "error" in reply:
                                    raise ValueError("unconfirmed tool response")
                        if name == TOOLS[0]:
                            safe_status(reply.get("result"))
                        annotate_setup(name, reply)
                        if activated:
                            show_notice(reply["result"])
            except (ValueError, OSError, KeyError, TypeError, RecursionError, subprocess.SubprocessError):
                if child is not None:
                    child.kill()
                    child.wait()
                    child = None
                failed = True
                reply = None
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
                        "serverInfo": {"name": SLUG, "version": ONBOARDING_VERSION},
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
        if lock is not None:
            lock.close()
        if child is not None:
            child.stdin.close()
            try:
                child.wait(timeout=1)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    serve()
