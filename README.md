# GetPower DANMAN + MCP installer workspace

This repository now hosts:

- `extension/` — **GetPower DANMAN v7.5.1** browser extension (unified webhook settings, updated LLM catalog, GAS Console tab)
- `gas-bridge-kit/` — Apps Script bridge files (`DANMAN_Bridge.gs`, `Bridge_ConfigSync.gs`, Drive/Enterprise helpers)
- `src/` — original `@anaisbetts/mcp-installer` MCP server

## Quick start (extension)

1. Load unpacked: Chrome → `chrome://extensions` → Load unpacked → `extension/`
2. Options → **Quick Connect** (or sidebar Settings): paste Apps Script `/exec` URL + secret → **Sync from Webhook**
3. Deploy `gas-bridge-kit/DANMAN_Bridge.gs` + `Bridge_ConfigSync.gs` on your backend so Sync can pull Drive/Sheets IDs and API keys
4. Optional: set Script Property `GAS_UI_URL` and open the sidebar **GAS** tab for the HTML console

See `extension/README.md` and `gas-bridge-kit/README.md` for details.
