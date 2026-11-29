#!/usr/bin/env python3
"""
xq.py — Zero-dependency, 100% offline/sandbox-safe companion CLI for the
Xueqiu Social Toolkit skill.

Xueqiu (雪球) protects its social endpoints (xueqiu.com/query/v1/...,
xueqiu.com/v4/statuses/...) behind Aliyun WAF, which rejects raw HTTP clients
even with copied cookies. This CLI pairs with the user's already-logged-in
Chrome browser session (via the agent's browser subagent or Chrome DevTools
Console):

  1. `parse-url` — Normalize any Xueqiu URL, ticker, user ID, post ID, or Cube.
  2. `build-js`  — Generate a ready-to-run JS snippet (`xqExtract`) + target URL.
  3. `render`    — Filter, deduplicate, and render captured JSON to Markdown/JSON.
                   (Alias: `import-json`)

Exit codes:
  0  Success
  1  Usage / parsing error
  2  Browser session not logged in (`reason: login_required`)
  3  Rate-limited / WAF verification gate (`reason: gated`)
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
BROWSER_EXTRACT_JS = SCRIPT_DIR.parent / "references" / "browser_extract.js"

CST = timezone(timedelta(hours=8))

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_AUTH = 2
EXIT_GATE = 3


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class XqError(Exception):
    exit_code = EXIT_ERROR


class AuthError(XqError):
    exit_code = EXIT_AUTH


class GateError(XqError):
    exit_code = EXIT_GATE


# ---------------------------------------------------------------------------
# URL & Identifier Parsing
# ---------------------------------------------------------------------------

def parse_xueqiu_url(value: str) -> dict[str, Any]:
    """Parse a Xueqiu URL or raw identifier into structured components."""
    raw = value.strip()
    result: dict[str, Any] = {
        "raw": raw,
        "kind": "unknown",
        "symbol": None,
        "user_id": None,
        "post_id": None,
        "cube_symbol": None,
        "page_url": "https://xueqiu.com/",
    }

    if re.match(r"^https?://", raw, re.IGNORECASE):
        parsed = urllib.parse.urlparse(raw)
        path = parsed.path.strip("/")
        parts = [p for p in path.split("/") if p]

        # https://xueqiu.com/S/SH600519
        if len(parts) >= 2 and parts[0].upper() == "S":
            sym = normalize_symbol(parts[1])
            result["kind"] = "stock"
            result["symbol"] = sym
            result["page_url"] = f"https://xueqiu.com/S/{sym}"
            return result

        # https://xueqiu.com/P/ZH123456
        if len(parts) >= 2 and parts[0].upper() == "P":
            csym = parts[1].upper()
            result["kind"] = "cube"
            result["cube_symbol"] = csym
            result["page_url"] = f"https://xueqiu.com/P/{csym}"
            return result

        # https://xueqiu.com/u/1234567890
        if len(parts) >= 2 and parts[0].lower() == "u" and parts[1].isdigit():
            result["kind"] = "user"
            result["user_id"] = parts[1]
            result["page_url"] = f"https://xueqiu.com/u/{parts[1]}"
            return result

        # https://xueqiu.com/1234567890/298765432
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            result["kind"] = "post"
            result["user_id"] = parts[0]
            result["post_id"] = parts[1]
            result["page_url"] = f"https://xueqiu.com/{parts[0]}/{parts[1]}"
            return result

        # https://xueqiu.com/1234567890
        if len(parts) == 1 and parts[0].isdigit():
            result["kind"] = "user"
            result["user_id"] = parts[0]
            result["page_url"] = f"https://xueqiu.com/u/{parts[0]}"
            return result

        result["page_url"] = raw
        return result

    # Bare cube symbol (ZH...)
    if re.match(r"^ZH\d+$", raw, re.IGNORECASE):
        csym = raw.upper()
        result["kind"] = "cube"
        result["cube_symbol"] = csym
        result["page_url"] = f"https://xueqiu.com/P/{csym}"
        return result

    # Bare prefixed stock symbol, 6-digit China code, or HK/US ticker
    if (
        re.match(r"^(SH|SZ|BJ)\d{6}$", raw, re.IGNORECASE)
        or re.match(r"^\d{6}(\.(SH|SZ|BJ))?$", raw, re.IGNORECASE)
        or re.match(r"^\d{1,5}\.HK$", raw, re.IGNORECASE)
        or re.match(r"^[A-Za-z]{1,5}(\.[A-Za-z])?$", raw)
    ):
        sym = normalize_symbol(raw)
        result["kind"] = "stock"
        result["symbol"] = sym
        result["page_url"] = f"https://xueqiu.com/S/{sym}"
        return result

    # Bare 5-digit HK ticker (e.g. 00700)
    if re.match(r"^\d{5}$", raw):
        result["kind"] = "stock"
        result["symbol"] = raw
        result["page_url"] = f"https://xueqiu.com/S/{raw}"
        return result

    return result


def normalize_symbol(value: str) -> str:
    """Normalize a stock ticker or Xueqiu stock URL to Xueqiu symbol format."""
    raw = value.strip()
    if re.match(r"^https?://", raw, re.IGNORECASE):
        parsed = parse_xueqiu_url(raw)
        if parsed["symbol"]:
            return parsed["symbol"]
        raise XqError(f"Could not extract stock symbol from URL: {raw}")

    sym = raw.upper().lstrip("$")
    m = re.match(r"^(\d{6})\.(SH|SZ|BJ)$", sym)
    if m:
        return f"{m.group(2)}{m.group(1)}"

    if re.match(r"^(SH|SZ|BJ)\d{6}$", sym):
        return sym

    if re.match(r"^\d{6}$", sym):
        if sym.startswith(("6", "5", "9")):
            return f"SH{sym}"
        if sym.startswith(("0", "3", "1", "2")):
            return f"SZ{sym}"
        if sym.startswith(("4", "8")):
            return f"BJ{sym}"

    m_hk = re.match(r"^(\d{1,5})\.HK$", sym)
    if m_hk:
        return m_hk.group(1).zfill(5)

    return sym


def normalize_user_id(value: str) -> str:
    raw = value.strip()
    if raw.isdigit():
        return raw
    parsed = parse_xueqiu_url(raw)
    if parsed["user_id"]:
        return parsed["user_id"]
    raise XqError(f"Could not extract numeric user_id from: {raw}")


def normalize_post_id(value: str) -> str:
    raw = value.strip()
    if raw.isdigit():
        return raw
    parsed = parse_xueqiu_url(raw)
    if parsed["post_id"]:
        return parsed["post_id"]
    raise XqError(f"Could not extract numeric post_id from: {raw}")


def normalize_cube_symbol(value: str) -> str:
    raw = value.strip()
    if re.match(r"^https?://", raw, re.IGNORECASE):
        parsed = parse_xueqiu_url(raw)
        if parsed["cube_symbol"]:
            return parsed["cube_symbol"]
        raise XqError(f"Could not extract cube symbol from URL: {raw}")
    sym = raw.upper()
    if not re.match(r"^ZH\d+$", sym):
        raise XqError(f"Expected cube symbol like ZH123456, got: {raw}")
    return sym


# ---------------------------------------------------------------------------
# HTML -> Clean Markdown / Text Converter
# ---------------------------------------------------------------------------

class _XueqiuHTMLConverter(HTMLParser):
    """Lightweight stdlib HTML-to-Markdown converter tailored for Xueqiu posts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0
        self._link_href: str | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in ("script", "style"):
            self._skip_depth += 1
            return
        if self._skip_depth:
            return

        attr_map = dict(attrs)
        if tag == "br":
            self._emit("\n")
        elif tag in ("p", "div", "section", "h1", "h2", "h3", "h4"):
            if self.parts and not self.parts[-1].endswith("\n"):
                self._emit("\n")
            if tag in ("h1", "h2", "h3", "h4"):
                level = int(tag[1])
                self._emit("#" * min(level + 2, 6) + " ")
        elif tag == "li":
            self._emit("\n- ")
        elif tag == "blockquote":
            self._emit("\n> ")
        elif tag == "a":
            href = (attr_map.get("href") or "").strip()
            if href and not href.startswith("javascript:"):
                if href.startswith("/"):
                    href = "https://xueqiu.com" + href
                self._link_href = href
                self._link_text = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in ("script", "style") and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return

        if tag == "a" and self._link_href is not None:
            text = "".join(self._link_text).strip()
            href = self._link_href
            self._link_href = None
            self._link_text = []
            if text.startswith("$") and text.endswith("$"):
                self._emit(text)
            elif text and text != href and "xueqiu.com/S/" not in href:
                self._emit(f"[{text}]({href})")
            else:
                self._emit(text or href)
        elif tag in ("p", "div", "section", "h1", "h2", "h3", "h4", "blockquote"):
            self._emit("\n\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._link_href is not None:
            self._link_text.append(data)
        else:
            self._emit(data)

    def _emit(self, text: str) -> None:
        self.parts.append(text)

    def get_text(self) -> str:
        raw = html.unescape("".join(self.parts))
        lines = [line.rstrip() for line in raw.splitlines()]
        cleaned = "\n".join(lines)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()


def html_to_markdown(raw_html: str | None) -> str:
    if not raw_html:
        return ""
    conv = _XueqiuHTMLConverter()
    conv.feed(raw_html)
    conv.close()
    return conv.get_text()


def format_timestamp(ms_or_sec: int | float | None) -> str:
    if not ms_or_sec:
        return ""
    ts = float(ms_or_sec)
    if ts > 1e12:
        ts /= 1000.0
    dt = datetime.fromtimestamp(ts, tz=CST)
    return dt.strftime("%Y-%m-%d %H:%M CST")


def parse_since_ms(since_str: str | None) -> int | None:
    if not since_str:
        return None
    try:
        dt = datetime.strptime(since_str.strip(), "%Y-%m-%d").replace(tzinfo=CST)
        return int(dt.timestamp() * 1000)
    except ValueError as exc:
        raise XqError(f"Invalid --since date '{since_str}'; expected YYYY-MM-DD.") from exc


# ---------------------------------------------------------------------------
# Browser Snippet Builder (`build-js`)
# ---------------------------------------------------------------------------

def build_extract_spec(args: argparse.Namespace) -> dict[str, Any]:
    """Build target page_url + xqExtract options dict for a given CLI mode."""
    mode = args.mode
    opts: dict[str, Any] = {
        "mode": mode,
        "count": args.count,
        "pages": args.pages,
        "delayMs": args.delay_ms,
    }
    page_url = "https://xueqiu.com/"

    if mode == "post":
        if args.target:
            parsed = parse_xueqiu_url(args.target)
            if parsed["post_id"]:
                opts["postId"] = parsed["post_id"]
                page_url = parsed["page_url"]
            elif args.target.strip().isdigit():
                opts["postId"] = args.target.strip()
        opts["includeComments"] = bool(args.include_comments)
        opts["asc"] = bool(args.asc)

    elif mode == "stock-posts":
        if not args.target:
            raise XqError("stock-posts requires a target ticker or /S/... URL")
        sym = normalize_symbol(args.target)
        opts["symbol"] = sym
        opts["sort"] = args.sort
        opts["source"] = args.source
        page_url = f"https://xueqiu.com/S/{sym}"

    elif mode in ("user-posts", "user-articles"):
        if not args.target:
            raise XqError(f"{mode} requires a numeric user_id or /u/... URL")
        uid = normalize_user_id(args.target)
        opts["userId"] = uid
        page_url = f"https://xueqiu.com/u/{uid}"

    elif mode == "post-comments":
        if not args.target:
            raise XqError("post-comments requires a post_id or /<uid>/<post_id> URL")
        pid = normalize_post_id(args.target)
        opts["postId"] = pid
        opts["asc"] = bool(args.asc)
        parsed = parse_xueqiu_url(args.target)
        if parsed["kind"] == "post":
            page_url = parsed["page_url"]

    elif mode == "search-posts":
        if not args.target:
            raise XqError("search-posts requires a keyword query")
        opts["query"] = args.target
        opts["sort"] = args.sort
        opts["source"] = args.source
        if args.symbol:
            sym = normalize_symbol(args.symbol)
            opts["symbol"] = sym
            page_url = f"https://xueqiu.com/S/{sym}"

    elif mode == "cube-rebalancing":
        if not args.target:
            raise XqError("cube-rebalancing requires a cube symbol (ZH...) or /P/ZH... URL")
        csym = normalize_cube_symbol(args.target)
        opts["cubeSymbol"] = csym
        page_url = f"https://xueqiu.com/P/{csym}"

    else:
        raise XqError(f"Unsupported mode: {mode}")

    helper_src = BROWSER_EXTRACT_JS.read_text(encoding="utf-8")
    opts_json = json.dumps(opts, ensure_ascii=False)
    script = f"(async () => {{\n{helper_src}\nreturn await xqExtract({opts_json});\n}})();"
    return {"mode": mode, "page_url": page_url, "opts": opts, "script": script}


# ---------------------------------------------------------------------------
# Payload Normalizers & Filters
# ---------------------------------------------------------------------------

def normalize_status(item: dict[str, Any]) -> dict[str, Any]:
    user = item.get("user") or {}
    user_id = str(item.get("user_id") or user.get("id") or "")
    post_id = str(item.get("id") or "")
    target = item.get("target") or ""
    if target.startswith("/"):
        url = f"https://xueqiu.com{target}"
    elif user_id and post_id:
        url = f"https://xueqiu.com/{user_id}/{post_id}"
    else:
        url = ""

    raw_body = item.get("text") or item.get("description") or ""
    body_md = html_to_markdown(raw_body)
    title = html_to_markdown(item.get("title") or "").strip()

    quoted_raw = item.get("retweeted_status")
    quoted = normalize_status(quoted_raw) if isinstance(quoted_raw, dict) and quoted_raw.get("id") else None

    created_ms = item.get("created_at") or 0
    created_str = format_timestamp(created_ms) or str(item.get("created_at_text") or "")

    return {
        "id": post_id,
        "url": url,
        "author": user.get("screen_name") or item.get("screen_name") or f"user:{user_id}",
        "user_id": user_id,
        "created_at_ms": created_ms,
        "created_at": created_str,
        "title": title,
        "text": body_md,
        "likes": int(item.get("like_count") or item.get("fav_count") or 0),
        "replies": int(item.get("reply_count") or 0),
        "reposts": int(item.get("retweet_count") or 0),
        "views": int(item.get("view_count") or 0),
        "source": item.get("source") or "",
        "is_article": bool(title) or item.get("type") in ("article", 2),
        "quoted_post": quoted,
    }


def normalize_comment(item: dict[str, Any]) -> dict[str, Any]:
    user = item.get("user") or {}
    reply_raw = item.get("reply_comment")
    reply_to = None
    if isinstance(reply_raw, dict) and reply_raw.get("id"):
        reply_user = reply_raw.get("user") or {}
        reply_to = {
            "id": str(reply_raw.get("id")),
            "author": reply_user.get("screen_name") or "",
            "text": html_to_markdown(reply_raw.get("text") or "")[:200],
        }
    return {
        "id": str(item.get("id") or ""),
        "author": user.get("screen_name") or "",
        "user_id": str(item.get("user_id") or user.get("id") or ""),
        "created_at_ms": item.get("created_at") or 0,
        "created_at": format_timestamp(item.get("created_at")),
        "text": html_to_markdown(item.get("text") or ""),
        "likes": int(item.get("like_count") or 0),
        "reply_to": reply_to,
    }


def normalize_rebalancing(item: dict[str, Any]) -> dict[str, Any]:
    histories = []
    for h in item.get("rebalancing_histories") or []:
        histories.append(
            {
                "stock_name": h.get("stock_name") or "",
                "stock_symbol": h.get("stock_symbol") or "",
                "prev_weight": h.get("prev_weight_adjusted"),
                "target_weight": h.get("target_weight"),
                "price": h.get("price"),
            }
        )
    ts = item.get("created_at") or item.get("updated_at") or 0
    return {
        "id": str(item.get("id") or ""),
        "status": item.get("status") or "",
        "created_at_ms": ts,
        "created_at": format_timestamp(ts),
        "comment": html_to_markdown(item.get("comment") or ""),
        "changes": histories,
    }


def import_browser_json(raw_data: Any) -> tuple[str, Any]:
    """Detect payload shape from browser_extract.js or raw Xueqiu JSON and normalize."""
    if isinstance(raw_data, dict) and raw_data.get("ok") is False:
        reason = raw_data.get("reason") or "unknown"
        if reason == "login_required":
            raise AuthError(
                "Browser tab is not logged in to Xueqiu (reason: login_required). "
                "Log in to https://xueqiu.com in Chrome and retry."
            )
        if reason == "gated":
            raise GateError(
                f"Xueqiu returned a rate-limit or verification gate in the browser tab: {raw_data}"
            )
        raise XqError(f"Browser extraction failed: {raw_data}")

    if isinstance(raw_data, dict) and raw_data.get("_source") == "xueqiu_browser_extract":
        kind = raw_data.get("kind", "posts")
        payload = raw_data.get("data")
        if kind == "post_with_comments" and isinstance(payload, dict):
            post = normalize_status(payload.get("post") or {})
            comments = [normalize_comment(c) for c in (payload.get("comments") or [])]
            return "post_with_comments", {"post": post, "comments": comments}
        if kind == "post" and isinstance(payload, dict):
            return "posts", [normalize_status(payload)]
        if kind == "comments" and isinstance(payload, list):
            return "comments", [normalize_comment(c) for c in payload]
        if kind == "rebalancing" and isinstance(payload, list):
            return "rebalancing", [normalize_rebalancing(r) for r in payload]
        if isinstance(payload, list):
            return "posts", [normalize_status(p) for p in payload]

    if isinstance(raw_data, dict):
        if "comments" in raw_data and isinstance(raw_data["comments"], list):
            return "comments", [normalize_comment(c) for c in raw_data["comments"]]
        if "statuses" in raw_data and isinstance(raw_data["statuses"], list):
            return "posts", [normalize_status(p) for p in raw_data["statuses"]]
        if "list" in raw_data and isinstance(raw_data["list"], list):
            items = raw_data["list"]
            if items and isinstance(items[0], dict) and "rebalancing_histories" in items[0]:
                return "rebalancing", [normalize_rebalancing(r) for r in items]
            return "posts", [normalize_status(p) for p in items]
        if "id" in raw_data and ("text" in raw_data or "description" in raw_data):
            return "posts", [normalize_status(raw_data)]

    if isinstance(raw_data, list):
        if raw_data and isinstance(raw_data[0], dict) and "rebalancing_histories" in raw_data[0]:
            return "rebalancing", [normalize_rebalancing(r) for r in raw_data]
        return "posts", [normalize_status(p) for p in raw_data]

    raise XqError("Unrecognized JSON payload format.")


def load_json_lenient(raw_text: str) -> Any:
    """Parse raw JSON or JSON wrapped inside a markdown ```json ... ``` fence."""
    text = raw_text.strip()
    m = re.search(r"```(?:json)?\s*\n(.*?)\n```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    return json.loads(text)


def filter_items(
    kind: str,
    data: Any,
    min_likes: int = 0,
    since_ms: int | None = None,
    original_only: bool = False,
    limit: int | None = None,
) -> Any:
    """Deduplicate (by ID and same-author copy-paste text) and apply filters."""
    def _filter_list(items: list[dict[str, Any]], check_likes: bool, check_orig: bool) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        seen_signatures: set[tuple[str, str]] = set()
        for it in items:
            iid = it.get("id") or ""
            if iid and iid in seen_ids:
                continue
            body_norm = re.sub(r"\s+", " ", (it.get("text") or "").strip())
            author = it.get("author") or ""
            sig = (author, body_norm[:120]) if author and len(body_norm) >= 20 else None
            if sig and sig in seen_signatures:
                continue
            if check_likes and int(it.get("likes") or 0) < min_likes:
                continue
            if since_ms and it.get("created_at_ms") and it["created_at_ms"] < since_ms:
                continue
            if check_orig and it.get("quoted_post") and len(body_norm) < 15:
                continue
            if iid:
                seen_ids.add(iid)
            if sig:
                seen_signatures.add(sig)
            out.append(it)
            if limit and len(out) >= limit:
                break
        return out

    if kind == "posts":
        return _filter_list(data, check_likes=True, check_orig=original_only)
    if kind == "comments":
        return _filter_list(data, check_likes=True, check_orig=False)
    if kind == "rebalancing":
        return _filter_list(data, check_likes=False, check_orig=False)
    if kind == "post_with_comments":
        return {
            "post": data["post"],
            "comments": _filter_list(data["comments"], check_likes=True, check_orig=False),
        }
    return data


# ---------------------------------------------------------------------------
# Markdown Renderers
# ---------------------------------------------------------------------------

def render_posts_md(posts: list[dict[str, Any]], heading: str) -> str:
    lines = [f"# {heading}", f"_Total posts: {len(posts)}_", ""]
    for idx, p in enumerate(posts, 1):
        title_part = f" — **{p['title']}**" if p.get("title") else ""
        lines.append(f"## {idx}. {p['author']} ({p['created_at']}){title_part}")
        meta = [f"Likes: {p['likes']}", f"Replies: {p['replies']}", f"Reposts: {p['reposts']}"]
        if p.get("url"):
            meta.append(f"[Link]({p['url']})")
        lines.append(" | ".join(meta))
        lines.append("")
        if p.get("text"):
            lines.append(p["text"])
            lines.append("")
        q = p.get("quoted_post")
        if q:
            q_header = f"> **Quoted ({q['author']}, {q['created_at']}):**"
            if q.get("title"):
                q_header += f" {q['title']}"
            lines.append(q_header)
            for ql in (q.get("text") or "").splitlines():
                lines.append(f"> {ql}")
            lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_comments_md(comments: list[dict[str, Any]], heading: str) -> str:
    lines = [f"# {heading}", f"_Total comments: {len(comments)}_", ""]
    for idx, c in enumerate(comments, 1):
        lines.append(f"### {idx}. {c['author']} ({c['created_at']}) — Likes: {c['likes']}")
        if c.get("reply_to"):
            rt = c["reply_to"]
            lines.append(f"> Replying to **{rt['author']}**: {rt['text']}")
            lines.append("")
        lines.append(c["text"] or "_(empty)_")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_rebalancing_md(events: list[dict[str, Any]], heading: str) -> str:
    lines = [f"# {heading}", f"_Total rebalancing events: {len(events)}_", ""]
    for idx, ev in enumerate(events, 1):
        lines.append(f"## {idx}. {ev['created_at']} ({ev['status']})")
        if ev.get("comment"):
            lines.append(f"**Commentary:** {ev['comment']}")
            lines.append("")
        if ev.get("changes"):
            lines.append("| Stock | Symbol | Prev Weight | Target Weight | Price |")
            lines.append("| :--- | :--- | ---: | ---: | ---: |")
            for ch in ev["changes"]:
                pw = f"{ch['prev_weight']}%" if ch["prev_weight"] is not None else "-"
                tw = f"{ch['target_weight']}%" if ch["target_weight"] is not None else "-"
                pr = str(ch["price"]) if ch["price"] is not None else "-"
                lines.append(f"| {ch['stock_name']} | {ch['stock_symbol']} | {pw} | {tw} | {pr} |")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# CLI Argument Parser & Entrypoint
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xq.py",
        description="Browser-session companion CLI for Xueqiu (雪球) social research.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # parse-url
    p_parse = sub.add_parser("parse-url", help="Parse any Xueqiu URL, ticker, user ID, post ID, or Cube symbol")
    p_parse.add_argument("input", help="Xueqiu URL, ticker, or cube symbol")

    # build-js
    p_js = sub.add_parser("build-js", help="Generate a ready-to-run browser JS snippet + target page URL")
    p_js.add_argument(
        "mode",
        choices=[
            "post",
            "stock-posts",
            "user-posts",
            "user-articles",
            "post-comments",
            "search-posts",
            "cube-rebalancing",
        ],
    )
    p_js.add_argument("target", nargs="?", default="", help="Ticker, user_id, post_id, cube symbol, query, or URL")
    p_js.add_argument("--symbol", default="", help="Optional ticker filter (for search-posts)")
    p_js.add_argument("--sort", choices=["time", "reply", "relevance"], default="time")
    p_js.add_argument("--source", choices=["all", "user", "news", "notice", "trans"], default="all")
    p_js.add_argument("--count", type=int, default=20)
    p_js.add_argument("--pages", type=int, default=1)
    p_js.add_argument("--asc", action="store_true")
    p_js.add_argument("--include-comments", action="store_true", help="Also fetch top comments (mode=post)")
    p_js.add_argument("--delay-ms", type=int, default=1200)
    p_js.add_argument("--json", action="store_true", help="Output {mode, page_url, opts, script} as JSON")

    # render (with import-json alias)
    p_ren = sub.add_parser(
        "render",
        aliases=["import-json"],
        help="Normalize, filter, and render JSON exported from Chrome/DevTools",
    )
    p_ren.add_argument("file", help="Path to JSON file, or '-' for stdin")
    p_ren.add_argument("--heading", default="Xueqiu Research Export", help="Markdown heading")
    p_ren.add_argument("--min-likes", type=int, default=0, help="Filter out posts/comments below this like count")
    p_ren.add_argument("--since", default=None, help="Only include items on/after YYYY-MM-DD (CST)")
    p_ren.add_argument("--original-only", action="store_true", help="Drop bare reposts with <15 chars of commentary")
    p_ren.add_argument("--limit", type=int, default=None, help="Cap number of rendered items")
    p_ren.add_argument("--format", choices=["md", "json"], default="md")
    p_ren.add_argument("--out", default=None, help="Write output to a file instead of stdout")

    return parser


def emit_output(text: str, out_path: str | None) -> None:
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        print(f"Wrote output to {p}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "parse-url":
            print(json.dumps(parse_xueqiu_url(args.input), ensure_ascii=False, indent=2))
            return EXIT_OK

        if args.command == "build-js":
            spec = build_extract_spec(args)
            if args.json:
                print(json.dumps(spec, ensure_ascii=False, indent=2))
            else:
                print(f"// Target URL: {spec['page_url']}\n{spec['script']}")
            return EXIT_OK

        if args.command in ("render", "import-json"):
            raw_text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            kind, items = import_browser_json(load_json_lenient(raw_text))
            since_ms = parse_since_ms(args.since)
            filtered = filter_items(
                kind,
                items,
                min_likes=args.min_likes,
                since_ms=since_ms,
                original_only=args.original_only,
                limit=args.limit,
            )
            if args.format == "json":
                out = json.dumps({"kind": kind, "items": filtered}, ensure_ascii=False, indent=2) + "\n"
            elif kind == "post_with_comments":
                out = (
                    render_posts_md([filtered["post"]], args.heading)
                    + "\n"
                    + render_comments_md(filtered["comments"], "Top Comments")
                )
            elif kind == "comments":
                out = render_comments_md(filtered, args.heading)
            elif kind == "rebalancing":
                out = render_rebalancing_md(filtered, args.heading)
            else:
                out = render_posts_md(filtered, args.heading)
            emit_output(out, args.out)
            return EXIT_OK

    except XqError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return exc.exit_code

    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
