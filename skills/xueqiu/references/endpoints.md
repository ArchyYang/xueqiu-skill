# Xueqiu Endpoints & Modes Reference

All endpoints are invoked inside the user's already-logged-in `https://xueqiu.com` Chrome tab via `references/browser_extract.js` (zero raw-HTTP WAF issues, zero manual cookie copying).

> **CORS Tip:** Always run `stock.xueqiu.com` modes (`quote`, `kline`, `hot-stocks`, `financials`, `f10`) from `https://xueqiu.com` (without `www.`), which is Xueqiu's canonical CORS origin.

## Symbol & ID Conventions

| Market / Entity | Format | Examples |
| :--- | :--- | :--- |
| Shanghai A-share / STAR / ETF | `SH` + 6 digits | `SH600519`, `SH688981`, `SH510300` |
| Shenzhen A-share / ChiNext | `SZ` + 6 digits | `SZ000001`, `SZ300750` |
| Beijing Stock Exchange | `BJ` + 6 digits | `BJ430047` |
| Hong Kong stocks | 5 zero-padded digits | `00700`, `09988`, `03690` |
| US stocks | Standard uppercase ticker | `AAPL`, `NVDA`, `BRK.B` |
| User ID | Numeric string from `/u/<id>` | `8152922548` |
| Post ID | Second numeric segment from `/<uid>/<post_id>` | `298765432` |
| Cube (组合) | `ZH` + digits from `/P/ZH...` | `ZH123456` |

## All 13 Supported `build-js` Modes

### Watchlist, Market & Sentiment (`stock.xueqiu.com`)

| Mode | Endpoint | Key Flags |
| :--- | :--- | :--- |
| `watchlist` | `GET /v5/stock/portfolio/list.json` + `/v5/stock/portfolio/stock/list.json` (+ batch quotes) | `--pid` (`-1` = all stocks), `--count`, `--no-quotes` |
| `quote` | `GET https://stock.xueqiu.com/v5/stock/quote.json` (or `batch/quote.json`) | Single ticker or comma-separated batch (`SH600519,00700,AAPL`) |
| `kline` | `GET https://stock.xueqiu.com/v5/stock/chart/kline.json` | `--period` (`day`/`week`/`month`/`60m`/`15m`/`5m`), `--adjust` (`before`/`after`/`normal`), `--count` |
| `hot-stocks` | `GET https://stock.xueqiu.com/v5/stock/hot_stock/list.json` | `--market` (`global`/`cn`/`hk`/`us`), `--count` |

### Fundamentals & F10 (`stock.xueqiu.com`)

| Mode | Endpoint | Key Flags |
| :--- | :--- | :--- |
| `financials` | `GET https://stock.xueqiu.com/v5/stock/finance/{cn\|hk\|us}/{statement}.json` | `--statement` (`indicator`/`income`/`balance`/`cash_flow`), `--report-type` (`all`/`Q1`/`Q2`/`Q3`/`Q4`), `--count`, `--market` (auto-inferred) |
| `f10` | `GET https://stock.xueqiu.com/v5/stock/f10/{cn\|hk\|us}/{company\|top_holders}.json` | `--section` (`company`/`top_holders`), `--market` (auto-inferred) |

### Social, Columns & Cubes (`xueqiu.com`)

| Mode | Endpoint | Key Flags |
| :--- | :--- | :--- |
| `post` | Page state (`window.SNOWMAN_STATUS` / DOM) + optional comments | `--include-comments`, `--count`, `--asc` |
| `stock-posts` | `GET /query/v1/symbol/search/status` | `--sort` (`time`/`reply`/`relevance`), `--source` (`all`/`user`/`news`/`notice`/`trans`), `--count`, `--pages` |
| `user-posts` | `GET /v4/statuses/user_timeline.json` | `--count`, `--pages` |
| `user-articles` | `GET /statuses/original/timeline.json` | `--count`, `--pages` |
| `post-comments` | `GET /service/statuses/comments.json` | `--count`, `--pages`, `--asc` |
| `search-posts` | `GET /statuses/search.json` | `--symbol` (optional), `--sort`, `--source`, `--count`, `--pages` |
| `cube-rebalancing` | `GET /cubes/rebalancing/history.json` | `--count`, `--pages` |

## Exit Codes (`xq.py render`)
- `0` — Success
- `1` — Usage / malformed JSON / CORS origin hint
- `2` — `login_required`: Chrome tab is not logged in to `https://xueqiu.com`
- `3` — `gated`: HTTP 400/403/429 or HTML WAF/verification page encountered
