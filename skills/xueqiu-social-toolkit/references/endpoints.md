# Xueqiu Social Endpoints & Symbol Reference

Xueqiu (雪球) does not offer an official public developer API for individuals, and its social endpoints on `xueqiu.com` sit behind Aliyun WAF (`acw_tc`), which blocks plain HTTP clients even with copied cookies. All endpoints below are called **same-origin inside the user's already-logged-in Chrome tab** via `references/browser_extract.js`.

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

## Same-Origin Endpoints Used by `browser_extract.js`

| `build-js` Mode | Same-Origin Endpoint | Key Parameters |
| :--- | :--- | :--- |
| `post` | Page state (`window.SNOWMAN_STATUS` / DOM) + optional `/service/statuses/comments.json` | `postId`, `includeComments`, `count`, `asc` |
| `stock-posts` | `GET /query/v1/symbol/search/status` | `symbol`, `count`, `page`, `sort` (`time`/`reply`/`relevance`), `source` (`all`/`user`/`news`/`notice`/`trans`), `comment=0`, `hl=0` |
| `user-posts` | `GET /v4/statuses/user_timeline.json` | `user_id`, `page`, `count` |
| `user-articles` | `GET /statuses/original/timeline.json` | `user_id`, `page`, `count` |
| `post-comments` | `GET /service/statuses/comments.json` | `id`, `count`, `page`, `asc`, `reply=true`, `split=true` |
| `search-posts` | `GET /statuses/search.json` | `q`, `symbol` (optional), `count`, `page`, `sort`, `source` |
| `cube-rebalancing` | `GET /cubes/rebalancing/history.json` | `cube_symbol`, `count`, `page` |

## Error Handling & Exit Codes (`xq.py render`)

When `browser_extract.js` encounters a login wall or verification gate, it returns `{ "ok": false, "reason": ... }` immediately without retrying or bypassing. Passing that JSON to `xq.py render` produces deterministic exit codes:

- `0` — Success
- `1` — Usage / malformed JSON error
- `2` — `login_required`: Chrome tab is not logged in to `https://xueqiu.com`
- `3` — `gated`: HTTP 400/403/429 or HTML WAF/verification page encountered; stop and cool down
