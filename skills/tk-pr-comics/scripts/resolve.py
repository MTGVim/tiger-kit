"""Resolve GitHub PR clues without writing to GitHub."""

import argparse
import json
import re
import subprocess
import sys
from urllib.parse import urlencode


def api(endpoint):
    result = subprocess.run(
        ["gh", "api", endpoint], capture_output=True, text=True, timeout=60
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "GitHub 조회 실패")
    return json.loads(result.stdout)


def pages(endpoint):
    for n in range(1, 31):
        rows = api(
            endpoint + ("&" if "?" in endpoint else "?") + f"per_page=100&page={n}"
        )
        yield from rows
        if len(rows) < 100:
            return


def locate(clue, repo):
    clue = clue.strip()
    match = re.search(
        r"https://github\.com/([\w.-]+/[\w.-]+)/(pull|issues)/(\d+)", clue
    )
    if match:
        repo, kind, num = match.groups()
    else:
        ref = re.fullmatch(
            r"(?:(?:PR|issue|이슈)\s*)?(?:([\w.-]+/[\w.-]+))?#?(\d+)", clue, re.I
        )
        if ref and ref[1]:
            repo = ref[1]
        if not repo:
            repo = subprocess.check_output(
                [
                    "gh",
                    "repo",
                    "view",
                    "--json",
                    "nameWithOwner",
                    "-q",
                    ".nameWithOwner",
                ],
                text=True,
            ).strip()
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            raise ValueError("저장소는 owner/repo 형식입니다.")
        if not ref:
            query = urlencode({"q": f"repo:{repo} is:pr in:title {clue}"})
            hits = api("search/issues?" + query)
            if hits["total_count"] != 1:
                raise ValueError(
                    "제목으로 한 건을 특정할 수 없습니다. "
                    + str([x["html_url"] for x in hits["items"][:6]])
                )
            return hits["items"][0]["html_url"]
        num = ref[2]
        kind = "issues"
    if kind == "pull" or "pull_request" in api(f"repos/{repo}/issues/{num}"):
        return f"https://github.com/{repo}/pull/{num}"
    candidates = set()
    for event in pages(f"repos/{repo}/issues/{num}/timeline"):
        issue = (event.get("source") or {}).get("issue") or {}
        if issue.get("pull_request"):
            candidates.add(issue["html_url"])
    for item in api(
        "search/issues?" + urlencode({"q": f'repo:{repo} is:pr in:body "#{num}"'})
    )["items"]:
        if re.search(rf"(?<![\w/])#{num}\b", item.get("body") or ""):
            candidates.add(item["html_url"])
    if not candidates:
        raise ValueError("이슈에서 연결된 PR을 찾지 못했습니다.")
    # A mention alone cannot establish that a PR implements the issue.
    return {
        "issue": f"https://github.com/{repo}/issues/{num}",
        "candidates": sorted(candidates),
    }


def resolve(clue, repo):
    url = locate(clue, repo)
    if isinstance(url, dict):
        return url
    m = re.fullmatch(r"https://github.com/([\w.-]+/[\w.-]+)/pull/(\d+)", url)
    if not m:
        raise ValueError("GitHub PR 주소를 확인하세요.")
    endpoint = f"repos/{m[1]}/pulls/{m[2]}"
    pr = api(endpoint)
    files = [
        {k: f.get(k) for k in ("filename", "status", "patch")}
        for f in pages(endpoint + "/files")
    ]
    return dict(
        url=url,
        title=pr["title"],
        body=pr["body"],
        base=pr["base"]["sha"],
        head=pr["head"]["sha"],
        files=files,
        incomplete=len(files) != pr["changed_files"]
        or any(f["patch"] is None for f in files),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("clue")
    p.add_argument("--repo")
    a = p.parse_args()
    try:
        print(json.dumps(resolve(a.clue, a.repo), ensure_ascii=False))
    except (ValueError, subprocess.SubprocessError, OSError) as e:
        sys.exit(str(e))
