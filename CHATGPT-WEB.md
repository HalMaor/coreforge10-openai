# ChatGPT web is a separate connection surface

This package targets local Codex CLI, Codex desktop and the Codex IDE extension. The `stdio` binary runs on that client machine. Installing it does not give ChatGPT web access to a customer's filesystem, local GPU or localhost.

ChatGPT web requires a reachable remote MCP app/connector with supported authentication and transport. Do not paste the local TOML or a `stdio` path into a web connector. CF10's recorded website test drive is evidence playback, not a live cloud CF10 worker or customer-machine benchmark. There is no production remote CF10 service included in this package.

Current evaluation routes:

1. Read the same human/agent evidence at [CoreForge 10](https://coreforge10.com), including claims, limitations and recorded `/agent-try` output.
2. For a real local trial, install the external sealed engine under its existing trial/license policy, then choose the local Codex integration in README.md.
3. A future hosted integration needs its own authentication, tenant isolation, resource/spend caps and deployment review. It must describe where computation runs and whether files leave the customer's machine. A hosted worker does not use their local GPU automatically.

A local plugin manifest is not evidence of public marketplace acceptance. Directory review and hosted connection availability remain separate release steps. No tokens, keys or credentials belong in this package.

References: [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins), [OpenAI MCP guide](https://developers.openai.com/api/docs/guides/tools-remote-mcp).
