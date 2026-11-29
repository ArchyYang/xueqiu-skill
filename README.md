# Xueqiu Social Toolkit (雪球社区研究 Skill)

An open-source **Agent Skill + zero-dependency Python companion CLI** for researching **Xueqiu (雪球)** social discussions, KOL/user timelines, long-form columns, post comments, keyword searches, and Cube (组合) rebalancing commentary.

### Why Browser-Session-First?
Unlike older Xueqiu libraries (`pysnowball`, `xueqiu-api`) that focused on market quotes years ago, Xueqiu's social endpoints (`xueqiu.com/query/v1/...`, `xueqiu.com/v4/statuses/...`) now sit behind **Aliyun WAF**, which serves HTML verification pages to raw Python/Node HTTP requests even when valid cookies are copied in.

Instead of fighting WAFs or copying cookies by hand:
- **Zero manual cookie copying** — reads directly inside your already-logged-in Chrome tab via your agent's browser session (or a 1-paste DevTools Console snippet).
- **Zero dependencies & 100% offline CLI** — `xq.py` uses Python 3.10+ stdlib only to parse URLs/tickers, build ready-to-run JS extraction snippets (`build-js`), and filter/deduplicate/render captured JSON into clean Markdown (`render`).
- **Social-first workflows** — built-in templates for Bull-vs-Bear Ticker Briefs, KOL Digests, Post/Article Knowledge Cards (with top comments), and Cube Rebalancing Logs.
- **Cross-agent compatible** — standard `skills/<name>/SKILL.md` layout (Antigravity, Claude Code, Codex, Cursor, `npx skills`).

---

## Installation

### Via `skills` CLI (Cross-Agent)
```bash
npx skills add ArchyYang/xueqiu-social-toolkit
```

### Workspace Skill (Antigravity / Codex `.agents/skills`)
```bash
git clone https://github.com/ArchyYang/xueqiu-social-toolkit.git
mkdir -p /path/to/your-workspace/.agents/skills
ln -s /path/to/xueqiu-social-toolkit/skills/xueqiu-social-toolkit \
  /path/to/your-workspace/.agents/skills/xueqiu-social-toolkit
```

### Global Personal Skill
```bash
# Antigravity
ln -s /path/to/xueqiu-social-toolkit/skills/xueqiu-social-toolkit ~/.gemini/skills/xueqiu-social-toolkit

# Claude Code
ln -s /path/to/xueqiu-social-toolkit/skills/xueqiu-social-toolkit ~/.claude/skills/xueqiu-social-toolkit
```

---

## Quick Start

### Option 1: Automatic Agent Mode (Antigravity `/browser` or Chrome Remote Debugging)
1. Stay logged in to [xueqiu.com](https://xueqiu.com) in Chrome.
2. Enable Chrome remote debugging once at `chrome://inspect/#remote-debugging`.
3. Ask your agent directly (with `/browser`):
   - *"/browser What are Xueqiu investors saying about SH600519 right now? Give me a bull-vs-bear brief."*
   - *"/browser Digest Xueqiu user `8152922548`'s posts since 2026-01-01 and summarize their ticker stances."*
   - *"/browser Archive `https://xueqiu.com/8152922548/298765432` with its top comments as a Markdown knowledge card."*
   - *"/browser Summarize the latest rebalancing commentary for Cube `ZH123456`."*

### Option 2: 1-Paste DevTools Console Workflow (Any Agent or Terminal)
No browser automation needed—just use `xq.py build-js` + `xq.py render`:

```bash
XQ="python3 skills/xueqiu-social-toolkit/scripts/xq.py"

# 1. Generate a ready-to-paste snippet for your target ticker/user/post/cube:
$XQ build-js stock-posts 600519 --sort reply --pages 2 | pbcopy

# 2. Paste into Chrome DevTools Console on your logged-in xueqiu.com tab
#    (it auto-copies the JSON result via copy())

# 3. Filter, deduplicate, and render cleanly to Markdown (or --format json):
pbpaste | $XQ render - --heading "SH600519 Discussions" --min-likes 5 --original-only
```

All supported `build-js` modes:
```bash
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
xueqiu-social-toolkit/
├── README.md
├── LICENSE
├── skills/
│   └── xueqiu-social-toolkit/
│       ├── SKILL.md                        # Agent skill runbook
│       ├── scripts/
│       │   └── xq.py                       # Zero-dependency offline CLI (parse-url, build-js, render)
│       └── references/
│           ├── browser_extract.js          # In-tab Chrome extractor (all 7 modes)
│           ├── endpoints.md                # Xueqiu social endpoints & symbol conventions
│           └── output_templates.md         # Bull/Bear, KOL Digest, Knowledge Card, Cube templates
└── tests/
    └── test_xq.py                          # Unit tests (zero network required)
```

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
node --check skills/xueqiu-social-toolkit/references/browser_extract.js
```

---

## Responsible Use & Disclaimer

- For **personal research and educational use** with your own authenticated Xueqiu account.
- Intentionally contains **no** CAPTCHA solving, WAF evasion, or anti-bot bypass mechanisms. If Xueqiu prompts for login or verification, the extractor stops cleanly.
- Keep pagination modest (`pages <= 5`, polite pacing built in) and respect Xueqiu's Terms of Service and authors' copyrights.
- Not affiliated with Xueqiu (雪球). Nothing synthesized from social discussions constitutes investment advice.

## License

[MIT](./LICENSE)
