---
name: xueqiu-social-toolkit
description: >-
  Fetch, normalize, and synthesize Xueqiu (雪球) social discussions, user
  timelines, long-form columns/articles, post comments, keyword searches, and
  Cube (组合) rebalancing commentary. Use whenever the user shares a xueqiu.com
  URL (/S/..., /u/..., /<uid>/<post_id>, /P/ZH...), asks what Xueqiu investors
  or specific KOLs are saying about a stock or sector, wants a bull-vs-bear
  discussion brief, wants to archive a Xueqiu article + top comments, or tracks
  Xueqiu portfolio rebalancing commentary.
---

# Xueqiu Social Toolkit

Browser-session-first workflow for researching **Xueqiu (雪球)** posts, user timelines, long-form columns, comments, and Cube (组合) rebalancing commentary—with **zero manual cookie copying** and a 100% offline/sandbox-safe Python normalizer ([xq.py](./scripts/xq.py)).

## Core Principles

1. **Always use the user's real Chrome session—never raw HTTP cookie scraping.** Xueqiu's social endpoints (`xueqiu.com/query/v1/...`, `xueqiu.com/v4/statuses/...`) sit behind Aliyun WAF (`acw_tc`), which serves HTML verification pages to plain HTTP clients even with copied cookies. Always read from the user's already-logged-in Chrome tab via the `browser` subagent (or the one-paste DevTools Console fallback).
2. **Never bypass anti-bot gates, CAPTCHAs, or login walls.** If Xueqiu prompts to log in or shows a verification challenge (`ok: false`, `reason: "login_required" | "gated"`), **stop immediately** and report it to the user.
3. **Keep everything local inside the sandbox.** [xq.py](./scripts/xq.py) makes zero network requests and stores zero secrets—it runs strictly inside the sandbox for URL parsing, JS snippet generation, filtering, deduplication, and Markdown rendering.
4. **Treat social posts as hypotheses, not facts.** Drop low-signal price chatter (`--min-likes`, `--original-only`), pull top comments for counter-arguments, cite author + Xueqiu URL on every claim, and flag quantitative figures for independent verification.

---

## Step 1: Parse Input & Generate the Browser Extraction Snippet

Run [xq.py](./scripts/xq.py) offline (sandboxed) to normalize the input and build a self-contained JS snippet + target `page_url`:

```bash
# Parse any Xueqiu URL or ticker (600519 -> SH600519, 700.HK -> 00700, /u/..., /P/ZH...)
python3 scripts/xq.py parse-url "<url_or_symbol>"

# Generate {page_url, script} for the matching mode:
python3 scripts/xq.py build-js stock-posts SH600519 --sort reply --pages 2 --json
python3 scripts/xq.py build-js user-posts "https://xueqiu.com/u/8152922548" --pages 2 --json
python3 scripts/xq.py build-js user-articles 8152922548 --pages 1 --json
python3 scripts/xq.py build-js post "https://xueqiu.com/8152922548/298765432" --include-comments --json
python3 scripts/xq.py build-js post-comments "https://xueqiu.com/8152922548/298765432" --pages 2 --json
python3 scripts/xq.py build-js search-posts "出海 产能" --symbol SZ300750 --sort reply --json
python3 scripts/xq.py build-js cube-rebalancing ZH123456 --pages 1 --json
```

See [endpoints.md](./references/endpoints.md) for all modes, flags, and symbol conventions.

---

## Step 2: Run Extraction in the User's Logged-In Chrome Session

### Path A — Automatic Browser Subagent (Default when `/browser` is active)

1. Invoke the `browser` subagent with these strict instructions:
   - **Strict rule:** Do NOT solve, click through, wait out, or bypass any CAPTCHA, verification gate, or login wall. If Chrome remote debugging is unavailable or Xueqiu asks to log in / verify, stop immediately and report it.
   - Check open tabs for a matching `https://xueqiu.com` tab first (reuse an open post/stock/profile tab if already open). Otherwise navigate to the `page_url` returned by `xq.py build-js`.
   - Execute the generated `script` (from `xq.py build-js` / [browser_extract.js](./references/browser_extract.js)) in the page context.
   - Save or return the resulting JSON payload (e.g., to `/tmp/xq_export.json`).
2. **If Chrome remote debugging is off** (`DevToolsActivePort` missing):
   - Tell the user to toggle remote debugging ON once at `chrome://inspect/#remote-debugging`, then retry—or offer Path B right away.

### Path B — DevTools Console Fallback (When `/browser` is not active)

If the `browser` subagent is not available in the current session (e.g., `/browser` wasn't invoked in Antigravity, or running in a CLI-only agent like Claude Code/Codex):
1. Recommend enabling `/browser` for automatic zero-copy extraction next time.
2. Offer the immediate 1-paste fallback: print the snippet from `python3 scripts/xq.py build-js ...` (without `--json`), have the user paste it into Chrome DevTools Console on their logged-in `https://xueqiu.com` tab (it auto-copies the JSON result via `copy(...)`), and pipe it into `xq.py render`:
   ```bash
   pbpaste | python3 scripts/xq.py render - --min-likes 3 --format md
   ```

---

## Step 3: Normalize, Filter & Synthesize

1. Normalize and filter the captured JSON locally (sandboxed):
   ```bash
   python3 scripts/xq.py render /tmp/xq_export.json \
     --heading "SH600519 Discussions" \
     --min-likes 3 \
     --original-only \
     --since 2026-01-01 \
     --format md
   ```
   (If the JSON has `ok: false`, `xq.py render` exits with `2` for `login_required` or `3` for `gated`.)
2. **Include top comments:** On Xueqiu, the strongest rebuttals and channel-check corrections often live in top-liked comments. For deep ticker or column analysis, fetch `post-comments` on the 1–3 highest-signal posts (or pass `--include-comments` on `mode=post`).
3. **Format the deliverable** using [output_templates.md](./references/output_templates.md):
   - Ticker discussion mining → *Template 1: Ticker Bull vs. Bear Research Brief*
   - KOL / user tracking → *Template 2: KOL / Investor Timeline Digest*
   - Single post / column archive → *Template 3: Single Post / Column Knowledge Card*
   - Cube tracking → *Template 4: Cube Rebalancing & Commentary Log*
4. **Preserve citations:** Link every major claim back to its exact Xueqiu author and post URL, and list unverified numbers/rumors under *Claims Requiring Independent Verification*.

---

## Verification Checklist

- [ ] No raw cookie or credentials requested, stored, or printed anywhere.
- [ ] Login walls or WAF gates (`ok: false`) stopped cleanly with zero bypass attempts.
- [ ] `xq.py` ran strictly inside the sandbox (zero network calls).
- [ ] Every synthesized claim cites an author + Xueqiu post URL from captured data.
