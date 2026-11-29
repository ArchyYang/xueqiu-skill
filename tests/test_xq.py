import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "skills" / "xueqiu" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import xq  # noqa: E402


class TestBrowserConfig(unittest.TestCase):
    def test_config_set_get_reset_and_env_override(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg_dir = Path(td)
            cfg_file = cfg_dir / "config.json"
            fb_file = cfg_dir / "fallback.json"
            with mock.patch.object(xq, "CONFIG_DIR", cfg_dir), \
                 mock.patch.object(xq, "CONFIG_FILE", cfg_file), \
                 mock.patch.object(xq, "FALLBACK_CONFIG_FILE", fb_file), \
                 mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("XUEQIU_BROWSER", None)

                initial = xq.load_browser_config()
                self.assertIsNone(initial["browser"])
                self.assertIn("firefox", initial["supported_browsers"])

                saved = xq.save_browser_config("firefox")
                self.assertEqual(saved["browser"], "firefox")
                self.assertEqual(saved["console_shortcut_mac"], "Cmd+Opt+K")

                loaded = xq.load_browser_config()
                self.assertEqual(loaded["browser"], "firefox")
                self.assertFalse(loaded["supports_browser_subagent"])

                with mock.patch.dict(os.environ, {"XUEQIU_BROWSER": "chrome"}):
                    overridden = xq.load_browser_config()
                    self.assertEqual(overridden["browser"], "chrome")
                    self.assertTrue(overridden["supports_browser_subagent"])

                cleared = xq.clear_browser_config()
                self.assertEqual(len(cleared), 1)
                self.assertIsNone(xq.load_browser_config()["browser"])


class TestParsingAndNormalization(unittest.TestCase):
    def test_parse_xueqiu_urls_and_identifiers(self) -> None:
        s = xq.parse_xueqiu_url("https://xueqiu.com/S/SH600519")
        self.assertEqual(s["symbol"], "SH600519")
        self.assertEqual(s["market"], "cn")
        self.assertEqual(s["page_url"], "https://xueqiu.com/S/SH600519")

        u = xq.parse_xueqiu_url("https://xueqiu.com/u/8152922548")
        self.assertEqual(u["user_id"], "8152922548")
        self.assertEqual(u["page_url"], "https://xueqiu.com/u/8152922548")

        post = xq.parse_xueqiu_url("https://xueqiu.com/8152922548/298765432")
        self.assertEqual(post["kind"], "post")
        self.assertEqual(post["user_id"], "8152922548")
        self.assertEqual(post["post_id"], "298765432")
        self.assertEqual(post["page_url"], "https://xueqiu.com/8152922548/298765432")

        cube = xq.parse_xueqiu_url("https://xueqiu.com/P/zh123456")
        self.assertEqual(cube["kind"], "cube")
        self.assertEqual(cube["cube_symbol"], "ZH123456")
        self.assertEqual(cube["page_url"], "https://xueqiu.com/P/ZH123456")

        bare = xq.parse_xueqiu_url("600519")
        self.assertEqual(bare["kind"], "stock")
        self.assertEqual(bare["symbol"], "SH600519")
        self.assertEqual(bare["market"], "cn")

    def test_normalize_symbol_and_infer_market(self) -> None:
        self.assertEqual(xq.normalize_symbol("600519"), "SH600519")
        self.assertEqual(xq.normalize_symbol("000001"), "SZ000001")
        self.assertEqual(xq.normalize_symbol("300750"), "SZ300750")
        self.assertEqual(xq.normalize_symbol("688981"), "SH688981")
        self.assertEqual(xq.normalize_symbol("430047"), "BJ430047")
        self.assertEqual(xq.normalize_symbol("600519.SH"), "SH600519")
        self.assertEqual(xq.normalize_symbol("700.HK"), "00700")
        self.assertEqual(xq.normalize_symbol("aapl"), "AAPL")
        self.assertEqual(xq.normalize_symbol("600519,700.HK,aapl"), "SH600519,00700,AAPL")
        self.assertEqual(xq.infer_market("SH600519"), "cn")
        self.assertEqual(xq.infer_market("00700"), "hk")
        self.assertEqual(xq.infer_market("AAPL"), "us")

    def test_html_to_markdown(self) -> None:
        raw = (
            '<p>Watch <a href="/S/SH600519">$贵州茅台(SH600519)$</a> &amp; '
            '<a href="https://example.com/report">Q4 Report</a>.</p>'
            "<p>Line 1<br/>Line 2</p><script>alert(1)</script>"
        )
        md = xq.html_to_markdown(raw)
        self.assertIn("$贵州茅台(SH600519)$", md)
        self.assertIn("[Q4 Report](https://example.com/report)", md)
        self.assertIn("Line 1\nLine 2", md)
        self.assertNotIn("alert(1)", md)


class TestBuildJs(unittest.TestCase):
    def _run_build_js_json(self, argv: list[str]) -> dict:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = xq.main(["build-js", *argv, "--json"])
        self.assertEqual(rc, 0)
        return json.loads(buf.getvalue())

    def test_build_js_market_and_fundamentals_modes(self) -> None:
        w = self._run_build_js_json(["watchlist", "--pid", "-1"])
        self.assertEqual(w["page_url"], "https://xueqiu.com/")
        self.assertEqual(w["opts"]["pid"], -1)
        self.assertTrue(w["opts"]["withQuotes"])
        self.assertTrue(w["fn"].startswith("async () => {"))
        self.assertTrue(w["script"].endswith("})();"))

        q = self._run_build_js_json(["quote", "600519,700.HK,aapl"])
        self.assertEqual(q["page_url"], "https://xueqiu.com/S/SH600519")
        self.assertEqual(q["opts"]["symbol"], "SH600519,00700,AAPL")

        k = self._run_build_js_json(["kline", "600519", "--period", "week", "--adjust", "normal", "--count", "50"])
        self.assertEqual(k["opts"]["period"], "week")
        self.assertEqual(k["opts"]["adjust"], "normal")
        self.assertEqual(k["opts"]["count"], 50)

        hot = self._run_build_js_json(["hot-stocks", "--market", "cn", "--count", "15"])
        self.assertEqual(hot["opts"]["market"], "cn")
        self.assertEqual(hot["page_url"], "https://xueqiu.com/")

        fin = self._run_build_js_json(["financials", "700.HK", "--statement", "income", "--report-type", "Q4"])
        self.assertEqual(fin["opts"]["symbol"], "00700")
        self.assertEqual(fin["opts"]["market"], "hk")
        self.assertEqual(fin["opts"]["statement"], "income")
        self.assertEqual(fin["opts"]["reportType"], "Q4")

        f10 = self._run_build_js_json(["f10", "600519", "--section", "top_holders"])
        self.assertEqual(f10["opts"]["market"], "cn")
        self.assertEqual(f10["opts"]["section"], "top_holders")

    def test_build_js_social_and_cube_modes(self) -> None:
        sp = self._run_build_js_json(["stock-posts", "600519", "--sort", "reply", "--pages", "2"])
        self.assertEqual(sp["page_url"], "https://xueqiu.com/S/SH600519")
        self.assertEqual(sp["opts"]["sort"], "reply")
        self.assertIn("async function xqExtract", sp["script"])

        u = self._run_build_js_json(["user-posts", "https://xueqiu.com/u/8152922548"])
        self.assertEqual(u["opts"]["userId"], "8152922548")

        p = self._run_build_js_json(["post", "https://xueqiu.com/8152922548/298765432", "--include-comments"])
        self.assertTrue(p["opts"]["includeComments"])

        s = self._run_build_js_json(["search-posts", "出海 产能", "--symbol", "300750"])
        self.assertEqual(s["opts"]["symbol"], "SZ300750")

        c = self._run_build_js_json(["cube-rebalancing", "zh123456"])
        self.assertEqual(c["opts"]["cubeSymbol"], "ZH123456")


class TestRenderMarketAndFundamentals(unittest.TestCase):
    def test_render_quotes_kline_hot_financials_f10(self) -> None:
        # Watchlist
        w_raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "watchlist",
            "data": {
                "pid": -1,
                "groups": [{"id": -1, "name": "全部", "category": 1}],
                "stocks": [
                    {
                        "symbol": "SH600519",
                        "name": "贵州茅台",
                        "current": 1520.0,
                        "percent": 1.25,
                        "pe_ttm": 21.5,
                        "pb": 8.1,
                        "dividend_yield": 3.6,
                        "remark": "Core holding",
                    }
                ],
            },
        }
        kind, wdata = xq.import_browser_json(w_raw)
        self.assertEqual(kind, "watchlist")
        wmd = xq.render_watchlist_md(wdata, "My Watchlist")
        self.assertIn("Core holding", wmd)
        self.assertIn("SH600519", wmd)

        # Quotes
        q_raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "quotes",
            "data": [
                {
                    "quote": {
                        "symbol": "SH600519",
                        "name": "贵州茅台",
                        "current": 1520.0,
                        "percent": 1.25,
                        "market_capital": 1909000000000,
                        "pe_ttm": 21.5,
                        "pb": 8.1,
                        "dividend_yield": 3.6,
                        "low52w": 1320.0,
                        "high52w": 1750.0,
                    }
                }
            ],
        }
        kind, items = xq.import_browser_json(q_raw)
        self.assertEqual(kind, "quotes")
        md = xq.render_quotes_md(items, "Quotes")
        self.assertIn("SH600519", md)
        self.assertIn("+1.25%", md)
        self.assertIn("3.60%", md)

        # Kline
        k_raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "kline",
            "data": {
                "symbol": "SH600519",
                "column": ["timestamp", "open", "high", "low", "close", "percent", "volume", "pe", "pb"],
                "item": [[1767225600000, 1500, 1530, 1495, 1520, 1.33, 2500000, 21.5, 8.1]],
            },
        }
        kind, kdata = xq.import_browser_json(k_raw)
        self.assertEqual(kind, "kline")
        kmd = xq.render_kline_md(kdata, "Daily Kline")
        self.assertIn("2026-01-01", kmd)
        self.assertIn("1520.00", kmd)

        # Hot stocks (ads filtered out)
        h_raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "hot_stocks",
            "data": [
                {"symbol": "SH600519", "name": "贵州茅台", "current": 1520, "percent": 1.2, "value": 98000, "increment": 1200, "ad": False},
                {"symbol": "AD0000", "name": "Promo", "ad": True},
            ],
        }
        kind, hitems = xq.import_browser_json(h_raw)
        self.assertEqual(kind, "hot_stocks")
        self.assertEqual(len(hitems), 1)
        self.assertIn("贵州茅台", xq.render_hot_stocks_md(hitems, "Hot"))

        # Financials
        f_raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "financials",
            "data": {
                "symbol": "SH600519",
                "market": "cn",
                "statement": "indicator",
                "data": {
                    "currency_name": "人民币",
                    "list": [
                        {
                            "report_name": "2026三季报",
                            "total_revenue": [130000000000, 0.12],
                            "net_profit_atsopc": [65000000000, 0.10],
                            "avg_roe": [25.4, None],
                        }
                    ],
                },
            },
        }
        kind, fdata = xq.import_browser_json(f_raw)
        self.assertEqual(kind, "financials")
        fmd = xq.render_financials_md(fdata, "Financials")
        self.assertIn("2026三季报", fmd)
        self.assertIn("+12.0%", fmd)

        # F10
        f10_raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "f10",
            "data": {
                "symbol": "SH600519",
                "market": "cn",
                "section": "company",
                "data": {
                    "company": {
                        "org_name_cn": "贵州茅台酒股份有限公司",
                        "main_operation_business": "茅台酒及系列酒的生产与销售",
                    }
                },
            },
        }
        kind, f10data = xq.import_browser_json(f10_raw)
        self.assertEqual(kind, "f10")
        self.assertIn("贵州茅台酒股份有限公司", xq.render_f10_md(f10data, "F10"))


class TestRenderSocialAndFilters(unittest.TestCase):
    def test_filter_dedup_min_likes_since_original_only(self) -> None:
        raw = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "posts",
            "data": [
                {
                    "id": 1001,
                    "user_id": 42,
                    "user": {"id": 42, "screen_name": "ValueInvestor"},
                    "created_at": 1767225600000,
                    "title": "Q4 Margin Analysis",
                    "text": "<p>Strong cash flow for $贵州茅台(SH600519)$.</p>",
                    "like_count": 25,
                },
                {
                    "id": 1001,
                    "user_id": 42,
                    "user": {"id": 42, "screen_name": "ValueInvestor"},
                    "created_at": 1767225600000,
                    "text": "<p>Duplicate</p>",
                    "like_count": 25,
                },
                {
                    "id": 1002,
                    "user_id": 50,
                    "user": {"id": 50, "screen_name": "Reposter"},
                    "created_at": 1767225600000,
                    "text": "转发",
                    "like_count": 10,
                    "retweeted_status": {"id": 999, "user_id": 7, "text": "<p>Original</p>"},
                },
                {
                    "id": 1003,
                    "user_id": 99,
                    "user": {"id": 99, "screen_name": "Noise"},
                    "created_at": 1767225600000,
                    "text": "<p>Noise post</p>",
                    "like_count": 1,
                },
                {
                    "id": 1004,
                    "user_id": 88,
                    "user": {"id": 88, "screen_name": "OldAuthor"},
                    "created_at": 1735689600000,
                    "text": "<p>Old thesis</p>",
                    "like_count": 50,
                },
            ],
        }
        kind, items = xq.import_browser_json(raw)
        filtered = xq.filter_items(
            kind,
            items,
            min_likes=5,
            since_ms=xq.parse_since_ms("2026-01-01"),
            original_only=True,
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["id"], "1001")

    def test_copy_paste_spam_dedup_and_fenced_json(self) -> None:
        fenced = (
            "Script ran on page and returned:\n```json\n"
            + json.dumps(
                {
                    "ok": True,
                    "_source": "xueqiu_browser_extract",
                    "kind": "posts",
                    "data": [
                        {
                            "id": 2001,
                            "user_id": 10,
                            "user": {"screen_name": "Spammer"},
                            "created_at": 1767225600000,
                            "text": "<p>Exact same copy-paste paragraph repeated across threads.</p>",
                            "like_count": 2,
                        },
                        {
                            "id": 2002,
                            "user_id": 10,
                            "user": {"screen_name": "Spammer"},
                            "created_at": 1767225700000,
                            "text": "<p>Exact same copy-paste paragraph repeated across threads.</p>",
                            "like_count": 0,
                        },
                    ],
                }
            )
            + "\n```\n"
        )
        parsed = xq.load_json_lenient(fenced)
        kind, items = xq.import_browser_json(parsed)
        filtered = xq.filter_items(kind, items)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["id"], "2001")

    def test_import_post_with_comments_rebalancing_and_errors(self) -> None:
        bundle = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "post_with_comments",
            "data": {
                "post": {"id": 555, "user_id": 12, "user": {"screen_name": "Writer"}, "title": "Deep Dive", "text": "<p>Main.</p>", "like_count": 88},
                "comments": [{"id": 901, "user": {"screen_name": "Bear"}, "text": "<p>Risk.</p>", "like_count": 19}],
            },
        }
        kind, data = xq.import_browser_json(bundle)
        self.assertEqual(kind, "post_with_comments")
        self.assertEqual(len(data["comments"]), 1)

        with self.assertRaises(xq.AuthError):
            xq.import_browser_json({"ok": False, "reason": "login_required"})
        with self.assertRaises(xq.GateError):
            xq.import_browser_json({"ok": False, "reason": "gated", "status": 403})

        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "export.json"
            sample.write_text(
                json.dumps({"list": [{"id": 777, "status": "success", "comment": "<p>Trim</p>", "rebalancing_histories": [{"stock_name": "腾讯", "stock_symbol": "00700", "prev_weight_adjusted": 15.0, "target_weight": 10.0, "price": 420.5}]}]}),
                encoding="utf-8",
            )
            out_md = Path(td) / "cube.md"
            self.assertEqual(xq.main(["render", str(sample), "--out", str(out_md)]), 0)
            self.assertIn("15.0%", out_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
