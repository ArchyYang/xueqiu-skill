# Xueqiu UI Navigation

Use Chrome `/browser` or Firefox MCP page snapshots to discover the current website controls. Labels and
layouts can change; the descriptions below are destinations, not guaranteed
selectors or routes. Never substitute API calls when a control or field is absent.

Default to investor reasoning and discussion evidence, not market-data gathering.
Apply the [research protocol](./research_workflow.md) to thesis and debate
requests. Quotes, charts, and financial tables below are explicit-request routes.

| Research task | UI route and evidence |
| :--- | :--- |
| Watchlist | Open the site's visible 自选 entry, choose a displayed group, and read its rows. Requires the user's own login. |
| Quote / valuation | Open `/S/<symbol>` and read the displayed quote, timestamp, currency, and valuation fields. For multiple tickers, visit their pages individually. |
| K-line / history | Use the stock page's chart period controls and visible tooltips. Report only readable values; do not claim a complete numerical history from an image. |
| Trending stocks | Open the homepage's visible hot-stock ranking and select a displayed market/time window. Preserve rank and window. |
| Trending posts | Select the homepage 热门 post feed, not the sidebar topics/stocks. Follow the top-10 procedure below; read and close one temporary post tab at a time. |
| Financial statements | Use the stock page's visible 财务 or equivalent section and reporting-period controls. Preserve units, currency, period, and statement type. |
| Company / holders | Use the visible company-information or shareholder section, if available. State the reporting date. |
| Stock discussions | Read the stock page's discussion list; use the displayed sort control. Open relevant post links for complete text. |
| User timeline | Open `/u/<user_id>`, read visible posts, and paginate using the UI. |
| User articles | On the user's page, select a visible article/long-form filter if provided. Otherwise label the sample as a mixed timeline. |
| Post / comments | Open the exact `/<user_id>/<post_id>` permalink and use visible expand/comment controls. Record the displayed comment sort and sample size. |
| Keyword search | Fill the website's search field and submit through UI input tools. Apply only filters actually present. |
| Cube portfolio | Open `/P/<cube_symbol>`, then the visible holdings/rebalancing history. Preserve date, manager commentary, and displayed weights. |

## Top 10 Trending Posts

Use this procedure with either Chrome's host UI bridge or Firefox MCP. All tab
operations use the bridge's discovered tools, never injected scripts.

1. **Establish tab ownership.** List tabs and record the original selection,
   existing tab IDs/URLs, and an initially empty owned-tab ledger. Reuse an
   existing homepage if available; otherwise open one and record it as owned.
   Do not repurpose an unrelated user tab. Allow normal site redirects.
2. **Select the correct feed.** Inspect a fresh snapshot and select the visible
   homepage 热门 control. Confirm that the main column contains posts, not
   videos, sidebar topics, or stock rankings. Record the homepage URL, capture
   time with timezone, and selected feed.
3. **Record the sample order.** Capture author, title/opening text and displayed
   order for the first ten unique post cards, excluding ads/non-post widgets.
   Use visible scrolling, with at most two load-more steps by default. Record
   visible links where exposed; do not invent an abbreviated or missing href.
   If fewer than ten appear within this budget, report the smaller sample.
   Do not refresh or switch feed tabs to manufacture a different top ten.
4. **Open one post.** Return to the target card using normal UI controls and
   a fresh snapshot. Open its visible title/timestamp permalink in a new tab.
   A focused link plus Enter can be more reliable than a coordinate click if
   overlays interfere. If a full destination URL is already exposed by the UI,
   the bridge's new-tab tool can open it directly. Compare tab lists before and
   after: the site may create a background tab at an unexpected index. Record
   the new tab as owned and select it; do not open the next post yet.
5. **Read and retain evidence.** Confirm the author/post matches the sampled
   card, and record the actual final permalink. Read the entire post body,
   expanding visible content where needed. A capped text response is not proof
   of completeness: use scoped snapshots, scrolling, or a larger text limit
   until the body ends. Read only a bounded comment sample if needed, keeping
   comments separate from the author's claims. Retain a concise paraphrase,
   author, displayed publication time/engagement, capture time, and limitations
   before closing. Keep notes in the current conversation only; do not save
   research files or use browser tools' save-to-file options.
6. **Close before continuing.** If the user requested a recording, stop and
   finalize that tab's recording first. Close only that owned post tab, then select the
   homepage anchor. With index-only tools, re-list immediately before closing
   and resolve the current index from the ownership record. Check the returned
   tab state (or list again) to confirm closure. Keep at most one temporary
   post tab open; never open all ten together. If a link unexpectedly navigates
   the anchor in place, do not close it: retain the source and return via normal
   Back navigation, checking the feed before continuing.
7. **Handle changes and interruptions honestly.** Deduplicate by final
   permalink/post ID, not author. If the feed changes, preserve already recorded
   order, re-identify remaining cards from their author and text, and disclose
   any cards that cannot be recovered; do not silently swap in replacements.
   Label truncated/paywalled posts instead of summarizing beyond the evidence.
   On an access gate, pause immediately and leave that tab for manual resolution.
   On other errors or cancellation, stop collection and clean up known owned
   tabs; never continue opening tabs after a cleanup failure. If the user has
   repurposed a tab or ownership is uncertain, leave it open and report it.
8. **Finish and verify cleanup.** Close any remaining identifiable owned tabs,
   including an owned homepage, unless the user asks to keep them. Restore the
   original selected tab if it still exists. Re-list tabs to confirm none of
   the task-owned research tabs remain and no pre-existing tabs were closed.
   If the bridge cannot close a last tab, or cleanup is blocked, report the
   specific leftover instead of claiming completion. Then deliver ten short
   summaries (or the explicitly limited sample), each linked to its exact post,
   followed by the main agreements/disagreements. Label the selection as
   "first ten posts displayed in 热门 at capture time," not a global ranking.
   Separate investor opinions and unverified claims from confirmed observations.

### UI Pitfalls Observed in Firefox

- Timestamp links can open a background tab immediately after the homepage,
  shifting every subsequent index. Do not reuse an old tab-index map.
- A scoped snapshot may match only the first element. Inspect each relevant
  visible card separately if needed; `includeAll` can include visible elements
  omitted by relevance filtering, but does not replace scrolling to load cards.
- A click obscured by a moving overlay may select another feed. Verify the
  destination; do not assume the intended post opened or keep collecting from
  the wrong tab.

## Symbols

| Market | Examples |
| :--- | :--- |
| Shanghai | `SH600519`, `SH688981`, `SH510300` |
| Shenzhen | `SZ000001`, `SZ300750` |
| Beijing | `BJ430047` |
| Hong Kong | `00700`, `09988` |
| US | `AAPL`, `NVDA`, `BRK.B` |
| Cube | `ZH123456` |

`xq.py parse-url` can normalize supported URLs and tickers offline. Open only
Xueqiu URLs during collection; review a link's destination before following it.
External primary-source verification is a separate, explicitly requested stage
under the research protocol, not an automatic link crawl.

## Capture Record

For each observation retain:

- Final page URL and capture time (including timezone).
- The site's displayed market/report/publication timestamp, separately.
- Selected tab, period, sort, and units.
- Visible values or a concise excerpt, with author and permalink for posts.
- Missing fields, truncation, login/verification blocks, or chart-reading limits.

Use screenshots for visual evidence when text tools cannot read the content.
Do not inspect scripts, browser storage, or network traffic to fill missing fields.
