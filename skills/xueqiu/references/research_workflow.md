# Investor Research Protocol

The agent reads and reasons directly in the current conversation. Research
requires no local files, database, Python helper, structured export, or saved
baseline. Use the skill's existing browser access rules and owned-tab cleanup.

## Discover and Select

- Trending is a discovery sample, not the research universe. For a debate request,
  choose an explicit proposition and seek substantive posts through visible
  keyword search, stock discussions, or relevant author follow-ups.
- Prefer specific mechanisms, evidence, corrections and falsifiable assertions.
  Low engagement is not a reason to discard a useful source; popularity is not
  credibility. Do not rank authors or infer their personal characteristics.
- Keep the mode's budget: a debate uses at most eight full posts, two searches,
  and two load-more steps across the run by default. Try distinct authors and an
  opposing query, but report a missing side rather than forcing balance.
- Do not expand a top-10 digest into topic research without a request. Do not
  collect tick data or quotes as a proxy for the value of the research.

## Extract Atomic Claims

Extract up to three material claims per post, fewer when one captures its value.
For each, retain the author, exact permalink, displayed publication time,
shared proposition, stance, assertion, reasoning, and stated assumptions,
catalysts, horizon and invalidation conditions in conversation context.

Use a common proposition, not a different title for each author. For example,
two authors can support and oppose "AI infrastructure spending can sustain
supplier profit growth" while using different horizons. Keep distinct claims
separate even when they share an author.

Do not fill unstated fields with the agent's inferred explanation. Keep proposed
tests and alternative explanations in the clearly labeled researcher synthesis.
Distinguish stages such as announcements, orders, deliveries, acceptance, revenue,
and cash collection. None automatically proves the next.

### Comment Sampling

Read up to three substantive comments in the displayed popular sort and three
in the recent sort, where available, deduplicating overlap. Prioritize corrections,
counterevidence and author replies. This is a ceiling on reading, not a quota
that permits scrolling indefinitely to find six useful comments.

Report sorts and actual sample counts, even if none were useful. Never interpret
"no captured objection" as consensus. Attribute each rebuttal to its commenter,
not to the post's author. If there is no exact comment link, use the parent thread
plus visible author/time and a short distinguishing paraphrase; never fabricate a
comment URL. Attribute an author response only when the UI identifies that reply
as the author's.

## Trace and Check Evidence

Distinguish these evidence kinds:

| Kind | Meaning |
| :--- | :--- |
| Primary document | The post refers to an original filing, statement, or document; not necessarily inspected |
| Firsthand report | The author claims direct observation; still self-reported and unverified |
| Secondary report | A report, repost, media story, screenshot, or third-party account |
| Opinion | Reasoning/assertion without an independently observed factual basis |

Group references demonstrably derived from the same underlying report/document.
Say "origin unknown" when lineage is unclear. Ten posts quoting one report are
not ten independent confirmations; different authors are not proof of
independence either. Preserve source links only when actually shown; do not
guess a missing URL.

**External verification is a separate stage, only when requested.** Review the
original source with an appropriate authorized browsing/research tool; never
export account data or use Xueqiu APIs. Stop at access gates on external sites
too. Inspect up to three primary documents by default, respecting the post-tab
limit and cleanup. Read them in-session without downloading research archives.

State whether evidence is unchecked, or whether an inspected primary source
supports, contradicts, or leaves the specific observation inconclusive. A check
needs the actual source URL, timezone-aware check time, section and narrow
finding. A Xueqiu repost or assertion alone cannot justify a checked label.

If a primary document is unavailable, leave the claim unchecked and explain the
limit. Checking a fact does not verify its predicted investment consequences.

## Synthesize

Produce [thesis cards or a debate brief](./output_templates.md) directly in the
conversation. Compare causal assumptions, definitions, horizons and evidence
quality before declaring a contradiction. Group shared sources and retain the
strongest observed objections. Do not count authors as votes, generate a universal
confidence score, imply representative sentiment, infer real holdings, or issue
automated buy/sell calls.

The verification queue should name the exact unresolved question, the primary
document to seek and the observation that would distinguish competing cases.
Industry/channel-check claims are research leads until verified.

## Stateless Evidence Handling

- Retain concise paraphrases, source links, capture times and limitations in
  conversation context before closing each temporary post tab.
- Preserve displayed publication times separately; do not force uncertain
  relative dates into a calendar timestamp. Disclose partial reads and the
  actual collection scope.
- Do not create local research files, JSON snapshots, databases, caches, or
  historical baselines. Do not use browser tools' save-to-file options.
- Do not require a CLI validator or renderer to produce thesis cards or debates.
  There is no stored-history comparison or cross-session tracking feature.
- Browser profiles and existing browser-choice settings support connection/login;
  they are not a research archive and remain unchanged.
