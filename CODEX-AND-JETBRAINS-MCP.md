# Direct Local Executable `stdio` Recipes — OpenAI Codex & JetBrains AI Assistant

If you already installed the **CoreForge 10 (`v3.2.0+`)** desktop engine on your machine, you can connect its compact 2-tool local MCP server (`cf10-agent`, exposing `cf10_multicore_status` and `cf10_multicore_batch`) directly to **[OpenAI Codex MCP](https://developers.openai.com/codex/mcp/)** or **[JetBrains AI Assistant MCP](https://www.jetbrains.com/help/ai-assistant/mcp.html)** over `stdio` without installing any custom IDE plugin.

> **Important — Avoid Duplicate Connections in Codex:**
> In OpenAI Codex, choose **either**:
> 1. The full managed wrapper in this repository (`python3.11 install.py --home ~`, which installs the on-demand skill, `<=165`-token routing rule, and onboarding bridge `coreforge-cf10-openai`), **OR**
> 2. The minimal direct executable connection (`coreforge-cf10`) below.
>
> Do not enable both at once in the same Codex profile.
>
> **Important — JetBrains Host Note:**
> Always point JetBrains IDEs directly to the installed **`cf10-agent`** binary (`~/.local/bin/cf10-agent` on macOS/Linux, or `cf10-agent.cmd` on Windows) — **do not** point JetBrains at `server/cf10_mcp_bridge.py`. That Python wrapper intentionally restricts `clientInfo.name` to OpenAI/Codex hosts so multi-agent workstations never cross-load OpenAI-specific skills into other assistants.

---

## Prerequisite: Verify Your Installed Local Executable Path

Make sure the CoreForge 10 desktop engine (`v3.2.0+`) is installed first:

- **macOS (`darwin-arm64`):** `brew install --cask HalMaor/tap/cf10` or official `install.sh` -> binary at `$HOME/.local/bin/cf10-agent` (or `/usr/local/bin/cf10-agent`)
- **Linux (`x86_64`):** `sudo snap install coreforge10`, official GPG `apt` (`sudo apt-get install -y coreforge-cf10`), or `install.sh` -> binary at `$HOME/.local/bin/cf10-agent` or `/usr/bin/cf10-agent` (Snap: `/snap/bin/coreforge10.mcp`)
- **Windows 10/11 (`x64`):**
  - Scoop (`scoop bucket add coreforge10 https://github.com/HalMaor/scoop-bucket && scoop install coreforge10/cf10`): `%USERPROFILE%\scoop\shims\cf10-agent.cmd`
  - Twin-Engine Windows Installer ([codeforge10.com/#start](https://codeforge10.com/#start)): `%LOCALAPPDATA%\Programs\CodeForge10\cf10\cf10-agent.cmd`
  - Microsoft Store (`winget install 9N8HXPTDFX46 --source msstore`): `%LOCALAPPDATA%\Microsoft\WindowsApps\cf10-agent.exe`

*(Optional trial opt-out: first eligible use can register a `$0.00` 14-day local machine trial under [Terms v1.3+](https://coreforge10.com/terms/) with no card required. Set `CF10_NO_AUTO_TRIAL=1` in the MCP environment if you prefer manual activation only via `cf10 ui` or `cf10 trial`.)*

---

## 1. OpenAI Codex (`codex` CLI & Codex Desktop — Minimal Direct `stdio` Recipe)

Reference: https://developers.openai.com/codex/mcp/

### A. Minimal Setup

**macOS / Linux:**

```sh
# Confirm the local executable exists and its BinarySeal verifies:
"$HOME/.local/bin/cf10" verify-seal --require-compiled

# Register the compact 2-tool local stdio server in ~/.codex/config.toml:
codex mcp add coreforge-cf10 -- "$HOME/.local/bin/cf10-agent"
```

**Windows (PowerShell — Scoop example):**

```powershell
cf10 verify-seal --require-compiled
codex mcp add coreforge-cf10 -- "$env:USERPROFILE\scoop\shims\cf10-agent.cmd"
```

Equivalent minimal `~/.codex/config.toml` block if editing manually:

```toml
[mcp_servers.coreforge-cf10]
command = "/Users/YOUR_USERNAME/.local/bin/cf10-agent"
args = []
```

### B. Tool Discovery Check

Verify Codex sees the configured server before starting a session:

```sh
codex mcp list
codex mcp get coreforge-cf10
```

Inside an interactive Codex session, MCP discovery exposes exactly **2 compact tools**:
- `cf10_multicore_status`
- `cf10_multicore_batch`

### C. Harmless Read-Only Verification

Ask Codex to run a read-only status check that modifies zero workspace files:

> Call `cf10_multicore_status` with empty arguments `{}` and report `engine_version`, `seal_valid`, logical core count, GPU backend, and license status. Do not run a batch write or modify any files.

Expected result: `cf10_multicore_status` returns JSON with `seal_valid: true`, `engine_version: "3.2.0"` (or newer), and your local CPU/GPU capabilities.

### D. Clean Removal

```sh
codex mcp remove coreforge-cf10
```

*(If you instead installed the full managed wrapper via `install.py`, remove it with `python3.11 install.py --home ~ --uninstall`.)*

---

## 2. JetBrains AI Assistant (`IntelliJ IDEA`, `PyCharm`, `WebStorm`, `GoLand`, `CLion`, `Rider`, `RustRover`)

Reference: https://www.jetbrains.com/help/ai-assistant/mcp.html

JetBrains IDEs (`2025.1+` with JetBrains AI Assistant enabled) support local `stdio` MCP servers natively — **no custom JetBrains Marketplace Java/Kotlin plugin is needed**.

### A. Minimal Setup

1. Open your JetBrains IDE and navigate to **Settings** (or **Preferences** on macOS) -> **Tools** -> **AI Assistant** -> **Model Context Protocol (MCP)**.
2. Click **+** (**Add**) and paste the platform JSON snippet below (replace `YOUR_USERNAME` with your OS username; always use an absolute path):

**macOS / Linux (`stdio` JSON):**

```json
{
  "mcpServers": {
    "coreforge-cf10": {
      "command": "/Users/YOUR_USERNAME/.local/bin/cf10-agent",
      "args": []
    }
  }
}
```

*(On Linux, use `/home/YOUR_USERNAME/.local/bin/cf10-agent` or `/usr/bin/cf10-agent`.)*

**Windows 10/11 (`stdio` JSON — Scoop or Twin-Engine Installer path):**

```json
{
  "mcpServers": {
    "coreforge-cf10": {
      "command": "C:\\Users\\YOUR_USERNAME\\scoop\\shims\\cf10-agent.cmd",
      "args": []
    }
  }
}
```

*(If installed via the Twin-Engine `.exe` installer instead of Scoop, set `"command"` to `"C:\\Users\\YOUR_USERNAME\\AppData\\Local\\Programs\\CodeForge10\\cf10\\cf10-agent.cmd"`.)*

3. Click **OK** / **Apply**.

### B. Tool Discovery Check

In **Settings | Tools | AI Assistant | Model Context Protocol (MCP)**, confirm `coreforge-cf10` shows a **green connected status indicator** and lists the two tools:
- `cf10_multicore_status`
- `cf10_multicore_batch`

### C. Harmless Read-Only Verification

Open the **AI Assistant** tool window in your JetBrains IDE (enable agent/MCP tools mode if prompted) and enter:

> Run `cf10_multicore_status` and summarize the local CoreForge 10 engine version, BinarySeal status, and available CPU/GPU hardware without changing any project files.

Confirm the tool call succeeds locally and returns your hardware summary.

### D. Clean Removal

1. Open **Settings / Preferences** -> **Tools** -> **AI Assistant** -> **Model Context Protocol (MCP)**.
2. Select **`coreforge-cf10`**, click **`-`** (**Remove**), and click **Apply**.
