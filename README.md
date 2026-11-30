# Xueqiu Skill (雪球)

**Discover what investors are discussing, examine their reasoning, and challenge
it with the strongest comments — through a real browser.**

An agent skill for **Chrome `/browser` and Firefox MCP**. Built around what makes
Xueqiu distinctive: investor theses, industry observations, author replies, and
disagreements that lead to better research questions. Not another stock-price feed.

## See It in Action

> Pull the first 10 posts from the homepage 热门 feed. Summarize all ten,
> then deeply analyze just one using its comments and author replies.
> Close the temporary tabs when done.

https://github.com/user-attachments/assets/71fd8a38-ce0c-4359-b9d5-7e8d8d946a81

*10-second edit of a real Firefox session: new-tab opening sequences, followed
by the resulting ten-post digest and single-post analysis. Waiting and reading
time are cut; this is not a ten-second runtime claim.*

The full workflow:

1. **Discover ten posts.** Capture the first ten unique posts displayed in
   homepage **热门**, preserving feed order and exact source links.
2. **Read without tab clutter.** Open one post, read its full body, close its
   temporary tab, and return to the same feed. Preserve your existing tabs.
3. **Go deep on one.** Compare the selected author's claims with substantive
   comments and replies. Separate evidence, assumptions, and unanswered questions.
4. **Return a cited brief.** Ten concise summaries, one focused analysis, and
   concrete facts to verify — directly in the conversation.

“Top ten” means the feed shown at capture time, not an official fixed ranking.

## What You Can Ask

| Ask | Get |
| :--- | :--- |
| “Summarize the top 10 trending posts; analyze only one in depth.” | A linked discovery digest plus one claim/comment deep dive |
| “Extract the thesis and strongest objections from this post: `<URL>`.” | Claims, assumptions, catalysts, counterarguments, and verification questions |
| “Compare the arguments about domestic AI packaging demand.” | Supporting, opposing, and conditional cases; shared sources and real disagreements |
| “Summarize this author's investment reasoning.” | A bounded sample of stated theses and decision rationales |
| “Explain the reasoning behind this Cube's adjustments.” | Disclosed decisions and commentary, without assuming real trades or holdings |

For example, the demo's deep dive turns a bullish company thesis into three
specific questions: **where profits come from, when growth materializes, and
whether the price already reflects it**. Comments add competing explanations,
not just a bullish/bearish vote count.

## How It Works

- **Your browser choice.** Reuse your explicit or saved choice; otherwise ask
  once between Chrome and Firefox. Never silently switch browsers.
- **Visible UI only.** Navigate, click, scroll, and read displayed content.
  No token/cookie extraction, API requests, hidden state, or injected JavaScript —
  including `fetch()` inside a browser.
- **Evidence before conclusions.** Cite posts and comment threads, distinguish
  community claims from verified facts, and avoid counting reposts as independent
  confirmation. External primary-source checks happen only when requested.
- **Stateless research.** No local research files, snapshots, database, or Python
  dependency for the research workflow. Browser login profiles and preferences
  are separate; an explicitly requested demo recording is optional.

Xueqiu's anti-bot protection makes copied credentials plus HTTP requests an
unsupported, unreliable route. This skill does not bypass it: **login or
verification pauses automation** until you resolve the gate manually. Missing
content and cleanup failures are reported, not silently replaced or hidden.

## Get Started

Install the skill:

```bash
npx skills add ArchyYang/xueqiu-skill
```

Then ask your agent:

> 用 Firefox 获取雪球首页热门前 10 篇，按顺序列出作者、链接和简要内容，
> 只选其中 1 篇深入分析正文与评论，完成后关闭临时标签页。

### Firefox MCP

Requires Firefox and Node.js 20.19+. Use a dedicated persistent profile so the
agent does not attach to your everyday Firefox. Sign in manually when prompted.

For Copilot CLI on macOS/Linux:

```bash
copilot mcp add xueqiu-firefox --timeout 60000 -- \
  npx -y @mozilla/firefox-mcp@0.11.1 \
  --profilePath "$HOME/.firefox-mcp/xueqiu" \
  --tools pages snapshot input screenshot
```

Other MCP hosts can register the same server command and arguments. Use an
absolute profile path in Windows or JSON configuration. Preserve existing
configuration, reconnect after changes, and use only one client per profile.
Do not enable `script`, `network`, or privileged tools.

For an explicitly requested recording, Firefox 154+ supports adding `screencast`
to the tool list. It records an individual page viewport, not the desktop or
every tab automatically; stop recordings before closing their tabs.

### Chrome `/browser`

Use your host's Chrome `/browser` bridge and follow its connection instructions.
The same UI-only research and tab-cleanup workflow applies. Not every agent host
provides `/browser`; the skill checks availability rather than assuming it exists.

Detailed behavior: [skill runbook](skills/xueqiu/SKILL.md) ·
[research protocol](skills/xueqiu/references/research_workflow.md) ·
[output templates](skills/xueqiu/references/output_templates.md).

## Responsible Use

Use your own account for personal research. Keep collection bounded, respect
Xueqiu's terms and authors' copyrights, and never bypass access gates.
Community claims and demo content are not verified investment advice.
Not affiliated with Xueqiu.

## License

[MIT](LICENSE)
