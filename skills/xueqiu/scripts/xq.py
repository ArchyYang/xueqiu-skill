#!/usr/bin/env python3
"""
xq.py — Zero-dependency, 100% offline/sandbox-safe companion CLI for the
Xueqiu (雪球) Agent Skill (`ArchyYang/xueqiu-skill`).

Supports all Xueqiu research domains via the user's logged-in Chrome session
(browser subagent or DevTools Console):
  - Social & Cubes:  post, stock-posts, user-posts, user-articles,
                     post-comments, search-posts, cube-rebalancing
  - Market & Hot:    quote (single/batch), kline, hot-stocks
  - Fundamentals:    financials (indicator/income/balance/cash_flow), f10

Commands:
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
import os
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
CONFIG_DIR = Path(os.environ.get("XUEQIU_CONFIG_DIR", Path.home() / ".config" / "xueqiu-skill"))
CONFIG_FILE = CONFIG_DIR / "config.json"
FALLBACK_CONFIG_FILE = Path("/tmp/xueqiu-skill-config.json")

BROWSER_META: dict[str, dict[str, Any]] = {
    "chrome": {
        "label": "Google Chrome",
        "supports_browser_subagent": True,
        "console_shortcut_mac": "Cmd+Opt+J",
        "console_shortcut_win": "Ctrl+Shift+J",
        "first_time_note": "For automatic `/browser` mode, enable remote debugging once at chrome://inspect/#remote-debugging.",
    },
    "firefox": {
        "label": "Firefox",
        "supports_browser_subagent": False,
        "supports_firefox_mcp": True,
        "console_shortcut_mac": "Cmd+Opt+K",
        "console_shortcut_win": "Ctrl+Shift+K",
        "first_time_note": (
            "For automatic Firefox mode, configure Mozilla's official `@mozilla/firefox-mcp` "
            "(`--autoProfile --tools pages snapshot input console script`) in mcp_config.json "
            "and log in to xueqiu.com once in that profile. For manual 1-paste Web Console, "
            "type `allow pasting` once."
        ),
    },
    "safari": {
        "label": "Safari",
        "supports_browser_subagent": False,
        "console_shortcut_mac": "Cmd+Opt+C",
        "console_shortcut_win": "N/A",
        "first_time_note": "Enable Safari → Settings → Advanced → 'Show features for web developers' once.",
    },
    "edge": {
        "label": "Microsoft Edge",
        "supports_browser_subagent": False,
        "console_shortcut_mac": "Cmd+Opt+J",
        "console_shortcut_win": "Ctrl+Shift+J",
        "first_time_note": "Paste in DevTools Console on your logged-in https://xueqiu.com tab.",
    },
    "brave": {
        "label": "Brave",
        "supports_browser_subagent": False,
        "console_shortcut_mac": "Cmd+Opt+J",
        "console_shortcut_win": "Ctrl+Shift+J",
        "first_time_note": "Paste in DevTools Console on your logged-in https://xueqiu.com tab.",
    },
    "arc": {
        "label": "Arc",
        "supports_browser_subagent": False,
        "console_shortcut_mac": "Cmd+Opt+J",
        "console_shortcut_win": "Ctrl+Shift+J",
        "first_time_note": "Paste in DevTools Console on your logged-in https://xueqiu.com tab.",
    },
}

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
# Browser Preference Config (Zero-Secret Local State)
# ---------------------------------------------------------------------------

def _read_config_file(path: Path) -> dict[str, Any] | None:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (PermissionError, OSError, json.JSONDecodeError):
        return None
    return None


def load_browser_config() -> dict[str, Any]:
    env_browser = os.environ.get("XUEQIU_BROWSER", "").strip().lower()
    if env_browser in BROWSER_META:
        return {
            "browser": env_browser,
            "source": "env:XUEQIU_BROWSER",
            **BROWSER_META[env_browser],
        }
    for path in (CONFIG_FILE, FALLBACK_CONFIG_FILE):
        data = _read_config_file(path)
        if data and str(data.get("browser", "")).lower() in BROWSER_META:
            b = str(data["browser"]).lower()
            return {"browser": b, "source": f"file:{path}", **BROWSER_META[b]}
    return {
        "browser": None,
        "source": "unset",
        "supported_browsers": list(BROWSER_META.keys()),
    }


def save_browser_config(browser: str) -> dict[str, Any]:
    b = browser.strip().lower()
    if b not in BROWSER_META:
        raise XqError(f"Unsupported browser '{browser}'. Choose from: {', '.join(BROWSER_META)}")
    payload = json.dumps({"browser": b}, indent=2) + "\n"
    saved_path = CONFIG_FILE
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(payload, encoding="utf-8")
    except (PermissionError, OSError):
        saved_path = FALLBACK_CONFIG_FILE
        FALLBACK_CONFIG_FILE.write_text(payload, encoding="utf-8")
    return {"browser": b, "saved_to": str(saved_path), **BROWSER_META[b]}


def clear_browser_config() -> list[str]:
    removed: list[str] = []
    for path in (CONFIG_FILE, FALLBACK_CONFIG_FILE):
        try:
            if path.exists():
                path.unlink()
                removed.append(str(path))
        except (PermissionError, OSError):
            pass
    return removed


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
        "market": None,
        "user_id": None,
        "post_id": None,
        "cube_symbol": None,
        "page_url": "https://xueqiu.com/",
    }

    if re.match(r"^https?://", raw, re.IGNORECASE):
        parsed = urllib.parse.urlparse(raw)
        path = parsed.path.strip("/")
        parts = [p for p in path.split("/") if p]

        if len(parts) >= 2 and parts[0].upper() == "S":
            sym = normalize_symbol(parts[1])
            result["kind"] = "stock"
            result["symbol"] = sym
            result["market"] = infer_market(sym)
            result["page_url"] = f"https://xueqiu.com/S/{sym}"
            return result

        if len(parts) >= 2 and parts[0].upper() == "P":
            csym = parts[1].upper()
            result["kind"] = "cube"
            result["cube_symbol"] = csym
            result["page_url"] = f"https://xueqiu.com/P/{csym}"
            return result

        if len(parts) >= 2 and parts[0].lower() == "u" and parts[1].isdigit():
            result["kind"] = "user"
            result["user_id"] = parts[1]
            result["page_url"] = f"https://xueqiu.com/u/{parts[1]}"
            return result

        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            result["kind"] = "post"
            result["user_id"] = parts[0]
            result["post_id"] = parts[1]
            result["page_url"] = f"https://xueqiu.com/{parts[0]}/{parts[1]}"
            return result

        if len(parts) == 1 and parts[0].isdigit():
            result["kind"] = "user"
            result["user_id"] = parts[0]
            result["page_url"] = f"https://xueqiu.com/u/{parts[0]}"
            return result

        result["page_url"] = raw
        return result

    if re.match(r"^ZH\d+$", raw, re.IGNORECASE):
        csym = raw.upper()
        result["kind"] = "cube"
        result["cube_symbol"] = csym
        result["page_url"] = f"https://xueqiu.com/P/{csym}"
        return result

    if (
        re.match(r"^(SH|SZ|BJ)\d{6}$", raw, re.IGNORECASE)
        or re.match(r"^\d{6}(\.(SH|SZ|BJ))?$", raw, re.IGNORECASE)
        or re.match(r"^\d{1,5}\.HK$", raw, re.IGNORECASE)
        or re.match(r"^\d{5}$", raw)
        or re.match(r"^[A-Za-z]{1,5}(\.[A-Za-z])?$", raw)
    ):
        sym = normalize_symbol(raw)
        result["kind"] = "stock"
        result["symbol"] = sym
        result["market"] = infer_market(sym)
        result["page_url"] = f"https://xueqiu.com/S/{sym}"
        return result

    return result


def normalize_symbol(value: str) -> str:
    """Normalize a stock ticker (or comma-separated batch) / Xueqiu URL."""
    raw = value.strip()
    if "," in raw and not re.match(r"^https?://", raw, re.IGNORECASE):
        return ",".join(normalize_symbol(part) for part in raw.split(",") if part.strip())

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


def infer_market(symbol: str) -> str:
    """Infer Xueqiu finance/f10 market code ('cn', 'hk', 'us') from symbol."""
    sym = symbol.split(",")[0].strip().upper()
    if re.match(r"^(SH|SZ|BJ)\d{6}$", sym):
        return "cn"
    if re.match(r"^\d{5}$", sym):
        return "hk"
    return "us"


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
# HTML -> Clean Markdown / Text Converter & Formatting Helpers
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


def format_timestamp(ms_or_sec: int | float | None, date_only: bool = False) -> str:
    if not ms_or_sec:
        return ""
    ts = float(ms_or_sec)
    if ts > 1e12:
        ts /= 1000.0
    dt = datetime.fromtimestamp(ts, tz=CST)
    return dt.strftime("%Y-%m-%d") if date_only else dt.strftime("%Y-%m-%d %H:%M CST")


def parse_since_ms(since_str: str | None) -> int | None:
    if not since_str:
        return None
    try:
        dt = datetime.strptime(since_str.strip(), "%Y-%m-%d").replace(tzinfo=CST)
        return int(dt.timestamp() * 1000)
    except ValueError as exc:
        raise XqError(f"Invalid --since date '{since_str}'; expected YYYY-MM-DD.") from exc


def fmt_num(val: Any, suffix: str = "") -> str:
    if val is None or val == "":
        return "-"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return str(val)
    abs_n = abs(num)
    if abs_n >= 1e12:
        return f"{num / 1e12:.2f}T{suffix}"
    if abs_n >= 1e9:
        return f"{num / 1e9:.2f}B{suffix}"
    if abs_n >= 1e8:
        return f"{num / 1e8:.2f}亿{suffix}"
    if abs_n >= 1e6:
        return f"{num / 1e6:.2f}M{suffix}"
    return f"{num:.2f}{suffix}"


def _fin_val(cell: Any) -> str:
    """Format a Xueqiu finance `[value, yoy_pct]` pair cleanly."""
    if isinstance(cell, list) and cell:
        v = fmt_num(cell[0])
        if len(cell) > 1 and cell[1] is not None:
            try:
                yoy = float(cell[1]) * 100
                return f"{v} ({yoy:+.1f}%)"
            except (TypeError, ValueError):
                pass
        return v
    return fmt_num(cell)


# ---------------------------------------------------------------------------
# Browser Snippet Builder (`build-js`)
# ---------------------------------------------------------------------------

def build_extract_spec(args: argparse.Namespace) -> dict[str, Any]:
    """Build canonical target page_url (https://xueqiu.com/...) + xqExtract options."""
    mode = args.mode
    opts: dict[str, Any] = {
        "mode": mode,
        "count": args.count,
        "pages": args.pages,
        "delayMs": args.delay_ms,
    }
    page_url = "https://xueqiu.com/"

    if mode == "watchlist":
        opts["pid"] = args.pid
        opts["count"] = args.count if args.count != 20 else 1000
        opts["withQuotes"] = not args.no_quotes
        page_url = "https://xueqiu.com/"

    elif mode == "quote":
        if not args.target:
            raise XqError("quote requires a ticker (or comma-separated tickers) / /S/... URL")
        sym = normalize_symbol(args.target)
        opts["symbol"] = sym
        first = sym.split(",")[0]
        page_url = f"https://xueqiu.com/S/{first}"

    elif mode == "kline":
        if not args.target:
            raise XqError("kline requires a ticker or /S/... URL")
        sym = normalize_symbol(args.target)
        opts["symbol"] = sym
        opts["period"] = args.period
        opts["adjust"] = args.adjust
        page_url = f"https://xueqiu.com/S/{sym}"

    elif mode == "hot-stocks":
        opts["market"] = args.market or "global"
        page_url = "https://xueqiu.com/"

    elif mode == "financials":
        if not args.target:
            raise XqError("financials requires a ticker or /S/... URL")
        sym = normalize_symbol(args.target)
        opts["symbol"] = sym
        opts["market"] = args.market or infer_market(sym)
        opts["statement"] = args.statement
        opts["reportType"] = args.report_type
        page_url = f"https://xueqiu.com/S/{sym}"

    elif mode == "f10":
        if not args.target:
            raise XqError("f10 requires a ticker or /S/... URL")
        sym = normalize_symbol(args.target)
        opts["symbol"] = sym
        opts["market"] = args.market or infer_market(sym)
        opts["section"] = args.section
        page_url = f"https://xueqiu.com/S/{sym}"

    elif mode == "post":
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
    fn = f"async () => {{\n{helper_src}\nreturn await xqExtract({opts_json});\n}}"
    script = f"({fn})();"
    return {"mode": mode, "page_url": page_url, "opts": opts, "fn": fn, "script": script}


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


def normalize_quote(item: dict[str, Any]) -> dict[str, Any]:
    q = item.get("quote") if isinstance(item.get("quote"), dict) else item
    market = item.get("market") if isinstance(item.get("market"), dict) else {}
    return {
        "symbol": q.get("symbol") or "",
        "name": q.get("name") or "",
        "currency": q.get("currency") or "",
        "current": q.get("current"),
        "chg": q.get("chg"),
        "percent": q.get("percent"),
        "market_capital": q.get("market_capital"),
        "pe_ttm": q.get("pe_ttm"),
        "pb": q.get("pb"),
        "ps": q.get("ps"),
        "dividend_yield": q.get("dividend_yield"),
        "high52w": q.get("high52w"),
        "low52w": q.get("low52w"),
        "volume": q.get("volume"),
        "amount": q.get("amount"),
        "turnover_rate": q.get("turnover_rate"),
        "status": market.get("status") or "",
        "timestamp": format_timestamp(q.get("timestamp")),
    }


def normalize_kline(data: dict[str, Any]) -> dict[str, Any]:
    cols = data.get("column") or []
    rows = data.get("item") or []
    bars = []
    for row in rows:
        entry = {cols[i]: row[i] for i in range(min(len(cols), len(row)))}
        if entry.get("timestamp"):
            entry["date"] = format_timestamp(entry["timestamp"], date_only=True)
        bars.append(entry)
    return {"symbol": data.get("symbol") or "", "bars": bars}


def normalize_hot_stock(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "symbol": item.get("symbol") or item.get("code") or "",
        "name": item.get("name") or "",
        "current": item.get("current"),
        "percent": item.get("percent"),
        "value": item.get("value"),
        "increment": item.get("increment"),
        "ad": bool(item.get("ad")),
    }


def load_json_lenient(raw_text: str) -> Any:
    """Parse raw JSON or JSON wrapped inside a markdown ```json ... ``` fence."""
    text = raw_text.strip()
    m = re.search(r"```(?:json)?\s*\n(.*?)\n```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    return json.loads(text)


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
        if kind == "watchlist" and isinstance(payload, dict):
            return "watchlist", payload
        if kind == "quotes" and isinstance(payload, list):
            return "quotes", [normalize_quote(q) for q in payload]
        if kind == "kline" and isinstance(payload, dict):
            return "kline", normalize_kline(payload)
        if kind == "hot_stocks" and isinstance(payload, list):
            return "hot_stocks", [normalize_hot_stock(h) for h in payload if not h.get("ad")]
        if kind == "financials" and isinstance(payload, dict):
            return "financials", payload
        if kind == "f10" and isinstance(payload, dict):
            return "f10", payload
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

    # Raw Xueqiu API JSON shapes
    if isinstance(raw_data, dict):
        if "quote" in raw_data and isinstance(raw_data["quote"], dict):
            return "quotes", [normalize_quote(raw_data)]
        if "column" in raw_data and "item" in raw_data:
            return "kline", normalize_kline(raw_data)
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
    if kind == "watchlist" and limit:
        return {**data, "stocks": (data.get("stocks") or [])[:limit]}
    if kind in ("quotes", "hot_stocks") and limit:
        return data[:limit]
    if kind == "kline" and limit:
        return {"symbol": data["symbol"], "bars": data["bars"][-limit:]}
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


def render_watchlist_md(payload: dict[str, Any], heading: str) -> str:
    stocks = payload.get("stocks") or []
    groups = payload.get("groups") or []
    group_str = ", ".join(f"{g.get('name')} (`{g.get('id')}`)" for g in groups if g.get("name"))
    lines = [f"# {heading}", f"_Total stocks: {len(stocks)} (pid: {payload.get('pid', -1)})_"]
    if group_str:
        lines.append(f"_Groups: {group_str}_")
    lines.extend(
        [
            "",
            "| # | Symbol | Name | Price | Change % | Market Cap | PE (TTM) | PB | Div Yield | Remark |",
            "| ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
        ]
    )
    for idx, s in enumerate(stocks, 1):
        pct = f"{float(s['percent']):+.2f}%" if s.get("percent") is not None else "-"
        dy = f"{float(s['dividend_yield']):.2f}%" if s.get("dividend_yield") is not None else "-"
        remark = (s.get("remark") or "").replace("\n", " ").replace("|", "/")
        lines.append(
            f"| {idx} | {s.get('symbol') or '-'} | {s.get('name') or '-'} | "
            f"{s.get('current') if s.get('current') is not None else '-'} | {pct} | "
            f"{fmt_num(s.get('market_capital'))} | {fmt_num(s.get('pe_ttm'))} | "
            f"{fmt_num(s.get('pb'))} | {dy} | {remark or '-'} |"
        )
    return "\n".join(lines) + "\n"


def render_quotes_md(quotes: list[dict[str, Any]], heading: str) -> str:
    lines = [
        f"# {heading}",
        "",
        "| Symbol | Name | Price | Change % | Market Cap | PE (TTM) | PB | Div Yield | 52W Range |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for q in quotes:
        pct = f"{float(q['percent']):+.2f}%" if q.get("percent") is not None else "-"
        dy = f"{float(q['dividend_yield']):.2f}%" if q.get("dividend_yield") is not None else "-"
        rng = f"{q.get('low52w') or '-'}–{q.get('high52w') or '-'}"
        lines.append(
            f"| {q['symbol']} | {q['name']} | {q.get('current') or '-'} | {pct} | "
            f"{fmt_num(q.get('market_capital'))} | {fmt_num(q.get('pe_ttm'))} | "
            f"{fmt_num(q.get('pb'))} | {dy} | {rng} |"
        )
    return "\n".join(lines) + "\n"


def render_kline_md(kline: dict[str, Any], heading: str) -> str:
    bars = kline.get("bars") or []
    lines = [
        f"# {heading} ({kline.get('symbol') or ''})",
        f"_Bars: {len(bars)}_",
        "",
        "| Date | Open | High | Low | Close | Change % | Volume | PE | PB |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for b in bars:
        pct = f"{float(b['percent']):+.2f}%" if b.get("percent") is not None else "-"
        lines.append(
            f"| {b.get('date') or b.get('timestamp')} | {fmt_num(b.get('open'))} | "
            f"{fmt_num(b.get('high'))} | {fmt_num(b.get('low'))} | {fmt_num(b.get('close'))} | "
            f"{pct} | {fmt_num(b.get('volume'))} | {fmt_num(b.get('pe'))} | {fmt_num(b.get('pb'))} |"
        )
    return "\n".join(lines) + "\n"


def render_hot_stocks_md(items: list[dict[str, Any]], heading: str) -> str:
    lines = [
        f"# {heading}",
        f"_Stocks: {len(items)}_",
        "",
        "| Rank | Symbol | Name | Price | Change % | Heat | Delta |",
        "| ---: | :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for idx, h in enumerate(items, 1):
        pct = f"{float(h['percent']):+.2f}%" if h.get("percent") is not None else "-"
        lines.append(
            f"| {idx} | {h['symbol']} | {h['name']} | {h.get('current') or '-'} | "
            f"{pct} | {fmt_num(h.get('value'))} | {fmt_num(h.get('increment'))} |"
        )
    return "\n".join(lines) + "\n"


def render_financials_md(payload: dict[str, Any], heading: str) -> str:
    sym = payload.get("symbol") or ""
    stmt = payload.get("statement") or "indicator"
    inner = payload.get("data") or {}
    rows = inner.get("list") or []
    currency = inner.get("currency_name") or inner.get("currency") or ""
    lines = [f"# {heading} — {sym} ({stmt})", f"_Currency: {currency} | Periods: {len(rows)}_", ""]

    if not rows:
        lines.append("_(No financial records returned)_")
        return "\n".join(lines) + "\n"

    preferred_keys = [
        "total_revenue",
        "revenue",
        "net_profit_atsopc",
        "net_income_atsopc",
        "basic_eps",
        "avg_roe",
        "gross_selling_rate",
        "net_selling_rate",
        "ncf_from_oa",
        "total_assets",
        "total_liab",
        "asset_liab_ratio",
    ]
    available = [k for k in preferred_keys if any(k in r for r in rows)]
    if not available:
        available = [k for k in rows[0].keys() if k not in ("report_date", "report_name", "ctime")][:8]

    header = ["Period"] + available
    lines.append("| " + " | ".join(header) + " |")
    lines.append("| " + " | ".join([":---"] + ["---:"] * len(available)) + " |")
    for r in rows:
        period = r.get("report_name") or format_timestamp(r.get("report_date"), date_only=True)
        vals = [_fin_val(r.get(k)) for k in available]
        lines.append("| " + " | ".join([str(period)] + vals) + " |")
    return "\n".join(lines) + "\n"


def render_f10_md(payload: dict[str, Any], heading: str) -> str:
    sym = payload.get("symbol") or ""
    section = payload.get("section") or "company"
    inner = payload.get("data") or {}
    lines = [f"# {heading} — {sym} (F10: {section})", ""]

    if section == "top_holders":
        items = inner.get("items") or inner.get("list") or []
        lines.append("| Holder | Shares | Ratio % | Change |")
        lines.append("| :--- | ---: | ---: | ---: |")
        for h in items:
            lines.append(
                f"| {h.get('holder_name') or h.get('name') or '-'} | "
                f"{fmt_num(h.get('held_num'))} | {fmt_num(h.get('held_ratio'), '%')} | "
                f"{fmt_num(h.get('chg'))} |"
            )
    else:
        comp = inner.get("company") if isinstance(inner.get("company"), dict) else inner
        for label, key in [
            ("Name", "org_name_cn"),
            ("English Name", "org_name_en"),
            ("Website", "org_website"),
            ("Main Business", "main_operation_business"),
            ("Profile", "org_cn_introduction"),
            ("Actual Controller", "actual_controller"),
            ("Employees", "staff_num"),
        ]:
            val = comp.get(key)
            if val:
                lines.append(f"- **{label}:** {html_to_markdown(str(val))}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# CLI Argument Parser & Entrypoint
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xq.py",
        description="Browser-session companion CLI for the full Xueqiu (雪球) Agent Skill.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # config
    p_cfg = sub.add_parser("config", help="Get or set the user's preferred browser for Xueqiu extraction")
    cfg_sub = p_cfg.add_subparsers(dest="cfg_cmd", required=True)
    cfg_sub.add_parser("get", help="Show saved browser preference and DevTools metadata")
    p_cfg_set = cfg_sub.add_parser("set-browser", help="Save preferred browser (chrome/firefox/safari/edge/brave/arc)")
    p_cfg_set.add_argument("browser", choices=list(BROWSER_META.keys()))
    cfg_sub.add_parser("reset", help="Clear saved browser preference")

    # parse-url
    p_parse = sub.add_parser("parse-url", help="Parse any Xueqiu URL, ticker, user ID, post ID, or Cube symbol")
    p_parse.add_argument("input", help="Xueqiu URL, ticker, or cube symbol")

    # build-js
    p_js = sub.add_parser("build-js", help="Generate a ready-to-run browser JS snippet + target page URL")
    p_js.add_argument(
        "mode",
        choices=[
            "watchlist",
            "quote",
            "kline",
            "hot-stocks",
            "financials",
            "f10",
            "post",
            "stock-posts",
            "user-posts",
            "user-articles",
            "post-comments",
            "search-posts",
            "cube-rebalancing",
        ],
    )
    p_js.add_argument("target", nargs="?", default="", help="Ticker(s), user_id, post_id, cube symbol, query, or URL")
    p_js.add_argument("--symbol", default="", help="Optional ticker filter (for search-posts)")
    p_js.add_argument("--sort", choices=["time", "reply", "relevance"], default="time")
    p_js.add_argument("--source", choices=["all", "user", "news", "notice", "trans"], default="all")
    p_js.add_argument("--count", type=int, default=20)
    p_js.add_argument("--pages", type=int, default=1)
    p_js.add_argument("--asc", action="store_true")
    p_js.add_argument("--include-comments", action="store_true", help="Also fetch top comments (mode=post)")
    p_js.add_argument("--delay-ms", type=int, default=1200)
    # Market & fundamentals flags
    p_js.add_argument("--period", default="day", help="Kline period: day|week|month|quarter|year|60m|30m|15m|5m|1m")
    p_js.add_argument("--adjust", choices=["before", "after", "normal"], default="before", help="Kline adjustment")
    p_js.add_argument("--market", default="", help="Market override: global|cn|hk|us")
    p_js.add_argument(
        "--statement",
        choices=["indicator", "income", "balance", "cash_flow"],
        default="indicator",
        help="Financial statement type (mode=financials)",
    )
    p_js.add_argument("--report-type", choices=["all", "Q1", "Q2", "Q3", "Q4"], default="all")
    p_js.add_argument("--section", choices=["company", "top_holders"], default="company", help="F10 section (mode=f10)")
    p_js.add_argument("--pid", type=int, default=-1, help="Watchlist group ID (-1 = all stocks, mode=watchlist)")
    p_js.add_argument("--no-quotes", action="store_true", help="Skip live batch quote enrichment (mode=watchlist)")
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
        if args.command == "config":
            if args.cfg_cmd == "get":
                print(json.dumps(load_browser_config(), ensure_ascii=False, indent=2))
            elif args.cfg_cmd == "set-browser":
                print(json.dumps(save_browser_config(args.browser), ensure_ascii=False, indent=2))
            elif args.cfg_cmd == "reset":
                removed = clear_browser_config()
                print(json.dumps({"cleared": removed}, ensure_ascii=False, indent=2))
            return EXIT_OK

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
            elif kind == "watchlist":
                out = render_watchlist_md(filtered, args.heading)
            elif kind == "quotes":
                out = render_quotes_md(filtered, args.heading)
            elif kind == "kline":
                out = render_kline_md(filtered, args.heading)
            elif kind == "hot_stocks":
                out = render_hot_stocks_md(filtered, args.heading)
            elif kind == "financials":
                out = render_financials_md(filtered, args.heading)
            elif kind == "f10":
                out = render_f10_md(filtered, args.heading)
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
