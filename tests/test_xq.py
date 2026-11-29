import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "skills" / "xueqiu-social-toolkit" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import xq  # noqa: E402


class TestParsingAndNormalization(unittest.TestCase):
    def test_parse_xueqiu_urls_and_identifiers(self) -> None:
        s = xq.parse_xueqiu_url("https://xueqiu.com/S/SH600519")
        self.assertEqual(s["symbol"], "SH600519")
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
        self.assertEqual(bare["page_url"], "https://xueqiu.com/S/SH600519")

    def test_normalize_symbol(self) -> None:
        self.assertEqual(xq.normalize_symbol("600519"), "SH600519")
        self.assertEqual(xq.normalize_symbol("000001"), "SZ000001")
        self.assertEqual(xq.normalize_symbol("300750"), "SZ300750")
        self.assertEqual(xq.normalize_symbol("688981"), "SH688981")
        self.assertEqual(xq.normalize_symbol("430047"), "BJ430047")
        self.assertEqual(xq.normalize_symbol("600519.SH"), "SH600519")
        self.assertEqual(xq.normalize_symbol("700.HK"), "00700")
        self.assertEqual(xq.normalize_symbol("aapl"), "AAPL")
        self.assertEqual(xq.normalize_symbol("https://xueqiu.com/S/SZ002594"), "SZ002594")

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

    def test_build_js_stock_posts(self) -> None:
        spec = self._run_build_js_json(["stock-posts", "600519", "--sort", "reply", "--pages", "2"])
        self.assertEqual(spec["page_url"], "https://xueqiu.com/S/SH600519")
        self.assertEqual(spec["opts"]["symbol"], "SH600519")
        self.assertEqual(spec["opts"]["sort"], "reply")
        self.assertEqual(spec["opts"]["pages"], 2)
        self.assertIn("async function xqExtract", spec["script"])
        self.assertIn("return await xqExtract(", spec["script"])

    def test_build_js_user_post_search_cube(self) -> None:
        u = self._run_build_js_json(["user-posts", "https://xueqiu.com/u/8152922548"])
        self.assertEqual(u["page_url"], "https://xueqiu.com/u/8152922548")
        self.assertEqual(u["opts"]["userId"], "8152922548")

        p = self._run_build_js_json(["post", "https://xueqiu.com/8152922548/298765432", "--include-comments"])
        self.assertEqual(p["page_url"], "https://xueqiu.com/8152922548/298765432")
        self.assertTrue(p["opts"]["includeComments"])

        s = self._run_build_js_json(["search-posts", "出海 产能", "--symbol", "300750"])
        self.assertEqual(s["page_url"], "https://xueqiu.com/S/SZ300750")
        self.assertEqual(s["opts"]["query"], "出海 产能")
        self.assertEqual(s["opts"]["symbol"], "SZ300750")

        c = self._run_build_js_json(["cube-rebalancing", "zh123456"])
        self.assertEqual(c["page_url"], "https://xueqiu.com/P/ZH123456")
        self.assertEqual(c["opts"]["cubeSymbol"], "ZH123456")


class TestRenderAndFilters(unittest.TestCase):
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
                    "created_at": 1767225600000,  # 2026-01-01 08:00 CST
                    "title": "Q4 Margin Analysis",
                    "text": "<p>Strong cash flow for $贵州茅台(SH600519)$.</p>",
                    "like_count": 25,
                    "reply_count": 7,
                    "retweet_count": 3,
                },
                # Duplicate ID should be removed
                {
                    "id": 1001,
                    "user_id": 42,
                    "user": {"id": 42, "screen_name": "ValueInvestor"},
                    "created_at": 1767225600000,
                    "text": "<p>Duplicate</p>",
                    "like_count": 25,
                },
                # Bare repost should be dropped with --original-only
                {
                    "id": 1002,
                    "user_id": 50,
                    "user": {"id": 50, "screen_name": "Reposter"},
                    "created_at": 1767225600000,
                    "text": "转发",
                    "like_count": 10,
                    "retweeted_status": {"id": 999, "user_id": 7, "text": "<p>Original</p>"},
                },
                # Low likes should be dropped with --min-likes 5
                {
                    "id": 1003,
                    "user_id": 99,
                    "user": {"id": 99, "screen_name": "Noise"},
                    "created_at": 1767225600000,
                    "text": "<p>Noise post</p>",
                    "like_count": 1,
                },
                # Older than --since 2026-01-01 should be dropped
                {
                    "id": 1004,
                    "user_id": 88,
                    "user": {"id": 88, "screen_name": "OldAuthor"},
                    "created_at": 1735689600000,  # 2025-01-01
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
        md = xq.render_posts_md(filtered, "Test Heading")
        self.assertIn("Q4 Margin Analysis", md)
        self.assertIn("https://xueqiu.com/42/1001", md)

    def test_import_post_with_comments_and_error_envelopes(self) -> None:
        bundle = {
            "ok": True,
            "_source": "xueqiu_browser_extract",
            "kind": "post_with_comments",
            "data": {
                "post": {
                    "id": 555,
                    "user_id": 12,
                    "user": {"screen_name": "ColumnWriter"},
                    "created_at": 1767225600000,
                    "title": "Deep Dive",
                    "text": "<p>Main thesis.</p>",
                    "like_count": 88,
                },
                "comments": [
                    {
                        "id": 901,
                        "user": {"screen_name": "BearAnalyst"},
                        "created_at": 1767229200000,
                        "text": "<p>Watch receivables growth.</p>",
                        "like_count": 19,
                    }
                ],
            },
        }
        kind, data = xq.import_browser_json(bundle)
        self.assertEqual(kind, "post_with_comments")
        self.assertEqual(data["post"]["title"], "Deep Dive")
        self.assertEqual(len(data["comments"]), 1)

        with self.assertRaises(xq.AuthError):
            xq.import_browser_json({"ok": False, "reason": "login_required"})
        with self.assertRaises(xq.GateError):
            xq.import_browser_json({"ok": False, "reason": "gated", "status": 403})

    def test_import_rebalancing_json(self) -> None:
        raw = {
            "list": [
                {
                    "id": 777,
                    "status": "success",
                    "created_at": 1767225600000,
                    "comment": "<p>Trimming after rally</p>",
                    "rebalancing_histories": [
                        {
                            "stock_name": "腾讯控股",
                            "stock_symbol": "00700",
                            "prev_weight_adjusted": 15.0,
                            "target_weight": 10.0,
                            "price": 420.5,
                        }
                    ],
                }
            ]
        }
        kind, items = xq.import_browser_json(raw)
        self.assertEqual(kind, "rebalancing")
        md = xq.render_rebalancing_md(items, "Cube ZH123456")
        self.assertIn("Trimming after rally", md)
        self.assertIn("15.0%", md)
        self.assertIn("10.0%", md)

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

    def test_cli_render_and_import_json_alias(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sample = Path(td) / "export.json"
            sample.write_text(
                json.dumps(
                    {
                        "comments": [
                            {
                                "id": 1,
                                "user": {"screen_name": "Critic"},
                                "created_at": 1767225600000,
                                "text": "<p>Check capex guidance</p>",
                                "like_count": 12,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            out_md = Path(td) / "out.md"
            rc = xq.main(["render", str(sample), "--min-likes", "5", "--out", str(out_md)])
            self.assertEqual(rc, 0)
            content = out_md.read_text(encoding="utf-8")
            self.assertIn("Critic", content)
            self.assertIn("Check capex guidance", content)

            # Backwards-compatible alias `import-json`
            out_md2 = Path(td) / "out2.md"
            rc2 = xq.main(["import-json", str(sample), "--out", str(out_md2)])
            self.assertEqual(rc2, 0)


if __name__ == "__main__":
    unittest.main()
