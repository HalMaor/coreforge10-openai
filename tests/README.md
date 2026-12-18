# v0.4.1 focused validation

Run on the existing development workbench:
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_*.py' -v

Installer tests default to stub cf10/cf10-agent/cf10-mcp binaries in temporary homes. No activation, engine run, network or live profile change. CF10_TEST_BIN_DIR explicitly opts into an external existing distribution. Tests cover compact/default and full/explicit policy, >=3.1 valid seals, guarded server-companion canonical CLI environment (including empty overrides, candidate-versus-stable separation, lexical symlink paths and paths with spaces), compact-to-full fallback with native two-tool allowlisting, prior v0.4 config upgrade and original-state uninstall, launcher startup, dry runs, idempotence, byte-preserving uninstall, update ownership, conflicts, symlinks and foreign edits. Sink tests validate receipt integrity only; mocked harness tests retain failure/resume contracts.

Native Mac roundtrip and v3.1 reader/runtime contracts are separate evidence. Historical run_mac_acceptance.py, run_final_package_validation.py and cumulative/model harnesses retain their original v0.2/v0.3 assumptions and paths; they are NOT v0.4 release gates or permission to execute production/model work. The private v0.4 Phase 1 comparison and its retained failures are historical evidence; these tests make no new performance claim. Portable full-server fallback relies on host tool policy and may advertise seven tools when the host does not filter them.

Receipt57 host-control regression: preserve only boolean enabled=true/false across dry-run/update and original-byte uninstall; command, approval-policy and non-boolean edits still refuse without writes.
