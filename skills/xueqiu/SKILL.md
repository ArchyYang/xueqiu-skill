---
name: xueqiu
description: >-
  Full-stack Xueqiu (雪球) research skill covering market quotes, K-line charts,
  hot/trending stocks, financial statements & F10 profiles, stock discussions,
  KOL/user timelines, long-form columns, post comments, keyword search, and
  Cube (组合) rebalancing commentary. Use whenever the user shares a xueqiu.com
  URL (/S/..., /u/..., /<uid>/<post_id>, /P/ZH...) or asks to pull Xueqiu
  quotes, valuations, financials, trending tickers, investor discussions,
  KOL digests, article archives, or Cube rebalancing logs.
---

# Xueqiu Skill (雪球全栈研究技能)

Scalable, browser-session-first workflow for researching **all of Xueqiu (雪球)**—combining **market data, fundamentals/F10, trending sentiment, social discussions, KOL timelines, columns, and Cubes (组合)**—with **zero manual cookie copying** and a 100% offline/sandbox-safe Python companion CLI ([xq.py](./scripts/xq.py)).

## Core Principles

1. **Always use the user's real Chrome session—never raw HTTP cookie scraping.** Xueqiu's social endpoints (`xueqiu.com/query/v1/...`, `xueqiu.com/v4/statuses/...`) sit behind Aliyun WAF (`acw_tc`), which serves HTML verification pages to plain HTTP clients even with copied cookies. Use the canonical origin `https://xueqiu.com` (without `www.`) so both `xueqiu.com` social endpoints and `stock.xueqiu.com` market/financial endpoints work seamlessly.
2. **Never bypass anti-bot gates, CAPTCHAs, or login walls.** If Xueqiu prompts to log in or shows a verification challenge (`ok: false`, `reason: "login_required" | "gated"`), **stop immediately** and report it to the user.
3. **Keep `xq.py` strictly inside the sandbox.** [xq.py](./scripts/xq.py) makes zero network requests and stores zero secrets—it handles URL/ticker normalization, JS snippet generation (`build-js`), deduplication/filtering, and Markdown/JSON rendering (`render`).
4. **Cross-check social claims against fundamentals & price.** One of the biggest advantages of a unified Xueqiu skill is pairing `quote` / `financials` / `kline` with `stock-posts` + `post-comments` so investor claims can be grounded in actual valuation and financial metrics.

---

## Step 1: Parse Input & Generate the Browser Extraction Snippet

Run [xq.py](./scripts/xq.py) offline (sandboxed) to normalize the target and build a self-contained JS snippet + canonical `page_url`:

```bash
# Parse any Xueqiu URL or ticker (600519 -> SH600519, 700.HK -> 00700, /u/..., /P/ZH...)
python3 scripts/xq.py parse-url "<url_or_symbol>"

# --- Watchlist, Market & Sentiment ---
python3 scripts/xq.py build-js watchlist --json
python3 scripts/xq.py build-js quote SH600519 --json
python3 scripts/xq.py build-js quote "SH600519,00700,AAPL" --json
python3 scripts/xq.py build-js kline SH600519 --period day --count 30 --json
python3 scripts/xq.py build-js hot-stocks --market cn --count 20 --json

# --- Fundamentals & F10 ---
python3 scripts/xq.py build-js financials SH600519 --statement indicator --count 8 --json
python3 scripts/xq.py build-js financials SH600519 --statement income --report-type Q4 --count 6 --json
python3 scripts/xq.py build-js f10 SH600519 --section company --json
python3 scripts/xq.py build-js f10 SH600519 --section top_holders --json

# --- Social, Columns & Cubes ---
python3 scripts/xq.py build-js stock-posts SH600519 --sort reply --pages 2 --json
python3 scripts/xq.py build-js user-posts "https://xueqiu.com/u/8152922548" --pages 2 --json
python3 scripts/xq.py build-js user-articles 8152922548 --pages 1 --json
python3 scripts/xq.py build-js post "https://xueqiu.com/8152922548/298765432" --include-comments --json
python3 scripts/xq.py build-js post-comments "https://xueqiu.com/8152922548/298765432" --pages 2 --json
python3 scripts/xq.py build-js search-posts "出海 产能" --symbol SZ300750 --sort reply --json
python3 scripts/xq.py build-js cube-rebalancing ZH123456 --pages 1 --json
```

See [endpoints.md](./references/endpoints.md) for all 12 modes, flags, and market/symbol conventions.

---

## Step 2: Select Browser & Run Extraction

First check if the user already has a saved browser preference (sandboxed, offline):
```bash
python3 scripts/xq.py config get
```

### Decision Order
1. **If `browser` is `firefox` AND Firefox MCP tools (`@mozilla/firefox-mcp`) are mounted:** Go straight to **Path A2 (Automatic Firefox MCP)**.
2. **If `browser` is `chrome` (or unset while the `browser` subagent is active):** Try **Path A1 (Automatic Chrome Subagent)** first.
   - If Chrome connects cleanly, save `python3 scripts/xq.py config set-browser chrome` silently and proceed.
   - If `DevToolsActivePort` is missing and no browser preference was saved yet, **do not assume the user uses Chrome**—present the interactive browser picker below!
3. **If `browser` is unset AND Firefox MCP tools are mounted:** Use **Path A2 (Automatic Firefox MCP)** and save `python3 scripts/xq.py config set-browser firefox`.
4. **If `browser` is unset AND no automated browser bridge is active (or Chrome isn't reachable):** Ask the user once using an interactive multiple-choice selector (e.g., `ask_question`, or a concise numbered list if the host agent has no picker tool):
   - Question: *"Which browser are you logged in to Xueqiu (`xueqiu.com`) with?"*
   - Options:
     1. `(Recommended) Google Chrome — Automatic /browser mode (chrome://inspect/#remote-debugging) or 1-paste DevTools`
     2. `Firefox — Automatic via @mozilla/firefox-mcp MCP server, or 1-paste Web Console (Cmd+Opt+K)`
     3. `Safari — 1-paste Web Inspector Console (Cmd+Opt+C)`
     4. `Microsoft Edge — 1-paste DevTools Console (Cmd+Opt+J / F12)`
     5. `Brave — 1-paste DevTools Console (Cmd+Opt+J / F12)`
     6. `Arc — 1-paste DevTools Console (Cmd+Opt+J)`
   - Save the user's choice via `python3 scripts/xq.py config set-browser <chrome|firefox|safari|edge|brave|arc>` so they are never asked again (they can change it anytime with `xq.py config reset`).
5. **If `browser` is set to Firefox without Firefox MCP mounted, or to Safari/Edge/Brave/Arc:** Go straight to **Path B** tailored specifically to their saved browser's shortcut and one-time note from `xq.py config get`.

### Path A1 — Automatic Chrome Subagent (Google Chrome + `/browser`)

1. Invoke the `browser` subagent with these strict instructions:
   - **Strict rule:** Do NOT solve, click through, wait out, or bypass any CAPTCHA, verification gate, or login wall. If Chrome remote debugging is unavailable or Xueqiu asks to log in / verify, stop immediately and report it.
   - Check open tabs for `https://xueqiu.com` (note: for `watchlist`, `quote`, `kline`, `hot-stocks`, `financials`, and `f10` on `stock.xueqiu.com`, ensure the tab origin is `https://xueqiu.com` **without `www.`** so CORS succeeds cleanly; open `page_url` from `xq.py build-js` if needed).
   - Execute the generated `script` (which uses [browser_extract.js](./references/browser_extract.js) with `slim: true` so responses are compact) in the page context.
   - Return the resulting JSON payload directly (or save inside the workspace if large).
2. **If Chrome remote debugging is off** (`DevToolsActivePort` missing) and the user chose Chrome:
   - Tell them to toggle remote debugging ON once at `chrome://inspect/#remote-debugging` (then every future `/browser` run is automatic), or offer Path B immediately.

### Path A2 — Automatic Firefox MCP (`@mozilla/firefox-mcp`)

If the user picks **Firefox** and `@mozilla/firefox-mcp` is not configured yet, **always ask them via multiple-choice picker** which Firefox mode they prefer before editing `mcp_config.json`:
1. **Attach to existing logged-in Firefox (`--connectExisting --marionettePort 2828`)** — zero extra Firefox windows; user starts Firefox with `--marionette --remote-debugging-port`.
2. **Isolated persistent profile (`--autoProfile`, optionally `--headless` after logging in once)** — keeps main Firefox untouched; user logs in to `xueqiu.com` once in `~/.firefox-mcp/`.
3. **1-paste Web Console (Path B)** — zero MCP setup.

When `@mozilla/firefox-mcp` tools are mounted:
1. **Strict rule:** Never solve, click through, or bypass any CAPTCHA, verification gate, or login wall.
2. Call `list_pages` and reuse an existing `https://xueqiu.com` tab (or navigate to `page_url` without `www.` so `stock.xueqiu.com` CORS succeeds).
3. Call `evaluate_script` passing the `fn` string from `xq.py build-js ... --json` (an `async () => { ... }` function) with `timeout: 15000`.
4. If the result returns `{ ok: false, reason: "login_required" }`, stop and ask the user to log in to `https://xueqiu.com` in Firefox, then retry.
5. Pass the returned JSON directly to `xq.py render` (Step 3).

### Path B — 1-Paste DevTools Console (Any Browser Without MCP/Subagent)

1. Print the ready-to-paste snippet from `python3 scripts/xq.py build-js ...` (without `--json`).
2. Give **only the exact shortcut & note for the user's chosen browser** (returned by `xq.py config get`—e.g. `Cmd+Opt+K` + one-time `allow pasting` for Firefox, `Cmd+Opt+C` for Safari, `Cmd+Opt+J` for Chrome/Edge/Brave/Arc) on their logged-in `https://xueqiu.com` tab.
3. Running the snippet auto-copies the compact JSON via `copy(...)`; normalize it via:
   ```bash
   pbpaste | python3 scripts/xq.py render - --min-likes 3 --original-only --format md
   ```

---

## Step 3: Normalize, Filter & Synthesize

1. Normalize and filter the captured JSON locally (sandboxed):
   ```bash
   python3 scripts/xq.py render /tmp/xq_export.json \
     --heading "SH600519 Research" \
     --min-likes 3 \
     --original-only \
     --format md
   ```
   (`xq.py render` accepts raw JSON or fenced ` ```json ... ``` ` blocks, deduplicates by ID and copy-paste spam, and exits with `2` for `login_required` or `3` for `gated`.)
2. **Combine data + social when doing deep stock research:** Pair `quote` + `financials` (for valuation/earnings baseline) with `stock-posts` + `post-comments` (for bull/bear catalysts and channel checks).
3. **Structure the deliverable** using [output_templates.md](./references/output_templates.md):
   - Ticker research → *Template 1: Full Ticker Research Brief* (Quote/Financials snapshot + Bull/Bear synthesis)
   - KOL / user tracking → *Template 2: KOL / Investor Timeline Digest*
   - Single post / column archive → *Template 3: Single Post / Column Knowledge Card*
   - Cube tracking → *Template 4: Cube Rebalancing & Commentary Log*
   - Market pulse / trending tickers → *Template 5: Market Pulse & Trending Stocks*
4. **Preserve citations:** Link every social claim to its author and exact Xueqiu URL, and clearly separate verified financial metrics from unverified community rumors.

---

## Verification Checklist

- [ ] No raw cookie or credentials requested, stored, or printed anywhere.
- [ ] Login walls or WAF gates (`ok: false`) stopped cleanly with zero bypass attempts.
- [ ] `xq.py` ran strictly inside the sandbox (zero network calls).
- [ ] Every social claim cites an author + Xueqiu post URL from captured data.
