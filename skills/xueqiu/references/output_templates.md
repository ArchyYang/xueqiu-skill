# Output Templates for Xueqiu Research

Use these templates when synthesizing Xueqiu quotes, financials, posts, columns, comments, or cube rebalancing events into decision-ready research artifacts.

---

## Template 1: Full Ticker Research Brief (Quote + Financials + Bull/Bear)

```markdown
# <Ticker Name> (<SYMBOL>) — Xueqiu Research Brief

- **Window / Sample:** <N> posts analyzed (sorted by `<time|reply>`, min likes: `<k>`, captured <YYYY-MM-DD>)
- **Overall Sentiment Tilt:** <Bullish / Bearish / Divided / Cautious>
- **Signal Quality Note:** <Brief note on noise filtered out — e.g. copy-paste spam vs. fundamental threads>

## 0. Market & Valuation Snapshot *(include when `quote` / `financials` fetched)*
| Price | Change % | Market Cap | PE (TTM) | PB | Div Yield | 52W Range |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| <price> | <chg%> | <mcap> | <pe> | <pb> | <dy%> | <low–high> |

## 1. Key Catalysts & Themes Right Now
- **<Theme 1>:** <1–2 sentence summary> ([Author](<post_url>))
- **<Theme 2>:** <1–2 sentence summary> ([Author](<post_url>))

## 2. Bull Case (Core Arguments)
| Claim / Thesis | Evidence Cited in Thread | Source |
| :--- | :--- | :--- |
| <Argument 1> | <Numbers, channel checks, filings, valuation> | [Author](<url>) |

## 3. Bear Case & Key Risks
| Risk / Counter-Thesis | Evidence Cited in Thread | Source |
| :--- | :--- | :--- |
| <Risk 1> | <Margin pressure, capex, regulatory/cycle risk> | [Author](<url>) |

## 4. Highest-Signal Quotes & Comment Insights
- **<Author>** (<date>, <likes> likes): "<distilled insight>" — [Link](<url>)

## 5. Claims Requiring Independent Verification
- [ ] <Specific figure, guidance claim, or rumor that needs checking against official filings>
```

---

## Template 2: KOL / Investor Timeline Digest

```markdown
# Xueqiu KOL Digest — <Author Name> (`user_id: <id>`)

- **Period Covered:** <start_date> to <end_date>
- **Posts / Columns Reviewed:** <count>

## Executive Summary
- <3–5 crisp bullets capturing stance changes, portfolio themes, or macro views>

## Tickers & Sectors Mentioned
| Ticker / Topic | Stance | Key Reasoning | Link |
| :--- | :--- | :--- | :--- |
| <SH600519> | <Bullish / Watching / Trimmed> | <1-line rationale> | [Post](<url>) |

## Notable Posts & Columns
### <Title or Date>
- **Summary:** <core thesis>
- **Key Numbers / Frameworks:** <metrics or mental models used>
- **Link:** <url>
```

---

## Template 3: Single Post / Column Knowledge Card

```markdown
# <Post or Article Title>

- **Author:** <screen_name> (`<user_id>`)
- **Published:** <YYYY-MM-DD HH:MM CST>
- **Engagement:** <likes> likes · <replies> replies · <reposts> reposts
- **Source:** <url>

## One-Line Thesis
> <Single sentence capturing the author's core claim>

## Core Breakdown
1. **<Point 1>:** ...
2. **<Point 2>:** ...

## High-Signal Comment Counterpoints
- **<Commenter>** (<likes> likes): <Important rebuttal, nuance, or additional data from comments>

## Critical Evaluation & Verification Checklist
- **Strengths:** ...
- **Blind Spots / Biases:** ...
- **Facts to Verify:** ...
```

---

## Template 4: Cube (组合) Rebalancing & Commentary Log

```markdown
# Xueqiu Cube Rebalancing Log — <CUBE_SYMBOL>

- **Source:** https://xueqiu.com/P/<CUBE_SYMBOL>
- **Events Reviewed:** <N>

## Summary of Positioning Shifts
- **Added / Increased:** ...
- **Trimmed / Exited:** ...
- **Manager Commentary Themes:** ...

## Event-by-Event Breakdown
### <Date> (<Status>)
- **Manager Note:** <commentary or "(no note)">
- **Changes:** `<Stock> (<Symbol>): <prev>% → <target>% @ <price>`
```

---

## Template 5: Market Pulse & Trending Stocks (`hot-stocks` + Batch `quote`)

```markdown
# Xueqiu Market Pulse — <Market: Global / CN / HK / US> (<YYYY-MM-DD>)

## Top Trending Tickers
| Rank | Symbol | Name | Price | Change % | Heat | Sector / Catalyst |
| ---: | :--- | :--- | ---: | ---: | ---: | :--- |
| 1 | <SYM> | <Name> | <Price> | <Chg%> | <Heat> | <Brief catalyst from top posts> |

## Sector Concentration & Sentiment Themes
- **<Theme 1>:** ...
- **<Theme 2>:** ...
```
