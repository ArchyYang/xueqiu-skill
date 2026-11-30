# Evidence-First Research Outputs

Use only observed fields. Paraphrase rather than copying long passages. Every
community assertion needs a post/thread citation; every external check needs
its own source. Agent interpretations and proposed tests must be labeled as
such, never attributed to the author. Quotes, tick data, performance rankings,
and blanket sentiment scores are not default outputs.
Generate these briefs directly in the conversation, without a local renderer,
structured export, or stored research history.

## 1. Thesis Card

```markdown
## <Shared proposition>
Source: [Author](<post URL>) | Published: <as displayed>
Captured: <ISO timestamp with timezone>
Coverage: <full/partial post; comment sort, counts and limitations>

**Author's position:** <supports / opposes / conditional / unclear>
**Claim and reasoning:** <concise paraphrase of claim and causal mechanism>
**Stated assumptions / catalysts:** <observed, or not stated>
**Horizon / invalidation:** <observed, or not stated>

| Evidence cited | Kind / underlying origin | Check status |
| :--- | :--- | :--- |
| <specific observation + link when exposed> | <self-reported / secondary / primary / opinion; shared or unknown origin> | <not checked, or checked source + time + narrow finding> |

**Strongest captured objection:** <counterargument> - [Commenter](<thread>)
<Visible comment locator, sort/time; author response or none observed>

**Researcher's assessment:** <what follows, what does not, alternative explanation>
**Next check:** <exact question, document/source to find, what would distinguish the cases>
```

## 2. Topic Debate Brief

```markdown
# <Topic> - Debate Brief
Scope: <capture time; routes/queries; sort; visible publication window;
posts/authors/comments sampled; incomplete or inaccessible material>

**Proposition under debate:** <one explicit testable proposition>

| Position | Claim / mechanism | Horizon | Evidence / origin | Source |
| :--- | :--- | :--- | :--- | :--- |
| Supporting | ... | ... | ... | [Author](<post>) |
| Opposing | ... | ... | ... | [Author](<post>) |
| Conditional / unclear | ... | ... | ... | [Author](<post>) |

**Real disagreements:** <same proposition/horizon, different assumptions or evidence>
**Apparent disagreements:** <different horizons, definitions or stages in a causal chain>
**Source overlap:** <which claims reuse one report; which origins are unknown>
**Strongest rebuttals / unresolved replies:** <thread citations>
**Researcher's synthesis:** <what the evidence supports; no forced winner>

| Unresolved question | Primary source to seek | Discriminating observation |
| :--- | :--- | :--- |
| ... | ... | ... |
```

If a side is absent, say "not observed in this sample"; do not manufacture balance.
The agent groups the evidence and adds the interpretive synthesis in-session.

## 3. Trending Research Digest

```markdown
# Xueqiu Trending Research Digest
Scope: first <N> unique posts displayed in homepage 热门 at <capture time>.
Not a fixed global ranking or a representative market sentiment sample.

| Feed order | Author / source | Main claim | Research value / uncertainty |
| :--- | :--- | :--- | :--- |
| 1 | [Author](<post>) | ... | <specific lead, rebuttal, or unsupported assertion> |

**Key disagreements:** <linked claims, not bullish/bearish vote counts>
**Best research leads:** <specific evidence to verify; no automatic deeper crawl>
**Coverage limits:** <feed changes, truncation, comment sampling>
```

For "top ten, analyze only one," keep the ten linked summaries, then append one
selected post's thesis card. Omit the cross-post disagreements and research-leads
sections; sample comments only for that selected post.

## 4. Author Reasoning / Cube Decision Case Study

```markdown
# <Author or Cube> - Decision Reasoning
Scope: <observed period, events/posts, capture time>

| Date / source | Stated thesis or decision | Stated trigger / rationale | Follow-up evidence |
| :--- | :--- | :--- | :--- |
| [Source](<url>) | ... | ... | <observed or unavailable> |

**Stated rationale:** <supported by posts/events read during this session>
**Transferable decision rule:** <researcher's interpretation, not author advice>
**Limitations:** <self-disclosure / model portfolio, not proof of real execution,
actual holdings, realized returns, or predictive skill>
```

For an explicitly requested quote or financial table, preserve its displayed
timestamp, units, and source separately. Do not silently add it to these briefs.
