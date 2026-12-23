"""Run pr_verify.main against canned gh responses."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from unittest import mock

import pr_verify

BODY = "요약\n\n[ABC-1] 수정"


def run(*flags, base="feature/a", stack=None, parents=(), body=BODY):
    def gh(*args):
        if args[0] == "api":
            pull = {"base": {"repo": {"default_branch": "main"}}}
            return {**pull, "stack": stack} if stack else pull  # GitHub omits the key without a stack
        if args[1] == "list":
            return list(parents)
        return {"url": "u", "state": "OPEN", "headRefOid": "s", "baseRefName": base,
                "isDraft": False, "title": "t", "body": body}
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as file:
        file.write(BODY + "\n")
        file.flush()
        argv = ["pr_verify", "--repo=o/r", "--number=2", "--head=s", f"--base={base}", "--state=ready",
                "--title=t", f"--body-file={file.name}", *flags]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), mock.patch.object(pr_verify, "gh", gh), \
                contextlib.redirect_stdout(out):
            code = pr_verify.main()
    result = json.loads(out.getvalue())
    return code, [row["field"] for row in result["problems"]], result.get("appended_references")


class PrVerify(unittest.TestCase):
    def test_stack(self):
        parent = [{"number": 1, "isCrossRepository": False}]
        self.assertEqual(run(parents=parent), (1, ["stack"], None))
        self.assertEqual(run("--allow-unstacked", parents=parent), (0, [], None))
        self.assertEqual(run(parents=parent, stack={"number": 3, "base": {"ref": "main"}}), (0, [], None))
        self.assertEqual(run(parents=parent, stack={"number": 3, "base": {"ref": "feature/a"}}), (1, ["stack"], None))
        self.assertEqual(run(base="main", parents=parent), (0, [], None))
        self.assertEqual(run(base="release/1"), (0, [], None))
        self.assertEqual(run(parents=[{"number": 1, "isCrossRepository": True}]), (0, [], None))

    def test_appended_reference_definitions(self):
        link = "[ABC-1]: https://jira.example/browse/ABC-1?atlOrigin=x"
        self.assertEqual(run(base="main", body=f"{BODY}\r\n\r\n{link}\r\n"), (0, [], [link]))
        for changed in (f"{BODY}\n\n{link}\n추가 문장", f"{BODY}!\n\n{link}", f"{link}\n\n{BODY}",
                        f"{BODY}\n\n[^1]: https://example.com", f"{BODY} {link}"):
            self.assertEqual(run(base="main", body=changed), (1, ["body"], None), changed)


if __name__ == "__main__":
    unittest.main()
