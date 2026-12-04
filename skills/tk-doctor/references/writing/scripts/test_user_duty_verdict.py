import json
from pathlib import Path
import unittest

from prose_lint import check


class UserDutyVerdictTest(unittest.TestCase):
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
