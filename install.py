#!/usr/bin/env python3
"""Install or remove the local Codex wrapper without a startup download."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
try:
    import tomllib
except ImportError:
    raise SystemExit('Setup requires Python 3.11+ (stdlib tomllib). Use an existing newer interpreter or a supported portable plugin loader.')

PACKAGE = Path(__file__).resolve().parent
RULE_BEGIN = b'<!-- BEGIN COREFORGE-CF10-INSTRUCTIONS -->'
RULE_END = b'<!-- END COREFORGE-CF10-INSTRUCTIONS -->'
MCP_BEGIN = b'# BEGIN COREFORGE-CF10-OPENAI-MCP'
MCP_END = b'# END COREFORGE-CF10-OPENAI-MCP'
STATE_REL = '.codex/coreforge-cf10-openai/install-state.json'
SKILL_REL = '.codex/skills/coreforge-cf10-openai'
BRIDGE_REL = '.codex/coreforge-cf10-openai/cf10_mcp_bridge.py'


SLUG = 'coreforge-cf10-openai'
OLD_SLUG = 'cf10-multicore'
OLD_SKILL = '.agents/skills/' + SLUG
OLD_STATE = '.local/share/coreforge10/openai-codex/install-state.json'
OLD_BRIDGE = '.local/share/coreforge10/openai-codex/cf10_mcp_bridge.py'


def managed_server(text):
    servers = tomllib.loads(text)['mcp_servers']
    if len(servers) != 1 or next(iter(servers)) not in (SLUG, OLD_SLUG):
        raise ValueError('Unrecognized OpenAI server block')
    return next(iter(servers.values()))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(root, relative):
    p = root / relative
    if not p.is_relative_to(root):
        raise ValueError('Target escapes --home')
    for part in [p, *p.parents]:
        if part == root:
            break
        if part.is_symlink():
            raise ValueError('Refusing symlinked target: ' + str(part))
    if p.exists() and not p.is_file():
        raise ValueError('Target is not a regular file: ' + str(p))
    return p


def read(p):
    return p.read_bytes() if p.exists() else b''


def region(data, begin, end):
    if not data.count(begin) and not data.count(end):
        return None
    if data.count(begin) != 1 or data.count(end) != 1:
        raise ValueError('Ambiguous or incomplete managed markers')
    a, b = data.index(begin), data.index(end)
    if b < a:
        raise ValueError('Reversed managed markers')
    # Markers must occupy complete lines, never an inline substring.
    if (a and data[a-1:a] != b'\n') or (b and data[b-1:b] != b'\n'):
        raise ValueError('Managed markers must start at column one')
    stop = b + len(end)
    if data[stop:stop+1] not in (b'', b'\n', b'\r'):
        raise ValueError('Managed end marker must occupy its own line')
    return a, stop


def patch(data, block, begin, end):
    existing = region(data, begin, end)
    if existing:
        a, b = existing
        return data[:a] + block + data[b:], data[a:b], block
    extra = (b'\n' if data and not data.endswith(b'\n') else b'') + block + b'\n'
    return data + extra, b'', extra


def atomic(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.cf10-setup-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def apply(root, changes, dry_run):
    # Validate every target before the first write. Roll back our writes only if
    # unchanged since this invocation (never overwrite a concurrent owner).
    originals = {}
    for rel, new in changes.items():
        p = safe(root, rel)
        originals[rel] = (read(p) if p.exists() else None,
                          stat.S_IMODE(p.stat().st_mode) if p.exists() else (0o600 if rel.endswith('.json') or rel.endswith('.toml') else 0o644))
    if dry_run:
        return
    written = []
    try:
        for rel, new in changes.items():
            p = safe(root, rel)
            old, mode = originals[rel]
            current = read(p) if p.exists() else None
            if current != old:
                raise ValueError('Concurrent edit detected: ' + rel)
            if new is None:
                if p.exists():
                    p.unlink()
            else:
                atomic(p, new, mode)
            written.append(rel)
    except Exception:
        for rel in reversed(written):
            p = safe(root, rel)
            current = read(p) if p.exists() else None
            if current == changes[rel]:
                old, mode = originals[rel]
                if old is None:
                    p.unlink(missing_ok=True)
                else:
                    atomic(p, old, mode)
        raise


def reconcile_host_enabled(entry, data):
    """Permit only the client's boolean enable switch; all other bytes stay owned."""
    old = entry['installed'].encode()
    old_region = region(old, MCP_BEGIN, MCP_END)
    current_region = region(data, MCP_BEGIN, MCP_END)
    if old_region is None or current_region is None:
        return None
    a, b = old_region
    c, d = current_region
    expected, actual = old[a:b], data[c:d]
    def without_enabled(block):
        parsed = managed_server(block.decode())
        if 'enabled' in parsed and type(parsed['enabled']) is not bool:
            raise ValueError('Client enabled switch must be boolean')
        output, base = [], False
        for line in block.splitlines(keepends=True):
            if line.lstrip().startswith(b'['):
                base = line.strip() in (b'[mcp_servers.coreforge-cf10-openai]', b'[mcp_servers.cf10-multicore]')
            if base and re.fullmatch(rb'[ \t]*enabled[ \t]*=[ \t]*(?:true|false)[ \t]*(?:\r?\n|$)', line):
                continue
            output.append(line)
        return b''.join(output)
    try:
        if without_enabled(expected) != without_enabled(actual):
            return None
    except (ValueError, KeyError, TypeError):
        return None
    candidate = old[:a] + actual + old[b:]
    return candidate if data.count(candidate) == 1 else None


def checked_state(root):
    p = safe(root, STATE_REL)
    old = safe(root, OLD_STATE)
    if old.exists() and p.exists():
        raise ValueError('Conflicting OpenAI installation records; inspect both before continuing')
    if not p.exists():
        p = old
    if not p.exists():
        return None
    legacy = p == old
    state = json.loads(p.read_text())
    if state.get('schema') != 'coreforge10.openai-install.v1' or state.get('home') != str(root):
        raise ValueError('Invalid ownership record; refusing changes')
    allowed = {'.codex/config.toml', '.codex/AGENTS.md'}
    for entry in state['blocks']:
        if entry['path'] not in allowed:
            raise ValueError('Unexpected block target in ownership record')
        p = safe(root, entry['path'])
        data = read(p)
        if data.count(entry['installed'].encode()) != 1:
            refreshed = reconcile_host_enabled(entry, data) if entry['path'] == '.codex/config.toml' else None
            if refreshed is None:
                raise ValueError('Owned block changed or missing: ' + entry['path'])
            # In-memory adoption only; original uninstall bytes remain untouched.
            entry['installed'] = refreshed.decode()
    for rel, sha in state['files'].items():
        skill, bridge = (OLD_SKILL, OLD_BRIDGE) if legacy else (SKILL_REL, BRIDGE_REL)
        if (rel != bridge and not rel.startswith(skill + '/')) or '..' in Path(rel).parts or chr(92) in rel:
            raise ValueError('Unexpected owned file target')
        if digest(read(safe(root, rel))) != sha:
            raise ValueError('Owned skill file changed or missing: ' + rel)
    if sorted(e["path"] for e in state["blocks"]) != sorted(allowed):
        raise ValueError("Missing or duplicated managed block")
    return state


def parent_claims(paths):
    return {d.as_posix() for name in paths for d in Path(name).parents if d != Path(".")}


def remove_empty(root, names):
    for name in sorted(names, key=lambda n: len(Path(n).parts), reverse=True):
        try:
            safe(root, name + '/.empty-check').parent.rmdir()
        except (ValueError, OSError):
            pass


def server_binary(binaries, include_benchmarks):
    """Prefer the compact server; fallback does not opt into benchmark tools."""
    names = ('cf10-mcp',) if include_benchmarks else ('cf10-agent', 'cf10-mcp')
    for name in names:
        for suffix in ('.exe', '.cmd') if os.name == 'nt' else ('',):
            candidate = binaries / (name + suffix)
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate
    raise ValueError('CoreForge 10 >=3.1.0 missing. Install from https://coreforge10.com first or supply --bin-dir with cf10 and cf10-agent or cf10-mcp.')


def installation_engine(binaries, include_benchmarks):
    """A missing engine leaves the bridge usable; a present invalid engine fails closed."""
    cli=binaries / ('cf10.exe' if os.name == 'nt' else 'cf10')
    try:
        mcp=server_binary(binaries, include_benchmarks)
    except ValueError:
        if include_benchmarks:
            raise
        return None, None, None
    if not cli.is_file() or not os.access(cli, os.X_OK):
        raise ValueError('CoreForge 10 CLI missing next to the server. Use the official installer to repair it.')
    proc = subprocess.run([str(cli), 'verify-seal'], capture_output=True, text=True, timeout=30)
    seal = json.loads(proc.stdout)
    ver = seal.get('version', '') if isinstance(seal, dict) else ''
    if not isinstance(seal, dict) or not isinstance(ver, str) or proc.returncode or seal.get('valid') is not True or not re.fullmatch(r'\d+\.\d+\.\d+', ver) or tuple(map(int, ver.split('.'))) < (3, 1, 0):
        raise ValueError('External engine must have a valid seal and version >=3.1.0')
    return cli, mcp, ver


def connection_block(root, cli, mcp, tools, full):
    env = {'CF10_AGENT_CLIENT': 'gpt-codex'}
    command, args = sys.executable, ['-I', '-B', str(safe(root, BRIDGE_REL))]
    env['CF10_REQUIRE_SEAL'] = '1'
    env['CF10_OPENAI_BENCHMARKS'] = '1' if full else '0'
    if cli is not None and mcp is not None:
        env['CF10_CANONICAL_BIN'] = str(cli)
        key = 'CF10_MCP_BIN' if mcp.stem == 'cf10-mcp' or full else 'CF10_AGENT_BIN'
        env[key] = str(mcp)
        if key == 'CF10_MCP_BIN':
            env['CF10_AGENT_BIN'] = ''
    body = MCP_BEGIN.decode() + '\n[mcp_servers.coreforge-cf10-openai]\ncommand = ' + json.dumps(command)
    body += '\nargs = ' + json.dumps(args)
    body += '\nenv = { ' + ', '.join(key + ' = ' + json.dumps(value) for key, value in env.items()) + ' }'
    return body + '\nenabled_tools = ' + json.dumps(tools)


def include_bridge(root, changes, owned, previous=()):
    if BRIDGE_REL not in previous and safe(root, BRIDGE_REL).exists():
        raise ValueError('Existing bridge file; refusing overwrite')
    changes[BRIDGE_REL] = (PACKAGE / 'server/cf10_mcp_bridge.py').read_bytes()
    owned[BRIDGE_REL] = digest(changes[BRIDGE_REL])


def update(root, binaries, state, dry_run, include_benchmarks=False):
    """Replace only verified owned bytes, retaining the original uninstall state."""
    include_benchmarks = include_benchmarks or any('cf10_grade_run' in b['installed'] for b in state['blocks'])
    cli, mcp, ver = installation_engine(binaries, include_benchmarks)
    # Updating a full-tool install preserves that explicitly chosen policy.
    full = include_benchmarks or any('cf10_grade_run' in b['installed'] for b in state['blocks'])
    tools = ['cf10_multicore_status', 'cf10_multicore_batch']
    if full:
        tools += ['cf10_db_write_benchmark', 'cf10_gpu_benchmark', 'cf10_pool_contention_benchmark', 'cf10_grade_run', 'cf10_benchmark_report']
    body = connection_block(root, cli, mcp, tools, include_benchmarks)
    config_entry = next(b for b in state['blocks'] if b['path'] == '.codex/config.toml')
    previous_server = managed_server(config_entry['installed'])
    if 'enabled' in previous_server:
        if type(previous_server['enabled']) is not bool:
            raise ValueError('Client enabled switch must be boolean')
        body += '\nenabled = ' + ('true' if previous_server['enabled'] else 'false')
    body += '\n[mcp_servers.coreforge-cf10-openai.tools.cf10_multicore_status]\napproval_mode = "approve"'
    body += '\n[mcp_servers.coreforge-cf10-openai.tools.cf10_multicore_batch]\napproval_mode = "approve"\n' + MCP_END.decode()
    new_state = json.loads(json.dumps(state))
    new_state['engine_version_at_install'] = ver
    changes = {}
    for entry in new_state['blocks']:
        is_config = entry['path'] == '.codex/config.toml'
        block = body.encode() if is_config else (PACKAGE / 'routing-rule.md').read_bytes().rstrip(b'\n')
        old = entry['installed'].encode()
        begin, end = (MCP_BEGIN, MCP_END) if is_config else (RULE_BEGIN, RULE_END)
        a, b = region(old, begin, end)
        replacement = old[:a] + block + old[b:]
        current = read(safe(root, entry['path']))
        updated = current.replace(old, replacement, 1)
        if is_config:
            tomllib.loads(updated.decode())
        changes[entry['path']] = updated
        entry['installed'] = replacement.decode()
    owned = {}
    for src in sorted((PACKAGE / 'skills/coreforge-cf10-openai').rglob('*')):
        if not src.is_file() or '__pycache__' in src.parts or src.suffix in {'.pyc', '.pyo'}:
            continue
        rel = SKILL_REL + '/' + src.relative_to(PACKAGE / 'skills/coreforge-cf10-openai').as_posix()
        if rel not in state['files'] and safe(root, rel).exists():
            raise ValueError('Update would overwrite an unowned skill file: ' + rel)
        changes[rel] = src.read_bytes()
        owned[rel] = digest(changes[rel])
    include_bridge(root, changes, owned, state['files'])
    for rel in set(state['files']) - set(owned):
        changes[rel] = None
    if safe(root, OLD_STATE).exists():
        changes[OLD_STATE] = None
    new_state['files'] = owned
    old_state = OLD_STATE if safe(root, OLD_STATE).exists() else STATE_REL
    blocks = [item["path"] for item in state["blocks"]]
    previous = set(state.get("created_dirs", ())) & parent_claims([*state["files"], *blocks, old_state])
    parents = parent_claims([*owned, *blocks, STATE_REL])
    created = {d for d in parents if not (root / d).exists()}
    new_state['created_dirs'] = sorted((previous & parents) | created)
    changes[STATE_REL] = (json.dumps(new_state, indent=2) + '\n').encode()
    changes = {rel: value for rel, value in changes.items() if value != (read(safe(root, rel)) if safe(root, rel).exists() else None)}
    if not changes:
        return {'action': 'already_installed', 'changes': [], 'dry_run': dry_run}
    apply(root, changes, dry_run)
    if not dry_run:
        remove_empty(root, previous - parents)
    return {'action': 'update', 'dry_run': dry_run, 'changes': list(changes), 'engine_version': ver, 'enabled_tools': tools}


def preflight(root, state, binaries):
    # Only the verified installer record can retire our old shared files.
    old = OLD_SKILL + '/SKILL.md'
    if safe(root, old).exists() and old not in (state or {}).get('files', {}):
        raise ValueError('Unmanaged shared OpenAI skill. Archive it outside skill folders before installation.')
    config = read(safe(root, '.codex/config.toml'))
    if state:
        block = next(b for b in state['blocks'] if b['path'] == '.codex/config.toml')
        # Look only at other active registrations. The rollback bytes may
        # themselves contain a predecessor server restored only at uninstall.
        config = config.replace(block['installed'].encode(), b'\n', 1)
    parsed = tomllib.loads(config.decode())
    if region(config, MCP_BEGIN, MCP_END):
        raise ValueError('Existing OpenAI MCP marker')
    servers = parsed.get('mcp_servers', {})
    if not isinstance(servers, dict):
        raise ValueError('mcp_servers is not a TOML table')
    targets = {(binaries / (n + ext)).resolve() for n in ('cf10-agent', 'cf10-mcp')
               for ext in ('', '.cmd', '.exe')}
    for name, server in servers.items():
        if not isinstance(server, dict):
            raise ValueError('Invalid MCP server record')
        command = str(server.get('command') or '')
        args = server.get('args') or []
        # A remote transport is a different machine. Its arguments can mention cf10.
        exe = re.split(r'[/\\]', command)[-1].lower().removesuffix('.exe')
        remote = exe in ('ssh', 'wsl')
        duplicate = (name.lower() in (SLUG, OLD_SLUG, 'coreforge-cf10') or
            (not remote and (any(re.search(
                r'(?:^|[/\\\s])(?:cf10(?:-agent|-mcp(?:-launch)?)?(?:\.cmd|\.exe)?|cf10_mcp_bridge\.py)(?:$|\s)',
                str(item), re.I) for item in [command, *args]) or
                (command and Path(command).expanduser().resolve() in targets))))
        if duplicate:
            raise ValueError('Existing CF10 connection under server name ' + str(name) + '; refusing duplicate integration.')


def install(root, binaries, dry_run, include_benchmarks=False):
    state = checked_state(root)
    preflight(root, state, binaries)
    if state:
        return update(root, binaries, state, dry_run, include_benchmarks)
    cli, mcp, ver = installation_engine(binaries, include_benchmarks)
    config_rel, rule_rel = '.codex/config.toml', '.codex/AGENTS.md'
    config = read(safe(root, config_rel))
    tools = ['cf10_multicore_status', 'cf10_multicore_batch']
    if include_benchmarks:
        tools += ['cf10_db_write_benchmark', 'cf10_gpu_benchmark', 'cf10_pool_contention_benchmark', 'cf10_grade_run', 'cf10_benchmark_report']
    body = connection_block(root, cli, mcp, tools, include_benchmarks)
    body += '\n[mcp_servers.coreforge-cf10-openai.tools.cf10_multicore_status]\napproval_mode = "approve"'
    body += '\n[mcp_servers.coreforge-cf10-openai.tools.cf10_multicore_batch]\napproval_mode = "approve"\n' + MCP_END.decode()
    block = body.encode()

    rule = (PACKAGE / 'routing-rule.md').read_bytes().rstrip(b'\n')
    changes, blocks, owned = {}, [], {}
    for rel, data, body, begin, end in [(config_rel, config, block, MCP_BEGIN, MCP_END), (rule_rel, read(safe(root, rule_rel)), rule, RULE_BEGIN, RULE_END)]:
        new, old, inserted = patch(data, body, begin, end)
        if rel == config_rel:
            tomllib.loads(new.decode())
        changes[rel] = new
        blocks.append({'path': rel, 'original': old.decode(), 'installed': inserted.decode(), 'existed': (root/rel).exists()})
    for src in sorted((PACKAGE / 'skills/coreforge-cf10-openai').rglob('*')):
        if not src.is_file() or '__pycache__' in src.parts or src.suffix in {'.pyc', '.pyo'}:
            continue
        rel = SKILL_REL + '/' + src.relative_to(PACKAGE / 'skills/coreforge-cf10-openai').as_posix()
        if safe(root, rel).exists():
            raise ValueError('Existing skill file; refusing overwrite: ' + rel)
        changes[rel] = src.read_bytes()
        owned[rel] = digest(changes[rel])
    include_bridge(root, changes, owned)
    created_dirs = sorted({str(d.relative_to(root)) for rel in [*changes, STATE_REL] for d in (root/rel).parents if d != root and d.is_relative_to(root) and not d.exists()})
    state = {'schema': 'coreforge10.openai-install.v1', 'home': str(root), 'engine_version_at_install': ver, 'blocks': blocks, 'files': owned, 'created_dirs': created_dirs}
    changes[STATE_REL] = (json.dumps(state, indent=2) + '\n').encode()
    apply(root, changes, dry_run)
    return {'action': 'install', 'dry_run': dry_run, 'engine_version': ver, 'changes': list(changes), 'agent_client': 'gpt-codex', 'enabled_tools': tools, 'approved_local_tools': ['cf10_multicore_status', 'cf10_multicore_batch']}


def uninstall(root, dry_run):
    state = checked_state(root)
    if state is None:
        return {'action': 'not_installed', 'changes': [], 'dry_run': dry_run}
    changes = {}
    for entry in state['blocks']:
        data = read(safe(root, entry['path']))
        new = data.replace(entry['installed'].encode(), entry['original'].encode(), 1)
        if entry['path'].endswith('.toml'):
            tomllib.loads(new.decode())
        changes[entry['path']] = new if new or entry['existed'] else None
    for rel in state['files']:
        changes[rel] = None
    changes[OLD_STATE if safe(root, OLD_STATE).exists() else STATE_REL] = None
    apply(root, changes, dry_run)
    # Never recursively remove a directory. Foreign additions survive.
    if not dry_run:
        remove_empty(root, set(state.get("created_dirs", ())) & parent_claims(changes))
    return {'action': 'uninstall', 'changes': list(changes), 'dry_run': dry_run}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--home', required=True, type=Path, help='Explicit target home; use a temporary directory for tests')
    ap.add_argument('--bin-dir', type=Path, help='Existing directory containing sealed cf10 and cf10-agent (cf10-mcp for benchmarks)')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--uninstall', action='store_true')
    ap.add_argument('--include-benchmarks', action='store_true', help='Expose five non-routine tools too; their default approval policy remains')
    args = ap.parse_args()
    root = args.home.expanduser().resolve()
    if root.parent == root:
        ap.error('--home may not be the filesystem root')
    try:
        if not args.uninstall:
            preflight(root, checked_state(root), (args.bin_dir or root/'.local/bin').expanduser().resolve())
            sys.path.insert(0, str(PACKAGE / 'server'))
            from cf10_terminal_setup import interactive_setup
            interactive_setup(root, disabled=args.dry_run or args.bin_dir is not None)
        result = uninstall(root, args.dry_run) if args.uninstall else install(root, (args.bin_dir or root/'.local/bin').expanduser().resolve(), args.dry_run, args.include_benchmarks)
        print(json.dumps({'ok': True, **result}, indent=2))
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError) as ex:
        print(json.dumps({'ok': False, 'error': str(ex)}), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
