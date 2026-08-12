# AGENTS.md

## Cursor Cloud specific instructions

This repository is an "installer workspace" that hosts three loosely-related products:

- `src/` — `@anaisbetts/mcp-installer`, a Node.js/TypeScript **MCP server** (stdio). This is the only piece that is built and run locally.
- `extension/` — **GetPower DANMAN** Manifest V3 browser extension (vanilla JS, no build step). Loaded unpacked into Chrome/Firefox.
- `gas-bridge-kit/` — Google Apps Script (`.gs`) files. These are the extension's optional backend and **cannot run locally**; they must be deployed to Google Apps Script. Out of scope for local dev.

### MCP server (`src/` → `lib/`)

- Dependencies + build: `npm install` runs the `prepare` script automatically (`tsc && shx chmod +x ./lib/index.mjs`), which compiles `src/index.mts` to `lib/index.mjs`. So a bare `npm install` is enough to build. Re-run `npm run prepare` to rebuild after editing `src/`.
- Build output (`lib/`) and `node_modules/` are git-ignored.
- Type check only: `npx tsc --noEmit`.
- Run: `node lib/index.mjs`. It is an MCP server that speaks JSON-RPC over **stdio** (no port, no HTTP). It does not print anything on startup and waits for a client — this is expected, not a hang. Drive it with an MCP client over stdio (e.g. `@modelcontextprotocol/sdk`'s `Client` + `StdioClientTransport`).
- Core behavior: its `install_repo_mcp_server` / `install_local_mcp_server` tools write to the Claude Desktop config. On Linux/macOS that path is `~/Library/Application Support/Claude/claude_desktop_config.json`. `fs.writeFileSync` does **not** create parent directories, so if Claude Desktop is not installed you must `mkdir -p "$HOME/Library/Application Support/Claude"` first, otherwise the tool returns an ENOENT error. `install_repo_mcp_server` also calls `npm view <pkg>` (needs network).

### Lint / formatting

- There is **no working lint setup**. `package.json` has no `lint` script, and although `eslint.config.mjs` / `.prettierrc` exist, `eslint` and its plugins are **not** declared in `package.json` and are not installed. `eslint.config.mjs` also only targets `./src/*.{ts,tsx}` while the source is `src/index.mts`, so it would match nothing. Use `npx tsc --noEmit` as the static check instead. Do not add eslint to the update script.

### Browser extension (`extension/`)

- No build/bundler. Load unpacked: `chrome://extensions` → enable Developer mode → **Load unpacked** → select the `extension/` folder (or `about:debugging` on Firefox).
- Many features (DANMAN chat, memory/RAG, form auto-fill, config sync) require the `gas-bridge-kit` backend and/or third-party API keys (Anthropic/OpenAI/Gemini/Firecrawl/Salesforce) and won't work locally without them.
- Features that work fully locally with no backend/keys: the injected sidebar (trigger button on the right edge of any page, or `Ctrl+Shift+D`), page scraping, and **link/content extraction** (EJECT tab) which reads the current tab's DOM.
