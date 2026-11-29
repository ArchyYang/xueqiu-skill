# Xueqiu Skill (雪球全栈 Agent Skill)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero-brightgreen.svg)](#)
[![Modes: 13](https://img.shields.io/badge/Xueqiu%20Modes-13-orange.svg)](#quick-start)

An open-source, scalable **Agent Skill + zero-dependency Python CLI** for researching **Xueqiu (雪球)**—covering **your personal watchlist (自选股), market quotes, K-line charts, trending stocks, financial statements, F10 profiles, stock discussions, KOL timelines, long-form columns, post comments, keyword search, and Cube (组合) rebalancing commentary**.

| Domain | Modes | What You Get |
| :--- | :--- | :--- |
| **Watchlist & Market** | `watchlist`, `quote`, `kline`, `hot-stocks` | Your personal 自选股 groups + remarks + live quotes, single/batch valuation (PE/PB/PS/dividend yield/52W), OHLCV K-lines, CN/HK/US/Global hot lists |
| **Fundamentals & F10** | `financials`, `f10` | Indicators, income/balance/cash-flow statements (`cn`/`hk`/`us` auto-detected), company profile & top holders |
| **Social & Columns** | `stock-posts`, `user-posts`, `user-articles`, `post`, `post-comments`, `search-posts` | Ticker discussions, KOL timelines, long-form articles, nested comments, keyword search, spam dedup |
| **Portfolios (Cubes)** | `cube-rebalancing` | Cube (`ZH...`) weight shifts, trade prices, and manager rebalancing commentary |

### Why This Architecture?
Older Xueqiu libraries (`pysnowball`, `xueqiu-api`) rely on manually copying `xq_a_token` cookies into raw HTTP scripts—which now routinely hit **Aliyun WAF HTML verification pages** on `xueqiu.com` social endpoints and break whenever tokens expire.

**`xueqiu-skill`** takes a cleaner, browser-session-first approach that scales across all of Xueqiu:
- **Zero manual cookie copying** — runs directly inside your already-logged-in Chrome tab via your agent's browser session (or a 1-paste Chrome DevTools Console fallback).
- **Full-Xueqiu coverage (13 modes)** — combine **personal watchlist + market data + financials + F10** (`watchlist`, `quote`, `kline`, `hot-stocks`, `financials`, `f10`) with **social intelligence & Cubes** (`stock-posts`, `user-posts`, `user-articles`, `post`, `post-comments`, `search-posts`, `cube-rebalancing`).
- **Zero dependencies & 100% offline CLI** — `xq.py` uses Python 3.10+ stdlib only to normalize URLs/tickers, build ready-to-run JS snippets (`build-js`), deduplicate copy-paste spam, filter noise, and render clean Markdown or JSON (`render`).
- **Cross-agent compatible** — follows the standard `skills/<name>/SKILL.md` layout (Antigravity, Claude Code, Codex, Cursor, `npx skills`).

---

## Installation

### Via `skills` CLI (Cross-Agent)
```bash
npx skills add ArchyYang/xueqiu-skill
```

### Workspace Skill (Antigravity / Codex `.agents/skills`)
```bash
git clone https://github.com/ArchyYang/xueqiu-skill.git
mkdir -p /path/to/your-workspace/.agents/skills
ln -s /path/to/xueqiu-skill/skills/xueqiu \
  /path/to/your-workspace/.agents/skills/xueqiu
```

### Global Personal Skill
```bash
# Antigravity
ln -s /path/to/xueqiu-skill/skills/xueqiu ~/.gemini/skills/xueqiu

# Claude Code
ln -s /path/to/xueqiu-skill/skills/xueqiu ~/.claude/skills/xueqiu
```

---

## Quick Start

### Option 1: Automatic Agent Mode (Antigravity `/browser` or Chrome Remote Debugging)
1. Stay logged in to [xueqiu.com](https://xueqiu.com) in Chrome.
2. Enable Chrome remote debugging once at `chrome://inspect/#remote-debugging`.
3. Ask your agent directly (with `/browser`):
   - *"/browser Pull SH600519 quote, recent financials, and top Xueqiu discussions—give me a bull-vs-bear research brief."*
   - *"/browser Show today's top 20 hot CN stocks on Xueqiu."*
   - *"/browser Digest Xueqiu user `8152922548`'s posts and articles since 2026-01-01."*
   - *"/browser Archive `https://xueqiu.com/8152922548/298765432` with its top comments as a Markdown knowledge card."*
   - *"/browser Check the latest rebalancing commentary for Cube `ZH123456`."*

### Option 1B: Automatic Firefox Mode (`@mozilla/firefox-mcp`)
Works in **Antigravity, Claude Code, Cursor, or any MCP-compatible agent**—add Mozilla's official Firefox MCP server once to your `mcp_config.json` (e.g. `~/.gemini/config/mcp_config.json` for Antigravity).

**Mode 1 (Recommended — attach to your existing logged-in Firefox, zero extra windows):**
```json
{
  "mcpServers": {
    "firefox": {
      "command": "npx",
      "args": ["-y", "@mozilla/firefox-mcp@latest", "--connectExisting", "--marionettePort", "2828", "--tools", "pages", "snapshot", "input", "console", "script"]
    }
  }
}
```
Start Firefox with remote ports enabled:
```bash
/Applications/Firefox.app/Contents/MacOS/firefox --marionette --remote-debugging-port &
```

**Mode 2 (Isolated persistent profile — keeps your daily Firefox separate):**
Replace `"--connectExisting", "--marionettePort", "2828"` with `"--autoProfile"` (log in to [xueqiu.com](https://xueqiu.com) once in that window, then optionally add `"--headless"`).

Once connected, just ask your agent directly (*"Check my Xueqiu watchlist"* or *"Pull SH600519 quote, financials, and discussions"*). Zero copy-pasting!

### Option 2: 1-Paste DevTools Console Workflow (Firefox, Safari, Edge, Brave, Arc, or Any Terminal)
Works in **any modern browser**—on first run, the Skill asks you to pick your browser from a dropdown and saves your preference (`xq.py config set-browser <browser>`) so you get exact shortcuts for your browser:

```bash
XQ="python3 skills/xueqiu/scripts/xq.py"

# Optional: save your preferred browser once (chrome | firefox | safari | edge | brave | arc)
$XQ config set-browser firefox

# 1. Generate a ready-to-paste snippet for any mode:
$XQ build-js quote SH600519 | pbcopy
$XQ build-js stock-posts 600519 --sort reply --pages 2 | pbcopy

# 2. Paste into your browser's DevTools Console on your logged-in https://xueqiu.com tab
#    (Firefox: Cmd+Opt+K, type `allow pasting` once; Safari: Cmd+Opt+C; Chrome/Edge/Brave/Arc: Cmd+Opt+J)
#    The snippet auto-copies compact JSON via copy().

# 3. Filter, deduplicate, and render cleanly to Markdown (or --format json):
pbpaste | $XQ render - --heading "SH600519 Research" --min-likes 5 --original-only
```

All 13 `build-js` modes:
```bash
# Watchlist, Market & Sentiment
$XQ build-js watchlist
$XQ build-js quote "SH600519,00700,AAPL"
$XQ build-js kline 600519 --period day --count 30
$XQ build-js hot-stocks --market cn --count 20

# Fundamentals & F10
$XQ build-js financials 600519 --statement indicator --count 8
$XQ build-js financials 600519 --statement income --report-type Q4 --count 6
$XQ build-js f10 600519 --section company
$XQ build-js f10 600519 --section top_holders

# Social, Columns & Cubes
$XQ build-js stock-posts 600519 --sort reply --pages 2
$XQ build-js user-posts "https://xueqiu.com/u/8152922548" --pages 2
$XQ build-js user-articles 8152922548 --pages 1
$XQ build-js post "https://xueqiu.com/8152922548/298765432" --include-comments
$XQ build-js post-comments "https://xueqiu.com/8152922548/298765432" --pages 2
$XQ build-js search-posts "出海 产能" --symbol 300750 --sort reply
$XQ build-js cube-rebalancing ZH123456 --pages 1
```

---

## Repository Structure

```text
xueqiu-skill/
├── README.md
├── LICENSE
├── skills/
│   └── xueqiu/
│       ├── SKILL.md                        # Agent skill runbook
│       ├── scripts/
│       │   └── xq.py                       # Zero-dependency offline CLI (parse-url, build-js, render)
│       └── references/
│           ├── browser_extract.js          # In-tab browser extractor (13 modes, slimmed payloads)
│           ├── endpoints.md                # All Xueqiu endpoints, flags & symbol conventions
│           └── output_templates.md         # Bull/Bear, KOL Digest, Knowledge Card, Cube templates
└── tests/
    └── test_xq.py                          # Unit tests (zero network required)
```

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
node --check skills/xueqiu/references/browser_extract.js
```

---

## Responsible Use & Disclaimer

- For **personal research and educational use** with your own authenticated Xueqiu account.
- Intentionally contains **no** CAPTCHA solving, WAF evasion, or anti-bot bypass mechanisms. If Xueqiu prompts for login or verification, the extractor stops cleanly.
- Keep pagination modest (`pages <= 5`, polite pacing built in) and respect Xueqiu's Terms of Service and authors' copyrights.
- Not affiliated with Xueqiu (雪球). Nothing synthesized constitutes investment advice.

## License

[MIT](./LICENSE)
