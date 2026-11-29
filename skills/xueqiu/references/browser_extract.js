// browser_extract.js — Zero-setup Chrome session extractor for Xueqiu (雪球).
// Runs inside the user's already-logged-in https://xueqiu.com tab (via browser
// subagent / Chrome remote debugging, or Chrome DevTools Console).
//
// Supports full-Xueqiu workflows:
//   Social & Cubes:  post, stock-posts, user-posts, user-articles,
//                    post-comments, search-posts, cube-rebalancing
//   Market & Data:   quote, kline, hot-stocks
//   Fundamentals:    financials, f10
//
// Strict rule: Never solves or bypasses CAPTCHAs, verification gates, or login
// walls. If the tab is logged out or gated, it returns { ok: false, reason }.
//
// Output is directly consumable by:
//   python3 scripts/xq.py render <file_or_-> --format md

async function xqExtract(opts = {}) {
  const {
    mode = "post",
    symbol = "",
    userId = "",
    postId = "",
    cubeSymbol = "",
    query = "",
    sort = "time",
    source = "all",
    count = 20,
    pages = 1,
    asc = false,
    delayMs = 1200,
    includeComments = false,
    slim = true,
    // Market / fundamentals options
    period = "day",       // kline: day|week|month|quarter|year|60m|30m|15m|5m|1m
    adjust = "before",    // kline: before|after|normal
    market = "cn",        // financials/f10: cn|hk|us ; hot-stocks: global|cn|hk|us
    statement = "indicator", // financials: indicator|income|balance|cash_flow
    reportType = "all",   // financials: all|Q1|Q2|Q3|Q4
    section = "company",  // f10: company|top_holders
    pid = -1,             // watchlist: portfolio group id (-1 = all stocks)
    withQuotes = true,    // watchlist: enrich symbols with live batch quotes
  } = opts;

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function slimUser(u) {
    if (!u || typeof u !== "object") return undefined;
    return {
      id: u.id,
      screen_name: u.screen_name,
      followers_count: u.followers_count,
      verified_description: u.verified_description || "",
    };
  }

  function slimStatus(s, depth = 0) {
    if (!s || typeof s !== "object") return s;
    const out = {
      id: s.id,
      user_id: s.user_id,
      target: s.target,
      title: s.title,
      text: s.text || s.description || "",
      created_at: s.created_at,
      created_at_text: s.created_at_text,
      like_count: s.like_count,
      fav_count: s.fav_count,
      reply_count: s.reply_count,
      retweet_count: s.retweet_count,
      view_count: s.view_count,
      source: s.source,
      type: s.type,
      user: slimUser(s.user),
    };
    if (depth === 0 && s.retweeted_status && s.retweeted_status.id) {
      out.retweeted_status = slimStatus(s.retweeted_status, 1);
    }
    return out;
  }

  function slimComment(c, depth = 0) {
    if (!c || typeof c !== "object") return c;
    const out = {
      id: c.id,
      user_id: c.user_id,
      created_at: c.created_at,
      text: c.text,
      like_count: c.like_count,
      user: slimUser(c.user),
    };
    if (depth === 0 && c.reply_comment && c.reply_comment.id) {
      out.reply_comment = slimComment(c.reply_comment, 1);
    }
    return out;
  }

  function slimRebalancing(r) {
    if (!r || typeof r !== "object") return r;
    return {
      id: r.id,
      status: r.status,
      created_at: r.created_at,
      updated_at: r.updated_at,
      comment: r.comment,
      rebalancing_histories: (r.rebalancing_histories || []).map((h) => ({
        stock_name: h.stock_name,
        stock_symbol: h.stock_symbol,
        prev_weight_adjusted: h.prev_weight_adjusted,
        target_weight: h.target_weight,
        price: h.price,
      })),
    };
  }

  function maybeSlim(kind, data) {
    if (!slim) return data;
    if (kind === "post") return slimStatus(data);
    if (kind === "post_with_comments") {
      return {
        post: slimStatus(data.post),
        comments: (data.comments || []).map((c) => slimComment(c)),
      };
    }
    if (kind === "comments") return (data || []).map((c) => slimComment(c));
    if (kind === "rebalancing") return (data || []).map((r) => slimRebalancing(r));
    if (kind === "posts") return (data || []).map((s) => slimStatus(s));
    return data;
  }

  async function safeFetchJson(url) {
    let res;
    try {
      res = await fetch(url, { credentials: "include" });
    } catch (err) {
      return {
        ok: false,
        reason: "cors_or_network",
        origin: location.origin,
        error: String(err),
        hint: "Ensure the tab is on https://xueqiu.com (without 'www.') for stock.xueqiu.com endpoints.",
      };
    }
    const ct = (res.headers.get("content-type") || "").toLowerCase();
    const text = await res.text();
    if (res.status === 401) {
      return { ok: false, reason: "login_required", status: 401 };
    }
    if (res.status === 400 || res.status === 403 || res.status === 429) {
      return { ok: false, reason: "gated", status: res.status, preview: text.slice(0, 200) };
    }
    if (!ct.includes("json") && text.trim().startsWith("<")) {
      const lower = text.slice(0, 2000).toLowerCase();
      const gated = /captcha|verify|waf|滑动|验证|拦截/.test(lower);
      return { ok: false, reason: gated ? "gated" : "login_required", status: res.status };
    }
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      return { ok: false, reason: "invalid_json", status: res.status, preview: text.slice(0, 200) };
    }
    if (data && data.error_code && String(data.error_code) !== "0") {
      const desc = String(data.error_description || data.error || "");
      const isAuth =
        /登录|token/i.test(desc) ||
        ["400016", "400012", "20001", "20002"].includes(String(data.error_code));
      return {
        ok: false,
        reason: isAuth ? "login_required" : "gated",
        error_code: data.error_code,
        error_description: desc,
      };
    }
    return { ok: true, data };
  }

  function finish(kind, data) {
    const payload = { ok: true, _source: "xueqiu_browser_extract", kind, data: maybeSlim(kind, data) };
    if (typeof copy === "function") copy(JSON.stringify(payload, null, 2));
    return payload;
  }

  // --- Market & Fundamentals Modes (stock.xueqiu.com) ---

  if (mode === "watchlist") {
    const groupsRes = await safeFetchJson(
      "https://stock.xueqiu.com/v5/stock/portfolio/list.json?system=true"
    );
    const listRes = await safeFetchJson(
      `https://stock.xueqiu.com/v5/stock/portfolio/stock/list.json?size=${encodeURIComponent(count || 1000)}&category=1&pid=${encodeURIComponent(pid)}`
    );
    if (!listRes.ok) return listRes;
    const rawStocks = (listRes.data.data && listRes.data.data.stocks) || [];
    const groups = groupsRes.ok ? ((groupsRes.data.data && groupsRes.data.data.stocks) || []) : [];

    const quoteMap = {};
    if (withQuotes && rawStocks.length) {
      const syms = rawStocks.map((s) => s.symbol).filter(Boolean).slice(0, 100);
      for (let i = 0; i < syms.length; i += 50) {
        const chunk = syms.slice(i, i + 50).join(",");
        const qRes = await safeFetchJson(
          `https://stock.xueqiu.com/v5/stock/batch/quote.json?symbol=${encodeURIComponent(chunk)}&extend=detail`
        );
        if (qRes.ok) {
          const qItems = (qRes.data.data && qRes.data.data.items) || [];
          for (const qi of qItems) {
            const q = qi.quote || qi;
            if (q && q.symbol) quoteMap[q.symbol] = q;
          }
        }
        if (i + 50 < syms.length) await sleep(500);
      }
    }

    const stocks = rawStocks.map((s) => {
      const q = quoteMap[s.symbol] || {};
      return {
        symbol: s.symbol,
        name: s.name || q.name || "",
        remark: s.remark || "",
        exchange: s.exchange || "",
        created: s.created || 0,
        current: q.current ?? s.current ?? null,
        percent: q.percent ?? s.percent ?? null,
        market_capital: q.market_capital ?? null,
        pe_ttm: q.pe_ttm ?? null,
        pb: q.pb ?? null,
        dividend_yield: q.dividend_yield ?? null,
      };
    });

    return finish("watchlist", {
      pid,
      groups: groups.map((g) => ({ id: g.id, name: g.name, category: g.category })),
      stocks,
    });
  }

  if (mode === "quote") {
    const isBatch = symbol.includes(",");
    const url = isBatch
      ? `https://stock.xueqiu.com/v5/stock/batch/quote.json?symbol=${encodeURIComponent(symbol)}&extend=detail`
      : `https://stock.xueqiu.com/v5/stock/quote.json?symbol=${encodeURIComponent(symbol)}&extend=detail`;
    const r = await safeFetchJson(url);
    if (!r.ok) return r;
    const d = r.data.data || r.data;
    const items = isBatch ? (d.items || []) : [d];
    return finish("quotes", items);
  }

  if (mode === "kline") {
    const begin = Date.now();
    const url =
      `https://stock.xueqiu.com/v5/stock/chart/kline.json` +
      `?symbol=${encodeURIComponent(symbol)}&begin=${begin}` +
      `&period=${encodeURIComponent(period)}&type=${encodeURIComponent(adjust)}` +
      `&count=${-Math.abs(Number(count) || 30)}&indicator=kline,pe,pb,ps`;
    const r = await safeFetchJson(url);
    if (!r.ok) return r;
    return finish("kline", r.data.data || r.data);
  }

  if (mode === "hot-stocks") {
    const typeMap = { global: 10, us: 11, cn: 12, hk: 13 };
    const t = typeMap[String(market).toLowerCase()] || 10;
    const url = `https://stock.xueqiu.com/v5/stock/hot_stock/list.json?size=${encodeURIComponent(count)}&type=${t}&_type=${t}`;
    const r = await safeFetchJson(url);
    if (!r.ok) return r;
    const d = r.data.data || r.data;
    return finish("hot_stocks", d.items || d.list || []);
  }

  if (mode === "financials") {
    const mkt = String(market || "cn").toLowerCase();
    const stmt = String(statement || "indicator").toLowerCase();
    const url =
      `https://stock.xueqiu.com/v5/stock/finance/${encodeURIComponent(mkt)}/${encodeURIComponent(stmt)}.json` +
      `?symbol=${encodeURIComponent(symbol)}&type=${encodeURIComponent(reportType)}&is_detail=true&count=${encodeURIComponent(count)}`;
    const r = await safeFetchJson(url);
    if (!r.ok) return r;
    return finish("financials", {
      symbol,
      market: mkt,
      statement: stmt,
      data: r.data.data || r.data,
    });
  }

  if (mode === "f10") {
    const mkt = String(market || "cn").toLowerCase();
    const sec = String(section || "company").toLowerCase();
    const url =
      sec === "top_holders"
        ? `https://stock.xueqiu.com/v5/stock/f10/${encodeURIComponent(mkt)}/top_holders.json?symbol=${encodeURIComponent(symbol)}&circula=0`
        : `https://stock.xueqiu.com/v5/stock/f10/${encodeURIComponent(mkt)}/company.json?symbol=${encodeURIComponent(symbol)}`;
    const r = await safeFetchJson(url);
    if (!r.ok) return r;
    return finish("f10", {
      symbol,
      market: mkt,
      section: sec,
      data: r.data.data || r.data,
    });
  }

  // --- Social & Cube Modes (xueqiu.com) ---

  if (mode === "post") {
    let status = window.SNOWMAN_STATUS || window.__INITIAL_STATE__?.status || null;
    if (!status || !status.id) {
      const title = document.querySelector("h1.article__bd__title, .article__bd__title")?.innerText?.trim() || "";
      const author = document.querySelector(".article__author .name, .avatar__name")?.innerText?.trim() || "";
      const bodyEl = document.querySelector(".article__bd__detail, .status-content");
      status = {
        id: postId || location.pathname.split("/").filter(Boolean).pop() || "",
        target: location.pathname,
        title,
        text: bodyEl ? bodyEl.innerHTML : "",
        user: { screen_name: author },
      };
    }
    let comments = [];
    if (includeComments && status.id) {
      const cRes = await safeFetchJson(
        `/service/statuses/comments.json?id=${encodeURIComponent(status.id)}&count=${count}&page=1&asc=${asc}&reply=true&split=true`
      );
      if (cRes.ok) {
        comments = cRes.data.comments || cRes.data.list || [];
      }
    }
    const kind = includeComments ? "post_with_comments" : "post";
    const rawData = includeComments ? { post: status, comments } : status;
    return finish(kind, rawData);
  }

  const maxPages = Math.max(1, Math.min(Number(pages) || 1, 5));
  const collected = [];
  let kind = "posts";

  for (let page = 1; page <= maxPages; page++) {
    let url = "";
    if (mode === "stock-posts") {
      url = `/query/v1/symbol/search/status?symbol=${encodeURIComponent(symbol)}&count=${count}&page=${page}&sort=${encodeURIComponent(sort)}&source=${encodeURIComponent(source)}&comment=0&hl=0`;
      kind = "posts";
    } else if (mode === "user-posts") {
      url = `/v4/statuses/user_timeline.json?user_id=${encodeURIComponent(userId)}&page=${page}&count=${count}`;
      kind = "posts";
    } else if (mode === "user-articles") {
      url = `/statuses/original/timeline.json?user_id=${encodeURIComponent(userId)}&page=${page}&count=${count}`;
      kind = "posts";
    } else if (mode === "post-comments") {
      url = `/service/statuses/comments.json?id=${encodeURIComponent(postId)}&count=${count}&page=${page}&asc=${asc}&reply=true&split=true`;
      kind = "comments";
    } else if (mode === "search-posts") {
      const symPart = symbol ? `&symbol=${encodeURIComponent(symbol)}` : "";
      url = `/statuses/search.json?q=${encodeURIComponent(query)}${symPart}&count=${count}&page=${page}&sort=${encodeURIComponent(sort)}&source=${encodeURIComponent(source)}`;
      kind = "posts";
    } else if (mode === "cube-rebalancing") {
      url = `/cubes/rebalancing/history.json?cube_symbol=${encodeURIComponent(cubeSymbol)}&count=${count}&page=${page}`;
      kind = "rebalancing";
    } else {
      return { ok: false, reason: "unknown_mode", mode };
    }

    const r = await safeFetchJson(url);
    if (!r.ok) return r;

    const batch = r.data.comments || r.data.statuses || r.data.list || [];
    if (!batch.length) break;
    collected.push(...batch);
    if (page < maxPages) await sleep(delayMs);
  }

  return finish(kind, collected);
}

// Examples:
// await xqExtract({ mode: "quote", symbol: "SH600519" });
// await xqExtract({ mode: "kline", symbol: "SH600519", period: "day", count: 30 });
// await xqExtract({ mode: "hot-stocks", market: "cn", count: 20 });
// await xqExtract({ mode: "financials", symbol: "SH600519", market: "cn", statement: "indicator", count: 8 });
// await xqExtract({ mode: "f10", symbol: "SH600519", market: "cn", section: "company" });
// await xqExtract({ mode: "stock-posts", symbol: "SH600519", sort: "reply", pages: 2 });
