---
name: xueqiu
description: >-
  Extract investor theses, evidence, comment counterarguments, industry leads,
  and topic debates from Xueqiu (雪球). Use for xueqiu.com
  URLs, trending posts, stock discussions, KOL articles, or Cube commentary.
  Chrome /browser and Firefox MCP UI only: no tokens, APIs, or injected scripts.
---

# Xueqiu Research — Browser UI Only

Operate Xueqiu as a user would: open pages, use visible controls, read displayed
content, and cite it. **Supported routes are Chrome through a host-provided
`/browser` bridge and Firefox through MCP. Both are UI-only.**
Focus on what makes Xueqiu useful: investor reasoning, industry observations,
substantive rebuttals, and competing investment theses. Do not collect quotes, tick data,
price charts, or routine valuation tables by default. Those remain available
when explicitly requested, not as mandatory enrichment for every research task.
Research is stateless: keep evidence in the current conversation and return the
brief directly. Do not create local research files, snapshots, databases, or
historical baselines, or use browser tools' save-to-file options. Thesis cards
and debate briefs require no Python helper or storage dependency. The optional
[xq.py](./scripts/xq.py) remains for browser preferences, URL normalization and
legacy exports; existing browser profiles/login settings are separate.
Explicitly requested demo recordings are separate media deliverables, not
research archives; never record or save them by default.

## Access Rules

1. **No token/cookie extraction or API requests.** Xueqiu's anti-bot protection
   makes copied credentials plus HTTP requests an unsupported, unreliable route.
   Do not inspect cookies, browser storage, authorization headers, or network
   traffic to reconstruct requests. Do not use curl, requests, API libraries,
   DevTools snippets, `fetch`, XHR, or injected JavaScript—even inside a browser
   tab or through MCP. The old `build-js` command is disabled.
2. **Only normal website interactions.** Use the selected browser's navigation, snapshots,
   page text, screenshots, and input tools. Xueqiu may make its own requests as a
   result of those interactions; do not initiate API requests yourself. Do not
   read hidden application state, undocumented endpoints, or source scripts.
3. **Stop at access gates.** If login, CAPTCHA, verification, or a WAF page
   appears, stop all automated navigation and collection. Ask the user to
   resolve it manually in that browser window. Do not click through, wait out,
   repeatedly reload, change browser fingerprints, or try alternate URLs to
   bypass the gate. Resume only after explicit user confirmation.
4. **Be honest about evidence.** A working browser connection is not a passed
   data test. Capture only what the UI actually exposes, with URL and capture
   time. Missing, truncated, or inaccessible data is not zero or an empty success.
   Distinguish displayed market data from investor opinions and unverified claims.

## Research Modes

Read [the research protocol](./references/research_workflow.md) before extracting
claims. It defines in-session evidence handling, comment sampling, source
provenance, primary-source checks, and synthesis.

| Request | Deliverable | Default collection budget |
| :--- | :--- | :--- |
| A post/article or "extract the thesis" | Thesis cards with cited counterarguments and a verification queue | One full post; up to 3 substantive popular and 3 recent comments |
| "Top 10 trending posts" | Ten concise summaries in feed order, followed by key disagreements and research leads | Ten unique posts; at most 6 comments per post; no automatic topic expansion |
| "Top 10, deeply analyze only one" | Ten linked summaries plus one selected post's thesis, rebuttals, and verification questions | Ten full post bodies; comments only for the selected post, up to 3 popular and 3 recent |
| A company/topic debate or industry question | Shared proposition, supporting/opposing/conditional cases, source overlap, decisive questions | Up to 8 posts; try different authors and opposing searches, never force balance |
| An author's views or Cube decisions | Stated reasoning / disclosed decision case studies | Up to 8 posts or visible events; no inference of actual holdings or executions |

Use at most two search queries and two pagination/load-more steps across a
research run unless the user requests more. These are ceilings, not quotas;
stop when evidence suffices and disclose gaps. Browser gates always take
precedence. Do not initiate a schedule, large crawl, or external verification
merely because a topic looks interesting.

## 1. Connect Naturally

- Honor an explicit browser choice first, then check `python3 scripts/xq.py config get`.
  If neither selects Chrome or Firefox, ask once: *"Which browser would you like
  to use for Xueqiu?"* Offer **Chrome — /browser** and **Firefox — MCP** through
  the host's question tool. Explain any unavailable bridge; do not silently switch.
- Save the chosen browser with `python3 scripts/xq.py config set-browser chrome`
  or `firefox`. Reuse that preference on later requests; explicit changes update
  it. `config reset` clears it. An `XUEQIU_BROWSER` environment override takes
  precedence over the saved file; explain that if it conflicts with the choice.
- Discover the chosen browser's actual tools. Compatibility metadata is not a
  live connection check. Reuse a connected bridge; otherwise offer its relevant
  setup or **Cancel**. An explicit setup request already provides that choice.
- Keep the user's original ticker, URL, and research goal throughout setup.
  Show just the next necessary action. Do not offer a cookie/API or console fallback.
- Do not restart, unlock, or terminate another browser session. Firefox uses the
  dedicated profile described below; Chrome uses the session exposed by the
  user's approved `/browser` bridge.

### Chrome — Host `/browser` Bridge

Use Chrome when the host actually provides `/browser`, a browser agent, or an
equivalent Chrome UI bridge. Do not claim that every host has that slash command
or invoke a nonexistent agent. Follow the bridge's connection/setup instructions;
remote-debugging requirements depend on the host and Chrome version.

In a host with `/browser`, a request can be:

> /browser Compare investor theses and comment counterarguments about SH600519.

Pass the same access rules to the browser agent: no token/cookie access, API calls,
injected scripts, hidden-state inspection, or gate bypass. Use its tab navigation,
page reading, screenshot, click, typing, hover, and scroll tools. If the bridge
exposes JavaScript/network tools too, do not use them for this skill.

If Chrome cannot connect, explain the specific connection error and offer setup
or an explicit switch to Firefox—not a console/API fallback. Do not switch
browsers to work around an encountered Xueqiu verification gate.

### Firefox — MCP

Use a dedicated persistent profile outside the repository; do not attach to the
user's everyday Firefox. If setup is needed, explain that it opens a separate
window and may require the user to sign in there once.

The tested server release is `@mozilla/firefox-mcp@0.11.1`. Check its `--help`
when upgrading. Enable UI tools, **not `script`, `network`, or privileged modules**:

```bash
npx -y @mozilla/firefox-mcp@0.11.1 \
  --profilePath "$HOME/.firefox-mcp/xueqiu" \
  --tools pages snapshot input screenshot
```

For Copilot CLI on macOS/Linux:

```bash
copilot mcp add xueqiu-firefox --timeout 60000 -- \
  npx -y @mozilla/firefox-mcp@0.11.1 \
  --profilePath "$HOME/.firefox-mcp/xueqiu" \
  --tools pages snapshot input screenshot
```

Check existing configuration before adding or changing an entry, and preserve
unrelated servers. Windows and JSON configuration require a resolved absolute
profile path rather than a literal `$HOME` or `~`. The server stores its profile
in a `firefox_mcp_profile` subdirectory. Use one client per profile.

Discover actual mounted tools and their schemas. After configuration changes,
use the host's MCP reconnect flow; do not assume already-mounted tools changed.
Do not use an old `evaluate_script` tool even if it remains exposed until reconnect.

For an explicitly requested recording, Firefox 154+ supports the optional
`screencast` module alongside the UI modules above. Discover the mounted
`screencast_start` and `screencast_stop` schemas before use. A recording captures
one page viewport and does not follow newly opened tabs. For a multi-tab demo,
record separate clips or state the narrower coverage. Stop and finalize each
recording before closing its tab, including during cleanup. Report recording
failures honestly; never claim an unstarted or unfinished video was saved.

## 2. Open and Read the Website

Tool names below are Firefox MCP examples. For Chrome, use the selected bridge's
equivalent UI tools and its actual schemas; do not assume matching tool names.

1. Use `list_pages`, then select a relevant tab or open a new one at the user's
   Xueqiu URL. Start at `https://xueqiu.com` when no specific URL is provided.
   Normal redirects to `www.xueqiu.com` are fine; record the final URL.
2. Inspect the page with `take_snapshot` or `get_page_text`. For a blank or
   ambiguous page, inspect a screenshot once. If the state remains unclear,
   report it rather than interpreting it as no data or issuing a retry loop.
3. If login or verification blocks access, pause with:
   *"Please complete login or verification in the selected browser window, then choose
   Continue."* Offer **Continue / Stop** through the question tool. If the user
   is unavailable, leave the E2E test blocked; do not claim completion.
4. Read [UI navigation](./references/ui_navigation.md) for the research task.
   Use visible tabs, search fields, sort controls, next-page buttons, and
   scrolling. Discover element references from a fresh snapshot before interacting; never
   guess selectors, controls, or tool arguments. Do not interact with login or
   verification controls on the user's behalf.
5. Use page text or scoped snapshots for displayed tables and posts. For charts
   or canvas-only content, use screenshots and visible hover controls if supported.
   Do not invent exact values from a chart image or substitute hidden API data.
6. Open post permalinks to read full text and comments where available. Preserve
   author, publication time, displayed engagement, and the actual permalink.
   If text is paywalled, truncated, or unavailable, label that limitation.
   Follow the tab ownership and cleanup rules below rather than accumulating tabs.

Keep collection within the selected research mode's budget; for other requests,
default to one relevant page and at most two visible pagination/load-more steps.
Stop at any gate or error.
Do not leave an indefinite refresh loop running.

### Top 10 Trending Posts

For "top 10 trending/trendy posts," use the homepage **热门 post feed**, not the
sidebar's 热门话题 or 热股榜. State this interpretation without requiring another
browser-choice prompt. Follow the detailed
[top-10 procedure](./references/ui_navigation.md#top-10-trending-posts).

Record existing tabs and the original selection first. Keep the homepage open
as an anchor and process **one temporary post tab at a time**:
open from the feed, read the full post, retain its summary and exact source URL,
close that owned tab, then return to the same feed without refreshing it.
Capture the first ten unique posts in observed order, with capture time and any
feed changes or missing content disclosed. Do not silently replace unreadable
posts or describe this sample as an official fixed ranking.

When the user asks for ten posts but analysis of only one, still read and
summarize all ten bodies. Select one of those posts for bounded comment sampling
and deeper analysis; do not expand the other nine into comment research or a
cross-post debate. Return the ten-post overview before the single-post analysis.

Track tabs created by this task separately from pre-existing tabs. Prefer stable
tab IDs; when a bridge exposes only numeric indices, list tabs again immediately
before closing and match the owned tab to its current index. Indices can shift
on opening as well as closing. Never close a tab merely because its URL matches
a source, and never use bulk "close other tabs" commands.

On success, error, or cancellation, close identifiable task-owned research tabs
and restore the original selection if it still exists. Preserve pre-existing
tabs. While awaiting manual login/verification, leave the gated tab open and stop
collection; resume cleanup after Continue/Stop. If ownership is ambiguous or a
close fails, stop opening more tabs and report what remains rather than guessing.
Finish by listing tabs to verify cleanup, not merely assuming close succeeded.
These rules apply equally to Chrome `/browser` and Firefox MCP.

## 3. Extract, Challenge, and Synthesize

Follow [the research protocol](./references/research_workflow.md):

1. Preserve atomic claims separately from the agent's interpretation. Capture
   stated assumptions, causal reasoning, catalysts, horizon, and invalidation
   conditions; unknown is not permission to invent a field.
2. Read substantive objections and author responses. Link comments to the actual
   thread and record their visible locator when no comment permalink exists.
3. Trace cited material to its underlying origin where visible. Reposts and
   repeated reports are not independent confirmation. Firsthand claims are
   self-reported, not automatically verified.
4. Group claims around the same explicit proposition and compare horizons.
   Prefer evidence specificity and relevance over popularity. Do not turn a
   personalized sample into global sentiment, a credibility score, or a trade.
5. Keep external primary-source checking separate and only perform it when
   requested. Otherwise output a concrete verification queue. A checked document
   can support one observation without proving the entire investment thesis.
6. Synthesize directly in the conversation. Do not create research archives,
   stable cross-session IDs, or a historical comparison pipeline.

### End-to-End Verification

The default research E2E is **connection -> readable post -> claim and comment
capture -> cited thesis/debate -> owned-tab cleanup**. No local research files
or helper commands are part of this E2E. Do not claim source checks or opposing
views that were not observed.

Only for explicitly requested market-data polling, use this separate E2E:

1. Open a requested page and establish that it is readable, without an access gate.
2. Capture one visible data sample: final URL, capture time, displayed quote
   timestamp, price/valuation fields, and relevant text that the page exposes.
3. If polling was requested, take a second sample after a modest interval
   (default 30 seconds), using the website's normal live updates or an ordinary
   page refresh when needed. Never refresh while gated. Use a supported browser
   wait or host delay; do not inject a polling script.
4. Compare the two samples. Unchanged values are valid, especially outside
   trading hours. Do not describe a stale or delayed quote as real-time.
5. Produce a short analysis grounded in those observations. For a research brief,
   also read the relevant financial/discussion UI and distinguish facts from views.
6. Report each stage separately: **connection, page access, collection,
   second sample, analysis**. Mark blocked stages explicitly. A login/WAF block
   is not a passed E2E test, even if the browser launched successfully.

## 4. Synthesize with Citations

Use [output templates](./references/output_templates.md) as a guide, omitting
unobserved fields rather than filling them with guesses. Cite the source page,
author/post URL for social claims, and capture time for changing data. State the
sample size, sort order, visible date range, and any pagination limitations.

For new UI captures, synthesize directly from observed evidence using the
thesis/debate templates. No JSON export, local renderer, saved baseline, or
research storage is required. Do not feed raw browser text to the legacy
API-shaped renderer. The optional helper retains existing-export support only:

```bash
python3 scripts/xq.py parse-url "https://xueqiu.com/S/SH600519"
python3 scripts/xq.py render existing-export.json --format md
```

Chrome and Firefox preferences select the corresponding UI route. Older saved
preferences for other browsers require an explicit supported-browser choice.
`build-js` returns an explicit retirement error; do not recreate its extractor.

## Checklist

- [ ] All live access used the chosen Chrome `/browser` or Firefox MCP UI route.
- [ ] No credentials, API requests, injected scripts, or hidden state were used.
- [ ] Login/verification gates stopped collection until user confirmation.
- [ ] Findings cite visible page evidence and distinguish data from opinion.
- [ ] Claims, counterarguments, and agent interpretations are distinguished.
- [ ] Shared/unknown source origins are not counted as independent confirmation.
- [ ] Unchecked claims have a verification queue, not a "verified" label.
- [ ] Research stays in the current conversation; no local research storage or helper dependency.
- [ ] Trending samples preserve observed feed order and disclose incomplete reads.
- [ ] Temporary research tabs are closed and pre-existing tabs preserved; any
      gated or unclosed tabs are explicitly reported.
- [ ] E2E status reflects real data collection and analysis, not just launch.
