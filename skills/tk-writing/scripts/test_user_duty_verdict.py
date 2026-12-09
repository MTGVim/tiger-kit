import json
from pathlib import Path
import unittest

from prose_lint import check


class UserDutyVerdictTest(unittest.TestCase):
    def test_question_headings_and_table_headers(self):
        cases = [
            (".md", "# 가격 평가\n## 어디서 실행하는가 ###\n### **설치할까요?**\n"
             "실행하는지 | 쟁점 분석\n--- | ---\n"),
            (".html", "<h1>가격 평가</h1><h2>어디서 <em>실행하는가</em></h2>"
             "<table><tr><th>실행하는지</th><th>쟁점 분석</th></tr></table>"),
        ]
        for suffix, raw in cases:
            with self.subTest(suffix=suffix):
                findings = check(raw, suffix, [], "report", allowed_headings=["실행하는지"])
                self.assertEqual([f["rule"] for f in findings], ["question-form-heading"] * (2 if suffix == ".md" else 1))
                self.assertTrue(all(f["severity"] == "warning" for f in findings))

    def test_korean_heading_endings(self):
        cases = (
            (".md", "## 분석팀이 무엇을 받았나 ###\n## 조회 권한이 있나\n"
             "## 분류가 끝났나\n## 로그를 보면\n## 원천별 분류 결과"),
            (".html", "<h2>자료를 받았나</h2><h2>원천별 분류 결과</h2>"
             "<table><tr><th>접근 권한이 있나</th></tr></table>"),
        )
        for suffix, raw in cases:
            with self.subTest(suffix=suffix):
                findings = check(raw, suffix, [], "report")
                self.assertEqual(
                    [item["rule"] for item in findings],
                    ["question-form-heading"] * (4 if suffix == ".md" else 2),
                )
                self.assertTrue(all(item["severity"] == "warning" for item in findings))

    def test_quantity_judgment_warns_in_visible_prose_only(self):
        rules = json.loads(
            (Path(__file__).resolve().parent.parent / "assets/prose-rules.json").read_text(encoding="utf-8")
        )["rules"]
        cases = (
            (".md", "3명뿐입니다.\n전체 1,200 건 밖에 확인하지 못했습니다.\n"
             "무려 15개입니다.\n3명을 확인했습니다.\n> 4곳뿐\n`5명밖에`"),
            (".html", "<p>3곳 뿐입니다.</p><p>4곳입니다.</p>"
             "<blockquote>5곳뿐</blockquote><code>6곳뿐</code>"),
        )
        for suffix, raw in cases:
            with self.subTest(suffix=suffix):
                findings = check(raw, suffix, rules, "report")
                self.assertEqual(
                    [(item["rule"], item["severity"]) for item in findings],
                    [("quantity-judgment", "warning")] * (3 if suffix == ".md" else 1),
                )

    def test_status_verdicts_are_blocked(self):
        rules = json.loads(
            (Path(__file__).resolve().parent.parent / "assets/prose-rules.json").read_text(encoding="utf-8")
        )["rules"]
        for profile in ("prose", "report"):
            for phrase in ("지금 하실 일은 없어요.", "할 일은 없어요.", "할 일이 없습니다.", "할 일 없음"):
                with self.subTest(profile=profile, phrase=phrase):
                    self.assertTrue(any(
                        f["rule"] == "user-duty-verdict" and f["severity"] == "error"
                        for f in check(phrase, ".md", rules, profile)
                    ))
            for phrase in ("수정과 테스트를 마쳤습니다.", "브라우저 검증을 진행 중입니다.", "`할 일 없음`"):
                with self.subTest(profile=profile, phrase=phrase):
                    self.assertFalse(any(
                        f["rule"] == "user-duty-verdict"
                        for f in check(phrase, ".md", rules, profile)
                    ))


if __name__ == "__main__":
    unittest.main()
