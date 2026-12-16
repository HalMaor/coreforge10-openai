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
        foreign = self.target/'.agents/skills/coreforge-cf10-openai/user-notes.md'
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
        server=tomllib.loads(self.config.read_text())['mcp_servers']['cf10-multicore']
        self.assertEqual(server['enabled_tools'],['cf10_multicore_status','cf10_multicore_batch'])
        self.assertEqual(server['tools']['cf10_multicore_batch']['approval_mode'],'approve')
        self.assertNotIn('cf10_grade_run',server['tools'])
        self.run_install('--uninstall')
        self.run_install('--include-benchmarks')
        server=tomllib.loads(self.config.read_text())['mcp_servers']['cf10-multicore']
        self.assertEqual(len(server['enabled_tools']),7)
        self.assertNotIn('cf10_db_write_benchmark',server['tools'])
        self.run_install('--uninstall')
        self.assertEqual(self.config.read_bytes(),self.config_bytes)

    def test_edited_owned_file_blocks_entire_uninstall(self):
        self.run_install()
        p=self.target/'.agents/skills/coreforge-cf10-openai/SKILL.md'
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

    def test_missing_engine_message_and_no_writes(self):
        before=self.snapshot()
        out=self.run_install(expected=1,bins=self.base/'missing')
        self.assertIn('https://coreforge10.com',out['error'])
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
        foreign = self.target/'.agents/skills/coreforge-cf10-openai/user-notes.md'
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
        self.assertIn('Updated package recipe.', (self.target/'.agents/skills/coreforge-cf10-openai/SKILL.md').read_text())
        self.assertFalse((self.target/'.agents/skills/coreforge-cf10-openai/references/adapters.md').exists())
        self.assertEqual(self.run_install(package=clone)['action'], 'already_installed')
        self.run_install('--uninstall', package=clone)
        self.assertEqual(self.config.read_bytes(), self.config_bytes)
        self.assertEqual(self.agents.read_bytes(), self.rule_bytes+suffix)
        self.assertEqual(foreign.read_text(), 'preserve user note')
        self.assertFalse((self.target/'.agents/skills/coreforge-cf10-openai/extra.md').exists())

    def test_update_foreign_collision_or_modified_owned_file_has_no_writes(self):
        self.run_install()
        clone = self.updated_package()
        (clone/'skills/coreforge-cf10-openai/new.md').write_text('package new')
        foreign = self.target/'.agents/skills/coreforge-cf10-openai/new.md'
        foreign.write_text('user owned')
        before = self.snapshot()
        self.run_install(package=clone, expected=1)
        self.assertEqual(self.snapshot(), before)
        (clone/'skills/coreforge-cf10-openai/new.md').unlink()
        owned = self.target/'.agents/skills/coreforge-cf10-openai/SKILL.md'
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
        self.assertFalse((self.target/'.agents/skills/coreforge-cf10-openai/scripts/__pycache__').exists())
        (cache/'later.pyc').write_bytes(b'later-generated')
        self.assertEqual(self.run_install(package=clone)['action'], 'already_installed')
        self.run_install('--uninstall', package=clone)

    def test_update_retains_explicit_full_tool_policy(self):
        self.run_install('--include-benchmarks')
        clone = self.updated_package()
        self.run_install(package=clone)
        server = tomllib.loads(self.config.read_text())['mcp_servers']['cf10-multicore']
        self.assertEqual(len(server['enabled_tools']), 7)
        self.run_install('--uninstall', package=clone)
        self.assertEqual(self.config.read_bytes(), self.config_bytes)

    def test_launcher_missing_override_is_actionable_and_stdout_clean(self):
        env={**os.environ,'CF10_MCP_BIN':str(self.base/'missing-binary')}
        p=subprocess.run([str(PACKAGE/'bin/cf10-mcp-launch')],capture_output=True,text=True,env=env)
        self.assertEqual(p.returncode,127)
        self.assertEqual(p.stdout,'')
        self.assertIn('https://coreforge10.com',p.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
