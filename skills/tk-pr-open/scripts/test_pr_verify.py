"""Run pr_verify.main against canned gh responses."""
import contextlib
import io
import json
from pathlib import Path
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

    def test_attachments(self):
        one, two, clip = (f"https://github.com/user-attachments/assets/{n}" for n in (1, 2, 3))
        old = "![old](https://github.com/user-attachments/assets/0)"
        sent = f"{old}\n\n![A -> B](./a.png)\n\n![둘](b.png)\n\n![](./c.mp4)"
        done = f"{old}\n\n![A -> B]({one})\n\n![둘]({two})\n\n{clip}"
        width = done.replace(f"![A -> B]({one})", f'<img src="{one}" width="380" alt="A -> B">')
        stored = {one: b"a", two: b"b", clip: b"c"}
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder, name) for name in ("a.png", "b.png", "c.mp4")]
            for path, data in zip(paths, (b"a", b"b", b"c")):
                path.write_bytes(data)
            approved = Path(folder, "body.md")

            def check(remote, names=paths, body=sent):
                approved.write_text(body, encoding="utf-8")
                return run("--base=main", f"--body-file={approved}", *(f"--attach={p}" for p in names),
                           base="main", body=remote)[:2]

            with mock.patch.object(pr_verify, "download", stored.__getitem__):
                self.assertEqual(check(done), (0, []))
                self.assertEqual(check(width), (0, []))
                self.assertEqual(check(f"![A -> B]({one})", paths[:1], "![A -> B](a.png)"), (0, []))
                self.assertEqual(check(width.replace('alt="A -> B"', 'alt="다른 설명"')), (1, ["body"]))
                self.assertEqual(check(done + "\n추가"), (1, ["body"]))
                # gh appends a file the body never names.
                self.assertEqual(check(f"요약\n\n![a.png]({one})", paths[:1], "요약"), (1, ["body", "attachment"]))
                # One upload missing, a tag without width, another picture's tag and a video link.
                self.assertEqual(check(f"![A -> B]({one})\n![둘](b.png)", paths[:2], "![A -> B](a.png)\n![둘](b.png)"),
                                 (1, ["attachment"]))
                self.assertEqual(check(width.replace(' width="380"', "")), (1, ["body"]))
                other = '<img src="https://example.com/o.png" width="10" alt="o">\n![둘](b.png)'
                self.assertEqual(check(other.replace("b.png", two), paths[1:2], other), (0, []))
                self.assertEqual(check(f"[영상]({clip})", paths[2:], "[영상](c.mp4)"), (0, []))
                stored[two] = b"other"
                self.assertEqual(check(done), (1, ["attachment"]))

    def test_appended_reference_definitions(self):
        link = "[ABC-1]: https://jira.example/browse/ABC-1?atlOrigin=x"
        self.assertEqual(run(base="main", body=f"{BODY}\r\n\r\n{link}\r\n"), (0, [], [link]))
        for changed in (f"{BODY}\n\n{link}\n추가 문장", f"{BODY}!\n\n{link}", f"{link}\n\n{BODY}",
                        f"{BODY}\n\n[^1]: https://example.com", f"{BODY} {link}"):
            self.assertEqual(run(base="main", body=changed), (1, ["body"], None), changed)


if __name__ == "__main__":
    unittest.main()
