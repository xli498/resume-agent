"""Regression checks for the browser workbench, without browser dependencies."""
import unittest
from unittest.mock import patch

import pymupdf

import pdf_export
from claim_ledger import match_coverage
from resume_ui import page
from workflow import run_python_workflow


class WorkbenchTests(unittest.TestCase):
    def test_distinct_storage_notices(self):
        self.assertIn("服务内存", page())
        self.assertNotIn("服务内存", page(persistent=True))
        self.assertIn("SQLite", page(persistent=True))
        for marker in ("<!--STYLE-->", "<!--SCRIPT-->", "<!--ART-->", "{{privacy}}"):
            self.assertNotIn(marker, page())

    def test_match_scores_use_the_actual_matrix(self):
        r = run_python_workflow("林一\n求职意向\nPython\n技能证书\nSQL", "要求：熟悉 Python、SQL")
        self.assertEqual(r["match_coverage"]["weighted_coverage"], 50)
        types = {row["requirement"]: row["match_type"] for row in r["analysis"]["requirements"]}
        self.assertEqual(types, {"SQL": "direct", "Python": "none"})
        self.assertEqual(match_coverage([{"level": "待补证据"}])["weighted_coverage"], 30)

    def test_interview_questions_keep_business_metrics(self):
        r = run_python_workflow(
            "林一\n13800000000\n教育背景\n2023.09—2027.06\n工作经历\n2025年6月交付 8 个项目",
            "岗位要求：项目交付",
        )
        self.assertIn("13800000000", str(r["claims"]))
        qs = str(r["dig_questions"]) + str(r["interview_defense"])
        for token in ["13800000000", "2023.09", "2027.06", "「2025年」"]:
            self.assertNotIn(token, qs)
        self.assertIn("「8」", qs)

    def test_readable_pdf_with_no_server_fonts(self):
        text = "# 林一\n## 项目经历\n- " + "数据分析" * 700
        with patch.object(pdf_export, "FONT_REGULAR", "missing-regular.otf"), \
                patch.object(pdf_export, "FONT_BOLD", "missing-bold.otf"):
            result = pdf_export.render_pdf(text)
        self.assertEqual(pdf_export.verify_pdf(result, text), [])
        with pymupdf.open(stream=result, filetype="pdf") as doc:
            self.assertGreater(len(doc), 1)
            content = "".join(pg.get_text() for pg in doc).replace("\n", "")
            self.assertIn("林一", content)
            self.assertEqual(content.count("数据分析"), 700)
