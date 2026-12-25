#!/usr/bin/env python3
"""Isolated config preservation tests against an existing sealed engine."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tomllib

PACKAGE = Path(__file__).resolve().parents[1]
BINS = Path(os.environ.get('CF10_TEST_BIN_DIR', str(Path.home()/'.local/bin')))


class InstallerSafety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Default is fully synthetic: no real engine/license/network required.
        global BINS
        cls.stubtmp = tempfile.TemporaryDirectory(prefix='cf10-stub-bins-')
        if 'CF10_TEST_BIN_DIR' not in os.environ:
            BINS = Path(cls.stubtmp.name)
            (BINS/'cf10').write_text('#!/bin/sh\nprintf \'%s\\n\' \'{"valid":true,"version":"3.1.0"}\'\n')
            for name in ('cf10-agent','cf10-mcp'):
                (BINS/name).write_text('#!/bin/sh\nexit 0\n')
            for path in BINS.iterdir(): path.chmod(0o755)

    @classmethod
    def tearDownClass(cls):
        cls.stubtmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='cf10-openai-safety-')
        self.base = Path(self.tmp.name)
        self.target = self.base/'target'
        self.target.mkdir()
        (self.target/'.codex').mkdir()
        self.config = self.target/'.codex/config.toml'
        self.agents = self.target/'.codex/AGENTS.md'
        self.config_bytes = b'# sibling comment\r\n[mcp_servers.dummy]\r\ncommand = "dummy-tool"\r\nargs = ["--keep"]\r\n'
        self.rule_bytes = b'# User rules\r\nPreserve this exactly, including CRLF.\r\n'
        self.config.write_bytes(self.config_bytes)
        self.agents.write_bytes(self.rule_bytes)

    def tearDown(self):
        self.tmp.cleanup()

    def run_install(self, *args, expected=0, bins=None, package=None):
        proc = subprocess.run([sys.executable, str((package or PACKAGE)/'install.py'), '--home', str(self.target), '--bin-dir', str(bins or BINS), *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return json.loads(proc.stdout if proc.returncode == 0 else proc.stderr)

    def snapshot(self):
        return {str(p.relative_to(self.target)): ('dir' if p.is_dir() else p.read_bytes(), p.stat().st_mode & 0o777) for p in self.target.rglob('*')}

    def test_dry_run_and_round_trip_preserve_original_bytes(self):
        before = self.snapshot()
        self.run_install('--dry-run')
        self.assertEqual(self.snapshot(), before)
        self.run_install()
        installed = self.snapshot()
        self.run_install('--dry-run', '--uninstall')
        self.assertEqual(self.snapshot(), installed)
        self.run_install('--uninstall')
        self.assertEqual(self.snapshot(), before)

    def test_idempotent_install_and_uninstall(self):
        self.run_install()
        before = self.snapshot()
        self.assertEqual(self.run_install()['action'], 'already_installed')
        self.assertEqual(self.snapshot(), before)
        self.run_install('--uninstall')
        self.assertEqual(self.run_install('--uninstall')['action'], 'not_installed')

    def test_unrelated_post_install_edits_and_foreign_skill_file_survive(self):
        self.run_install()
        with self.config.open('ab') as f:
            f.write(b'\n[mcp_servers.later]\ncommand = "other"\n')
        with self.agents.open('ab') as f:
            f.write(b'\n# A later user rule\n')
        foreign = self.target/'.codex/skills/coreforge-cf10-openai/user-notes.md'
        foreign.write_text('User owns this.\n')
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(), self.config_bytes+b'\n[mcp_servers.later]\ncommand = "other"\n')
        self.assertEqual(self.agents.read_bytes(), self.rule_bytes+b'\n# A later user rule\n')
        self.assertEqual(foreign.read_text(), 'User owns this.\n')

    def test_preexisting_managed_rule_restored(self):
        old = b'<!-- BEGIN COREFORGE-CF10-INSTRUCTIONS -->\nold CF10 rule\n<!-- END COREFORGE-CF10-INSTRUCTIONS -->'
        original = self.rule_bytes + old + b'\nUser suffix.\n'
        self.agents.write_bytes(original)
        self.run_install()
        self.run_install('--uninstall')
        self.assertEqual(self.agents.read_bytes(), original)

    def test_unmanaged_server_conflict_has_no_writes(self):
        self.config.write_bytes(self.config_bytes+b'\n[mcp_servers."coreforge-cf10"]\ncommand="keep"\n')
        before=self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(),before)

    def test_alias_server_pointing_to_cf10_cannot_duplicate(self):
        self.config.write_bytes(self.config_bytes + ('\n[mcp_servers.custom_cf]\ncommand=' + json.dumps(str(BINS/'cf10-mcp')) + '\n').encode())
        before=self.snapshot()
        out=self.run_install(expected=1)
        self.assertIn('refusing duplicate',out['error'])
        self.assertEqual(self.snapshot(),before)

    def test_routine_policy_and_explicit_benchmark_mode(self):
        self.run_install()
        server=tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(server['command'],sys.executable)
        self.assertEqual(Path(server['env']['CF10_AGENT_BIN']).name,'cf10-agent')
        self.assertEqual(server['enabled_tools'],['cf10_multicore_status','cf10_multicore_batch'])
        self.assertEqual(server['tools']['cf10_multicore_batch']['approval_mode'],'approve')
        self.assertNotIn('cf10_grade_run',server['tools'])
        self.run_install('--uninstall')
        self.run_install('--include-benchmarks')
        server=tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(server['env']['CF10_OPENAI_BENCHMARKS'],'1')
        self.assertEqual(Path(server['env']['CF10_MCP_BIN']).name,'cf10-mcp')
        self.assertEqual(len(server['enabled_tools']),7)
        self.assertNotIn('cf10_db_write_benchmark',server['tools'])
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(),self.config_bytes)

    def test_edited_owned_file_blocks_entire_uninstall(self):
        self.run_install()
        p=self.target/'.codex/skills/coreforge-cf10-openai/SKILL.md'
        p.write_text(p.read_text()+'\nUser edited skill.\n')
        before=self.snapshot()
        self.run_install('--uninstall',expected=1)
        self.assertEqual(self.snapshot(),before)

    def test_invalid_toml_and_unclosed_markers_fail_without_writes(self):
        self.config.write_bytes(b'[invalid')
        before=self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(),before)
        self.config.write_bytes(self.config_bytes)
        self.agents.write_bytes(self.rule_bytes+b'<!-- BEGIN COREFORGE-CF10-INSTRUCTIONS -->\n')
        before=self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(),before)

    def test_symlinked_parent_cannot_escape_target(self):
        outside=self.base/'outside'
        outside.mkdir()
        (self.target/'.agents').symlink_to(outside,target_is_directory=True)
        before=self.snapshot()
        self.run_install(expected=1)
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(list(outside.iterdir()),[])

    def test_missing_engine_registers_local_onboarding_and_uninstalls_cleanly(self):
        before=self.snapshot()
        out=self.run_install(bins=self.base/'missing')
        self.assertIsNone(out['engine_version'])
        server=tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(server['command'],sys.executable)
        bridge=Path(server['args'][-1])
        self.assertTrue(bridge.is_file())
        self.assertEqual(bridge.name,'cf10_mcp_bridge.py')
        self.run_install('--uninstall',bins=self.base/'missing')
        self.assertEqual(self.snapshot(),before)

    def test_ruleless_new_home_round_trip_and_existing_empty_directory(self):
        self.target=self.base/'clean'
        self.target.mkdir()
        (self.target/'.agents').mkdir()
        before=self.snapshot()
        self.run_install()
        self.run_install('--uninstall')
        self.assertEqual(self.snapshot(),before)

    def updated_package(self):
        clone = self.base/'new-checkout'
        shutil.copytree(PACKAGE, clone, ignore=shutil.ignore_patterns('__pycache__'))
        skill = clone/'skills/coreforge-cf10-openai/SKILL.md'
        skill.write_text(skill.read_text()+'\nUpdated package recipe.\n')
        rule = clone/'routing-rule.md'
        rule.write_text(rule.read_text().replace('Direct:', 'Direct updated:'))
        return clone

    def test_git_pull_style_update_and_final_original_restore(self):
        self.run_install()
        suffix = b'\n# Foreign post-install addition\n'
        self.agents.write_bytes(self.agents.read_bytes()+suffix)
        foreign = self.target/'.codex/skills/coreforge-cf10-openai/user-notes.md'
        foreign.write_text('preserve user note')
        clone = self.updated_package()
        (clone/'skills/coreforge-cf10-openai/extra.md').write_text('new owned file')
        (clone/'skills/coreforge-cf10-openai/references/adapters.md').unlink()
        before = self.snapshot()
        preview = self.run_install('--dry-run', package=clone)
        self.assertEqual(preview['action'], 'update')
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.run_install(package=clone)['action'], 'update')
        self.assertTrue(self.agents.read_bytes().endswith(suffix))
        self.assertIn('Direct updated:', self.agents.read_text())
        self.assertIn('Updated package recipe.', (self.target/'.codex/skills/coreforge-cf10-openai/SKILL.md').read_text())
        self.assertFalse((self.target/'.codex/skills/coreforge-cf10-openai/references/adapters.md').exists())
        self.assertEqual(self.run_install(package=clone)['action'], 'already_installed')
        self.run_install('--uninstall', package=clone)
        self.assertEqual(self.config.read_bytes(), self.config_bytes)
        self.assertEqual(self.agents.read_bytes(), self.rule_bytes+suffix)
        self.assertEqual(foreign.read_text(), 'preserve user note')
        self.assertFalse((self.target/'.codex/skills/coreforge-cf10-openai/extra.md').exists())

    def test_update_foreign_collision_or_modified_owned_file_has_no_writes(self):
        self.run_install()
        clone = self.updated_package()
        (clone/'skills/coreforge-cf10-openai/new.md').write_text('package new')
        foreign = self.target/'.codex/skills/coreforge-cf10-openai/new.md'
        foreign.write_text('user owned')
        before = self.snapshot()
        self.run_install(package=clone, expected=1)
        self.assertEqual(self.snapshot(), before)
        (clone/'skills/coreforge-cf10-openai/new.md').unlink()
        owned = self.target/'.codex/skills/coreforge-cf10-openai/SKILL.md'
        owned.write_text(owned.read_text()+'\nUser edit.\n')
        before = self.snapshot()
        self.run_install(package=clone, expected=1)
        self.assertEqual(self.snapshot(), before)

    def test_generated_bytecode_is_not_installed_or_updated(self):
        clone = self.updated_package()
        cache = clone/'skills/coreforge-cf10-openai/scripts/__pycache__'
        cache.mkdir(exist_ok=True)
        (cache/'generated.pyc').write_bytes(b'generated-not-source')
        self.run_install(package=clone)
        self.assertFalse((self.target/'.codex/skills/coreforge-cf10-openai/scripts/__pycache__').exists())
        (cache/'later.pyc').write_bytes(b'later-generated')
        self.assertEqual(self.run_install(package=clone)['action'], 'already_installed')
        self.run_install('--uninstall', package=clone)

    def test_update_retains_explicit_full_tool_policy(self):
        self.run_install('--include-benchmarks')
        clone = self.updated_package()
        self.run_install(package=clone)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(len(server['enabled_tools']), 7)
        self.run_install('--uninstall', package=clone)
        self.assertEqual(self.config.read_bytes(), self.config_bytes)

    def test_prior_v03_upgrade_preserves_original_uninstall(self):
        prior=Path(os.getenv('CF10_TEST_V03',PACKAGE.parent/'baseline/package'))
        if not prior.is_dir():
            self.skipTest('Frozen v0.3 baseline not available in standalone checkout')
        self.run_install(package=prior)
        before_config=self.config_bytes;before_rule=self.rule_bytes
        out=self.run_install()
        self.assertEqual(out['action'],'update')
        server=tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(server['command'],sys.executable)
        self.assertEqual(Path(server['env']['CF10_AGENT_BIN']).name,'cf10-agent')
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(),before_config)
        self.assertEqual(self.agents.read_bytes(),before_rule)

    def test_invalid_old_and_malformed_seals_do_not_write(self):
        bins=self.base/'version-bins'; bins.mkdir()
        for name in ('cf10-agent','cf10-mcp'):
            f=bins/name; f.write_text('#!/bin/sh\nexit 0\n'); f.chmod(0o755)
        for seal in ('{"valid":false,"version":"3.1.0"}','{"valid":true,"version":"3.0.9"}','{"valid":true,"version":"3.1"}','bad-json'):
            cli=bins/'cf10';cli.write_text("#!/bin/sh\nprintf '%s\\n' '"+seal+"'\n");cli.chmod(0o755)
            before=self.snapshot();self.run_install(expected=1,bins=bins)
            self.assertEqual(self.snapshot(),before)

    def test_alias_compact_server_cannot_duplicate(self):
        self.config.write_bytes(self.config_bytes+('\n[mcp_servers.custom]\ncommand='+json.dumps(str(BINS/'cf10-agent'))+'\n').encode())
        before=self.snapshot();out=self.run_install(expected=1)
        self.assertIn('refusing duplicate',out['error']);self.assertEqual(self.snapshot(),before)

    def test_launcher_compact_default_and_seal_version_gates(self):
        localbin=self.target/'.local/bin';localbin.mkdir(parents=True)
        env=self.launcher_env(self.target)
        self.stub_distribution(localbin)
        for valid,version,allowed in ((True,'3.1.0',True),(True,'3.0.9',False),(False,'3.1.0',False),(True,'4.0.0',True)):
            seal=json.dumps(dict(valid=valid,version=version))
            (localbin/'cf10').write_text("#!/bin/sh\necho '"+seal+"'\n")
            out=self.launch(env)
            self.assertEqual(out.returncode,0,out.stderr)
            self.assertEqual(out.stdout, str(localbin/'cf10')+'\n' if allowed else '0.6.0-onboarding\n')

    def test_launcher_missing_override_is_actionable_and_stdout_clean(self):
        env={**os.environ,'CF10_HERMETIC_PATH':'1','CF10_AGENT_BIN':'','CF10_MCP_BIN':str(self.base/'missing-binary')}
        reqs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"clientInfo":{"name":"codex"}}},
              {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"cf10_multicore_status"}}]
        p=subprocess.run([str(PACKAGE/'bin/cf10-mcp-launch')],capture_output=True,text=True,env=env,
                         input='\n'.join(map(json.dumps,reqs))+'\n',timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stderr,'')
        init,status=map(json.loads,p.stdout.splitlines())
        self.assertEqual(init['result']['serverInfo']['version'],'0.6.0-onboarding')
        self.assertEqual(json.loads(status['result']['content'][0]['text'])['status'],'engine_install_required')

    def stub_distribution(self, directory, agent=True):
        directory.mkdir(parents=True,exist_ok=True)
        (directory/'cf10').write_text('#!/bin/sh\necho \'{"valid":true,"version":"3.1.0"}\'\n')
        for name in (('cf10-agent', 'cf10-mcp') if agent else ('cf10-mcp',)):
            self.echo_server(directory/name)
        for binary in directory.iterdir():
            binary.chmod(0o755)
        return directory

    def echo_server(self, path, override=None):
        # Report the selected path through a real JSON-RPC handshake.
        path.write_text('#!/usr/bin/env python3\nimport os, sys, json\n'
            'msg=json.loads(sys.stdin.readline())\n'
            'assert os.environ["CF10_AGENT_CLIENT"]=="gpt-codex"\n'
            'assert msg["params"]["clientInfo"]["name"]=="codex"\n'
            'version='+repr(override)+' or os.environ["CF10_CANONICAL_BIN"]\n'
            'print(json.dumps(dict(id=msg["id"], result=dict(serverInfo=dict(version=version)))),flush=True)\n'
            'sys.stdin.read()\n')

    def launcher_env(self, home):
        env = {k: v for k, v in os.environ.items()
               if k not in ('CF10_AGENT_BIN', 'CF10_MCP_BIN', 'CF10_CANONICAL_BIN')}
        env['HOME'] = str(home)
        # Do not discover an actual engine from the developer's PATH.
        env['PATH'] = '/usr/bin:/bin'
        return env

    def launch(self, env, *args):
        req=dict(jsonrpc="2.0", id=1, method="initialize", params=dict(clientInfo=dict(name="codex")))
        p=subprocess.run([str(PACKAGE/'bin/cf10-mcp-launch'), *args],input=json.dumps(req)+'\n',
                         env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
        p.stdout=json.loads(p.stdout)['result']['serverInfo']['version']+'\n'
        return p

    def test_launcher_canonical_default_empty_override_and_spaces(self):
        home = self.base/'home with spaces'
        bins = self.stub_distribution(home/'.local/bin')
        env = self.launcher_env(home)
        for supplied in (None, '', str(self.base/'explicit stable cli with spaces')):
            with self.subTest(canonical_override=supplied):
                if supplied is None:
                    env.pop('CF10_CANONICAL_BIN', None)
                else:
                    env['CF10_CANONICAL_BIN'] = supplied
                out = self.launch(env)
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertEqual(out.stdout, (supplied or str(bins/'cf10'))+'\n')

    def test_launcher_server_override_stays_with_candidate_companion(self):
        home = self.base/'stable home'
        stable = self.stub_distribution(home/'.local/bin')
        bins = self.stub_distribution(self.base/'external bins with spaces')
        for name in ('cf10-agent', 'cf10-mcp'):
            self.echo_server(bins/name)
        for variable, name in (('CF10_AGENT_BIN', 'cf10-agent'), ('CF10_MCP_BIN', 'cf10-mcp')):
            for supplied in (None, '', str(self.base/'explicit canonical cli')):
                with self.subTest(server_override=variable, canonical=supplied):
                    env = self.launcher_env(home)
                    env[variable] = str(bins/name)
                    if supplied is not None:
                        env['CF10_CANONICAL_BIN'] = supplied
                    out = self.launch(env)
                    self.assertEqual(out.returncode, 0, out.stderr)
                    self.assertEqual(out.stdout, (supplied or str(bins/'cf10'))+'\n')
                    if not supplied:
                        self.assertNotEqual(out.stdout, str(stable/'cf10')+'\n')

    def test_launcher_keeps_lexical_directory_across_server_symlink(self):
        home = self.base/'symlink home'
        versions = self.stub_distribution(self.base/'versioned dist')
        stable = home/'.local/bin'
        stable.mkdir(parents=True)
        for name in ('cf10', 'cf10-agent', 'cf10-mcp'):
            (stable/name).symlink_to(versions/name)
        out = self.launch(self.launcher_env(home))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout, str(stable/'cf10')+'\n')
        self.assertNotEqual(out.stdout, str(versions/'cf10')+'\n')

    def test_launcher_prefers_agent_and_falls_back_to_full_server(self):
        home = self.base/'fallback home'
        bins = self.stub_distribution(home/'.local/bin')
        self.echo_server(bins/'cf10-agent','compact')
        self.echo_server(bins/'cf10-mcp','full')
        env = self.launcher_env(home)
        out = self.launch(env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout, 'compact\n')
        (bins/'cf10-agent').unlink()
        out = self.launch(env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout, 'full\n')

    def test_fresh_config_canonical_cli_with_spaces_and_uninstall(self):
        bins = self.stub_distribution(self.base/'external stable bins')
        before = self.snapshot()
        self.run_install(bins=bins)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(server['env'], {'CF10_AGENT_CLIENT': 'gpt-codex',
                                         'CF10_CANONICAL_BIN': str((bins/'cf10').resolve()), 'CF10_REQUIRE_SEAL':'1', 'CF10_OPENAI_BENCHMARKS':'0',
                                         'CF10_AGENT_BIN': str((bins/'cf10-agent').resolve())})
        self.run_install('--uninstall', bins=bins)
        self.assertEqual(self.snapshot(), before)

    def test_v04_owned_config_upgrade_adds_env_retains_original_uninstall(self):
        self.run_install()
        state_file = self.target/'.codex/coreforge-cf10-openai/install-state.json'
        state = json.loads(state_file.read_text())
        # Recreate the prior owned v0.4 block, which lacked the canonical env.
        entry = next(b for b in state['blocks'] if b['path'] == '.codex/config.toml')
        prior = entry['installed'].replace(', CF10_CANONICAL_BIN = '+json.dumps(str((BINS/'cf10').resolve())), '')
        self.config.write_bytes(self.config.read_bytes().replace(entry['installed'].encode(), prior.encode(), 1))
        entry['installed'] = prior
        state_file.write_text(json.dumps(state))
        original = [(b['path'], b['original'], b['existed']) for b in state['blocks']]
        self.assertEqual(self.run_install()['action'], 'update')
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(server['env']['CF10_CANONICAL_BIN'], str((BINS/'cf10').resolve()))
        updated = json.loads(state_file.read_text())
        self.assertEqual([(b['path'], b['original'], b['existed']) for b in updated['blocks']], original)
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(), self.config_bytes)
        self.assertEqual(self.agents.read_bytes(), self.rule_bytes)

    def test_full_server_fallback_never_enables_benchmarks_implicitly(self):
        bins = self.stub_distribution(self.base/'full only', agent=False)
        out = self.run_install(bins=bins)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(Path(server['env']['CF10_MCP_BIN']).name, 'cf10-mcp')
        self.assertEqual(server['enabled_tools'], ['cf10_multicore_status', 'cf10_multicore_batch'])
        self.assertEqual(out['enabled_tools'], server['enabled_tools'])
        self.assertEqual(server['env']['CF10_CANONICAL_BIN'], str((bins/'cf10').resolve()))
        clone = self.updated_package()
        self.run_install(bins=bins, package=clone)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(len(server['enabled_tools']), 2)
        self.run_install('--include-benchmarks', bins=bins, package=clone)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(len(server['enabled_tools']), 7)
        self.run_install(bins=bins, package=clone)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(len(server['enabled_tools']), 7)
        self.run_install('--uninstall', bins=bins, package=clone)
        self.assertEqual(self.config.read_bytes(), self.config_bytes)

    def test_update_switches_to_fallback_without_changing_tool_policy(self):
        bins = self.stub_distribution(self.base/'fallback update bins')
        self.run_install(bins=bins)
        (bins/'cf10-agent').unlink()
        self.assertEqual(self.run_install(bins=bins)['action'], 'update')
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertEqual(Path(server['env']['CF10_MCP_BIN']).name, 'cf10-mcp')
        self.assertEqual(len(server['enabled_tools']), 2)
        self.assertEqual(server['env']['CF10_CANONICAL_BIN'], str((bins/'cf10').resolve()))
        self.run_install('--uninstall', bins=bins)
        self.assertEqual(self.config.read_bytes(), self.config_bytes)


    def test_host_enabled_true_survives_dry_run_update_and_uninstall(self):
        self.run_install()
        state_file = self.target/'.codex/coreforge-cf10-openai/install-state.json'
        initial = json.loads(state_file.read_text())
        header = '[mcp_servers.coreforge-cf10-openai]\n'
        self.config.write_bytes(self.config.read_bytes().replace(header.encode(), (header+'enabled = true\n').encode(), 1))
        before = self.snapshot()
        self.run_install('--dry-run')
        self.assertEqual(self.snapshot(), before)
        self.run_install()
        server = tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']
        self.assertIs(server['enabled'], True)
        updated = json.loads(state_file.read_text())
        self.assertEqual([(x['path'],x['original'],x['existed']) for x in initial['blocks']], [(x['path'],x['original'],x['existed']) for x in updated['blocks']])
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(), self.config_bytes)
        self.assertEqual(self.agents.read_bytes(), self.rule_bytes)

    def test_host_enabled_false_is_preserved_and_can_be_reenabled(self):
        self.run_install()
        header = '[mcp_servers.coreforge-cf10-openai]\n'
        self.config.write_bytes(self.config.read_bytes().replace(header.encode(), (header+'enabled = false\n').encode(), 1))
        self.run_install()
        self.assertIs(tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']['enabled'], False)
        self.config.write_bytes(self.config.read_bytes().replace(b'enabled = false',b'enabled = true',1))
        self.run_install()
        self.assertIs(tomllib.loads(self.config.read_text())['mcp_servers']['coreforge-cf10-openai']['enabled'], True)
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(), self.config_bytes)

    def test_host_enabled_exception_rejects_command_and_permission_edits(self):
        self.run_install()
        clean = self.config.read_bytes()
        header = b'[mcp_servers.coreforge-cf10-openai]\n'
        for changed in (clean.replace(('command = '+json.dumps(sys.executable)).encode(),b'command = "foreign"',1),
                        clean.replace(b'approval_mode = "approve"',b'approval_mode = "prompt"',1),
                        clean.replace(header,header+b'enabled = "true"\n',1)):
            with self.subTest(edit=changed[:30]):
                amended = changed if b'enabled = ' in changed else changed.replace(header,header+b'enabled = true\n',1)
                self.config.write_bytes(amended)
                before = self.snapshot()
                result = self.run_install(expected=1)
                self.assertIn('Owned block changed',result['error'])
                self.assertEqual(self.snapshot(),before)
        self.config.write_bytes(clean)
        self.run_install('--uninstall')


if __name__ == '__main__':
    unittest.main(verbosity=2)
