#!/usr/bin/env python3
"""Maintain the progressive audit ledger for one Git repository."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import urlparse


AXES = ("bugs", "security", "perf", "tests", "arch", "deps", "docs", "policy", "usability")
SEVERITY = ("low", "medium", "high", "critical")
QUEUED = {"pending", "unverified"}
PLAN_QUEUES = {"verification": "queue", "tracker": "tracker_queue", "stale": "stale_items"}
VERDICTS = {"confirmed", "rejected", "uncertain", "unverified"}
MAX_CELL_FILES = 8


class LedgerError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise LedgerError(message)


def git(repo, *args):
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", repo, *args], capture_output=True, check=False,
    )
    if result.returncode:
        raise LedgerError(f"Git {args[0]} failed. {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def load_state_helper():
    owner = Path(__file__).absolute().parents[2] / "tk-ask-repo"
    manifest = (owner / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
    require(len(manifest) == 3 and "name: tk-ask-repo" in manifest[1].splitlines(),
            "Expected the installed tk-ask-repo skill beside tk-audit.")
    script = owner / "scripts" / "worktree_state.py"
    require(script.is_file(), "The installed tk-ask-repo skill is missing worktree_state.py.")
    spec = importlib.util.spec_from_file_location("audit_worktree_state", script)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


def primary_checkout(repo):
    first = git(repo, "worktree", "list", "--porcelain", "-z").split(b"\0", 1)[0]
    require(first.startswith(b"worktree "), "Git did not report the primary checkout.")
    main = Path(os.fsdecode(first[len(b"worktree "):])).resolve(strict=True)
    dirs = [git(path, "rev-parse", "--path-format=absolute", "--git-common-dir") for path in (repo, main)]
    require(dirs[0] == dirs[1], "The primary checkout belongs to another repository.")
    require(git(main, "rev-parse", "--is-bare-repository").strip() == b"false",
            "The audit ledger needs a primary checkout with a working tree.")
    return main


def verify_base(repo, ref, commit):
    require(re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit),
            "Pass a full commit object ID to --commit.")
    active_ref = ref or os.fsdecode(git(repo, "symbolic-ref", "refs/remotes/origin/HEAD")).strip()
    require(active_ref.startswith("refs/remotes/origin/") and active_ref != "refs/remotes/origin/HEAD",
            "Pass an origin remote-tracking branch ref.")
    git(repo, "check-ref-format", active_ref)
    actual = git(repo, "rev-parse", "--verify", active_ref + "^{commit}").decode("ascii").strip()
    require(actual == commit, "The remote-tracking ref has moved. Plan again with its current commit.")
    return active_ref


def pin_base(repo):
    """Resolve origin's default branch, fetch it and require the tracking ref to match."""
    branch = sha = None
    for line in os.fsdecode(git(repo, "ls-remote", "--symref", "origin", "HEAD")).splitlines():
        target, _, name = line.partition("\t")
        if name != "HEAD":
            continue
        if target.startswith("ref: refs/heads/"):
            branch = target[len("ref: refs/heads/"):]
        elif re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", target):
            sha = target
    require(branch and sha, "origin did not report its default branch and commit.")
    ref = f"refs/remotes/origin/{branch}"
    git(repo, "check-ref-format", ref)
    git(repo, "fetch", "--quiet", "--no-tags", "origin", f"+refs/heads/{branch}:{ref}")
    actual = git(repo, "rev-parse", "--verify", ref + "^{commit}").decode("ascii").strip()
    require(actual == sha, "origin moved during the fetch. Pin the base again.")
    return {"branch": branch, "commit": sha, "ref": ref}


def tree_blobs(repo, commit):
    files = {}
    for row in git(repo, "ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
        if not row:
            continue
        header, path = row.split(b"\t", 1)
        mode, _, oid = header.split()
        if mode in {b"100644", b"100755"}:
            files[os.fsdecode(path)] = oid.decode("ascii")
    return files


def state_root(helper, main, *, create=False):
    identity = helper.identity(main)
    root = helper.local_state_root(identity["worktree"], is_git=True, create=create)
    if create:
        with helper.exclusive(root / helper.WRITER_LOCK):
            helper.initialize_local_workspace(root, identity)
    else:
        helper.local_workspace_metadata(root, identity)
        helper.local_ignore(root)
    return root


def ledger_path(helper, root, axis, *, create=False):
    directory = root / "audit"
    helper.checked_directory(directory, create=create, private=True)
    return directory / ("ledger.json" if axis == "bugs" else f"{axis}.json")


def read_saved(helper, path, axis):
    state = helper.read_json(path)
    require(isinstance(state, dict) and type(state.get("version")) is int and state["version"] == 1
            and all(isinstance(state.get(key), dict) for key in ("coverage", "items")),
            f"Unsupported or invalid audit ledger at {path}.")
    require(state.setdefault("axis", "bugs") == axis, "Ledger axis mismatch.")
    return state


def read_ledger(helper, path, ref, axis):
    if helper.info(path) is None:
        return {"version": 1, "axis": axis, "ref": ref, "coverage": {}, "items": {}}
    state = read_saved(helper, path, axis)
    require(state.get("ref") == ref, f"The audit ledger is bound to {state.get('ref')}.")
    return state


def string(value, name):
    require(isinstance(value, str) and value.strip(), f"{name} must be a nonempty string.")
    return value


def array(value, name):
    require(isinstance(value, list), f"{name} must be an array.")
    return value


def names(value, name):
    return list(dict.fromkeys(string(entry, name) for entry in array(value, name)))


def object_value(value, name):
    require(isinstance(value, dict), f"{name} must be an object.")
    return value


def evidence_location(value, blobs):
    location = object_value(value, "location")
    path = string(location.get("path"), "location.path")
    line = location.get("line")
    require(path in blobs and type(line) is int and line > 0,
            "A location needs a tracked regular file and a positive line number.")
    return {"path": path, "line": line}


def changed_paths(snapshot, blobs):
    for path, oid in snapshot.items():
        if blobs.get(path) != oid:
            yield path, "missing" if path not in blobs else "added" if oid is None else "changed"


def stale(snapshot, blobs):
    return any(changed_paths(snapshot, blobs))


def scope_files(payload, blobs):
    files = names(payload["files"], "files") if "files" in payload else sorted(blobs)
    require(all(path in blobs for path in files), "files must contain paths of regular files in the pinned tree.")
    return files


def entry_view(item, blobs):
    return {**item, "evidence_state": "stale" if stale(item["snapshot"], blobs) else "current"}


def fold_observations(item):
    fields = ("title", "severity", "evidence", "repro", "fix", "location", "evidence_files", "commit")
    current = json.dumps({key: item[key] for key in fields}, sort_keys=True)
    folded = []
    for observation in item["observations"]:
        finding = object_value(observation, "observation").copy()
        require("same_as_item" not in finding, "Unexpected same_as_item in stored observation.")
        lens = finding.pop("lens")
        if json.dumps(finding, sort_keys=True) == current:
            folded.append({"lens": lens, "same_as_item": True})
        else:
            folded.append(observation)
    item["observations"] = folded


def plan(state, payload, blobs, commit, *, workload=None, stale_paths=False):
    files = scope_files(payload, blobs)
    file_set = set(files)
    lenses = names(payload.get("lenses", []), "lenses")
    require(lenses, "Pass at least one lens.")
    refresh = set(names(payload.get("refresh", []), "refresh"))
    exclude = set(names(payload.get("exclude", []), "exclude"))
    exclude_tracker = set(names(payload.get("exclude_tracker", []), "exclude_tracker"))
    exclude_stale = set(names(payload.get("exclude_stale", []), "exclude_stale"))
    requested = names(payload.get("ids", []), "ids")
    require(all(key in state["items"] for key in requested), "ids must name existing audit items.")
    scoped = [
        item for item in state["items"].values()
        if "files" not in payload or item["location"]["path"] in file_set
        or item["observations"][-1]["location"]["path"] in file_set
    ]
    current = []
    stale_items = []
    for item in scoped:
        if stale(item["snapshot"], blobs):
            if item["id"] not in exclude_stale:
                stale_items.append(item)
            refresh.add(item["location"]["path"])
            refresh.add(item["observations"][-1]["location"]["path"])
        else:
            current.append(item)
    limit = payload.get("limit", 3)
    require(type(limit) is int and 0 <= limit <= 3, "limit must be an integer between 0 and 3.")
    if stale_paths:
        require("ids" not in payload, "--stale-paths does not select individual ids.")
        return {
            "previous_commit": state.get("last_commit"), "commit": commit, "ref": state["ref"],
            "stale_paths": [
                {"id": item["id"], "paths": dict(changed_paths(item["snapshot"], blobs))}
                for item in stale_items
            ],
        }
    cells = defaultdict(list)
    covered = set()
    pairs = 0
    remaining = set()
    remaining_pairs = 0

    for lens in lenses:
        for path in files:
            visit = state["coverage"].get(lens, {}).get(path)
            if visit is not None and not stale(visit["snapshot"], blobs) and (
                path not in refresh or visit["commit"] == commit
            ):
                covered.add(path)
                pairs += 1
                continue
            remaining.add(path)
            remaining_pairs += 1
            # Stale files and known consumers take priority over first visits.
            priority = 0 if visit is not None or path in refresh else 1
            cells[priority, lens, str(PurePosixPath(path).parent)].append(path)

    batches = [
        {"lens": lens, "files": group[start:start + MAX_CELL_FILES]}
        for (_, lens, _), group in sorted(cells.items())
        for start in range(0, len(group), MAX_CELL_FILES)
    ]
    pending = [item for item in current if item["status"] in QUEUED and item["id"] not in exclude]
    order = sorted(pending, key=lambda item: (
        SEVERITY.index(item["severity"]) * -1, item["id"],
    ))
    oldest = min(pending, key=lambda item: item["id"], default=None)
    queue = ([oldest] if oldest else []) + [item for item in order if item is not oldest]
    tracker_queue = [
        item for item in current if item["status"] == "confirmed" and item["resolution"] == "open"
        and item["tracker"]["state"] in {"unchecked", "unavailable"} and item["id"] not in exclude_tracker
    ]
    statuses = Counter(item["status"] for item in current)
    statuses["stale"] = len(scoped) - len(current)
    if workload is not None:
        # Collect before the seven-item detail limit, after each plan's exclusions.
        for group, entries in (("queue", queue), ("tracker_queue", tracker_queue), ("stale_items", stale_items)):
            workload[group].update(item["id"] for item in entries)
    return {
        "previous_commit": state.get("last_commit"),
        "commit": commit, "ref": state["ref"], "cells": batches[:limit],
        "queue": [entry_view(item, blobs) for item in queue[:7]],
        "tracker_queue": [entry_view(item, blobs) for item in tracker_queue[:7]],
        "stale_items": [entry_view(item, blobs) for item in stale_items[:7]],
        "known": [{"id": item["id"], "revision": item["revision"], "title": item["title"],
                   "location": item["location"], "status": item["status"]} for item in scoped],
        "items": [entry_view(state["items"][key], blobs) for key in requested],
        "statistics": {
            "files": len(files), "files_reached": len(covered),
            "pairs": len(files) * len(lenses), "pairs_covered": pairs,
            "remaining_files": len(remaining), "remaining_pairs": remaining_pairs,
            "remaining_cells": len(batches), "verification_queue": len(queue),
            "tracker_queue": len(tracker_queue), "remaining_stale": len(stale_items),
            "statuses": dict(statuses),
        },
    }


def plan_workload(state, payload, blobs, commit, *, with_cells=False):
    require(payload.keys() == {"plans"}, "--workload expects only plans.")
    plans = array(payload["plans"], "plans")
    require(plans, "Pass at least one plan.")
    groups = {key: set() for key in ("queue", "tracker_queue", "stale_items")}
    stats = []
    cells = []
    for request in plans:
        request = object_value(request, "plan")
        require(request.keys() <= {"files", "lenses", "refresh", "limit", "exclude", "exclude_tracker",
                                   "exclude_stale"}, "Pass only planning fields for the selected axis.")
        result = plan(state, request, blobs, commit, workload=groups)
        stats.append(result["statistics"])
        if with_cells:
            cells.append(result["cells"])
    return {
        "previous_commit": state.get("last_commit"), "commit": commit, "ref": state["ref"],
        "statistics": stats, "ids": {key: sorted(ids) for key, ids in groups.items()},
        "counts": {key: len(ids) for key, ids in groups.items()},
        **({"cells": cells} if with_cells else {}),
    }


def new_finding(candidate, blobs):
    fields = ("title", "severity", "evidence", "repro", "fix")
    finding = {key: string(candidate.get(key), key) for key in fields}
    require(finding["severity"] in SEVERITY, "Unsupported severity.")
    finding["location"] = evidence_location(candidate.get("location"), blobs)
    finding["evidence_files"] = names(candidate.get("evidence_files", []), "evidence_files")
    return finding


def record(state, payload, blobs, commit):
    lens = string(payload.get("lens"), "lens")
    visits = state["coverage"].setdefault(lens, {})
    for read in array(payload.get("inspected"), "inspected"):
        read = object_value(read, "inspection")
        path = string(read.get("path"), "inspection.path")
        require(path in blobs, "Coverage requires a regular file in the pinned tree.")
        dependencies = names(read.get("dependencies", []), "dependencies")
        previous_visit = visits.get(path)
        if previous_visit and previous_visit["commit"] == commit:
            dependencies.extend(previous_visit["snapshot"])
        visits[path] = {
            "commit": commit, "snapshot": {key: blobs.get(key) for key in [path, *dependencies]},
        }
    items = state["items"]
    observations = {
        json.dumps(observation, sort_keys=True): key
        for key, item in items.items() for observation in item["observations"]
    }
    result = []
    for value in array(payload.get("candidates"), "candidates"):
        candidate = object_value(value, "candidate")
        finding = new_finding(candidate, blobs)
        path = finding["location"]["path"]
        same_as = candidate.get("same_as")
        if same_as is not None:
            require(isinstance(same_as, str) and same_as in items, "same_as must name a known audit ID.")
        snapshot = {file: blobs.get(file) for file in [path, *finding["evidence_files"]]}
        observation = {**finding, "lens": lens, "commit": commit}
        observation_key = json.dumps(observation, sort_keys=True)
        owner = observations.get(observation_key)
        require(not same_as or not owner or same_as == owner, "Observation belongs to a different audit ID.")
        prefix = "BUG" if state["axis"] == "bugs" else state["axis"].upper()
        issue_id = same_as or owner or f"AUD-{prefix}-{len(items) + 1:06d}"
        previous = items.get(issue_id)
        new_observation = previous is None or observation not in previous["observations"]
        changed = previous and any(previous["observations"][-1][key] != value
                                   for key, value in finding.items())
        reopened = previous is None or stale(previous["snapshot"], blobs) or (new_observation and changed)
        if reopened:
            history = previous["history"] if previous else []
            if previous:
                history.append({key: previous[key] for key in (
                    "commit", "status", "resolution", "snapshot", "votes", "tracker", "resolved_by",
                )})
                if "archived_by" in previous:
                    history[-1]["archived_by"] = previous["archived_by"]
            item = {
                **finding, "id": issue_id, "revision": 1 if not previous else previous["revision"] + 1,
                "commit": commit, "status": "pending", "resolution": "open", "snapshot": snapshot,
                "votes": [], "tracker": {"state": "unchecked"}, "resolved_by": None,
                "observations": previous["observations"] if previous else [], "history": history,
            }
            items[issue_id] = item
        else:
            item = previous
        if reopened or new_observation:
            item["observations"].append(observation)
        observations[observation_key] = issue_id
        result.append(issue_id)
    return {"ids": list(dict.fromkeys(result))}


def selected(state, payload):
    key = string(payload.get("id"), "id")
    item = state["items"].get(key)
    require(item is not None, f"Unknown audit ID {key}.")
    revision = payload.get("revision")
    require(type(revision) is int and revision == item["revision"],
            "The audit item has changed. Plan again to read the latest revision.")
    return item


def ballot_result(votes):
    counts = Counter(entry["verdict"] for entry in votes if entry["verdict"] != "unverified")
    initial = [entry for entry in votes if entry["perspective"] in {1, 2}]
    third_required = (
        len(initial) < 2 or len({entry["verdict"] for entry in initial}) > 1
        or any(entry.get("severity") in SEVERITY[1:] for entry in initial)
        or any(entry["verdict"] == "unverified" for entry in initial)
    )
    third_valid = any(v["perspective"] == 3 and v["verdict"] != "unverified" for v in votes)
    if sum(counts.values()) < 2 or (third_required and not third_valid):
        return "unverified"
    elif counts["confirmed"] >= 2:
        return "confirmed"
    elif counts["rejected"] >= 2:
        return "rejected"
    else:
        return "uncertain"


def vote(state, payload, blobs, commit):
    item = selected(state, payload)
    require(item["status"] in QUEUED and not stale(item["snapshot"], blobs),
            "Vote on a current queued item. A stale item needs fresh discovery.")
    # A retry uses the discovery evidence and the current ballots only.
    source = item["observations"][-1]
    item["snapshot"] = {p: blobs.get(p) for p in [source["location"]["path"], *source["evidence_files"]]}
    votes = []
    perspectives = set()
    voters = set()
    for value in array(payload.get("votes"), "votes"):
        ballot = object_value(value, "ballot")
        perspective = ballot.get("perspective")
        voter = string(ballot.get("voter"), "voter")
        require(type(perspective) is int and perspective in {1, 2, 3} and perspective not in perspectives
                and voter not in voters, "Use distinct voters and distinct perspectives (1, 2, 3).")
        perspectives.add(perspective)
        voters.add(voter)
        verdict = string(ballot.get("verdict"), "verdict")
        require(verdict in VERDICTS, "Unsupported verdict.")
        entry = {"perspective": perspective, "voter": voter, "verdict": verdict}
        if verdict != "unverified":
            entry["reason"] = string(ballot.get("reason"), "reason")
            entry["severity"] = ballot.get("severity", item["severity"])
            require(entry["severity"] in SEVERITY, "Unsupported ballot severity.")
        if verdict in {"confirmed", "rejected"} or "location" in ballot:
            entry["location"] = evidence_location(ballot.get("location"), blobs)
        entry["evidence_files"] = names(ballot.get("evidence_files", []), "evidence_files")
        if verdict == "unverified":
            votes.append(entry)
            continue
        for path in entry["evidence_files"]:
            item["snapshot"][path] = blobs.get(path)
        if "location" in entry:
            path = entry["location"]["path"]
            item["snapshot"][path] = blobs[path]
        if verdict == "confirmed":
            for field in ("repro", "fix"):
                if field in ballot:
                    entry[field] = string(ballot[field], field)
        votes.append(entry)

    status = ballot_result(votes)
    if status == "confirmed":
        supporting = [v for v in votes if v["verdict"] == status]
        disputed = []
        for field in ("severity", "location", "repro", "fix"):
            values = [v.get(field, item[field]) for v in supporting]
            agreed = next((v for v in values if values.count(v) >= 2), None)
            if agreed is None:
                disputed.append(field)
            else:
                item[field] = agreed
        item["disputed"] = disputed
    item["votes"].append({"commit": commit, "ballots": votes, "result": status})
    item["status"] = status
    item["revision"] += 1
    return entry_view(item, blobs)


def tracker_details(payload, commit):
    status = string(payload.get("state"), "state")
    require(status in {"matched", "not_found", "unavailable"}, "Unsupported tracker state.")
    tracker = {"state": status, "commit": commit}
    if status == "matched":
        url = urlparse(string(payload.get("url"), "url"))
        require(url.scheme in {"http", "https"} and url.hostname and not url.username and not url.password,
                "Use an HTTP(S) ticket URL without credentials.")
        tracker.update(url=url.geturl(), ticket_state=string(payload.get("ticket_state"), "ticket_state"),
                       match=string(payload.get("match"), "match"))
        if "regression_evidence" in payload:
            tracker["regression_evidence"] = string(payload["regression_evidence"], "regression_evidence")
    else:
        tracker["reason"] = string(payload.get("reason"), "reason")
    return tracker


def track(state, payload, blobs, commit):
    item = selected(state, payload)
    require(item["status"] == "confirmed" and item["resolution"] == "open"
            and not stale(item["snapshot"], blobs), "Tracker lookup requires a current, open, confirmed item.")
    item["tracker"] = tracker_details(payload, commit)
    item["revision"] += 1
    return entry_view(item, blobs)


def archive(state, payload, blobs, commit):
    item = selected(state, payload)
    path = item["location"]["path"]
    require(item["status"] in QUEUED | {"uncertain"} and path not in blobs,
            "Only an undecided finding whose source was removed can be archived.")
    item["snapshot"] = {path: None}
    item["status"] = "archived"
    item["archived_by"] = {"commit": commit, "reason": string(payload.get("reason"), "reason")}
    item["revision"] += 1
    return entry_view(item, blobs)


def resolve(state, payload, blobs, commit):
    item = selected(state, payload)
    require(item["status"] == "confirmed" and item["resolution"] == "open",
            "A resolution needs an open, confirmed item.")
    location = evidence_location(payload.get("location"), blobs)
    reason = string(payload.get("reason"), "reason")
    paths = [*item["snapshot"], location["path"], *names(payload.get("evidence_files", []), "evidence_files")]
    item["snapshot"] = {path: blobs.get(path) for path in paths}
    item["resolution"] = "resolved"
    item["resolved_by"] = {"commit": commit, "location": location, "reason": reason}
    item["revision"] += 1
    return entry_view(item, blobs)


OPERATIONS = {operation.__name__: operation for operation in (plan, record, vote, track, resolve, archive)}


def run(helper, args, payload):
    main = primary_checkout(args.repo)
    ref = verify_base(main, args.ref, args.commit)
    blobs = tree_blobs(main, args.commit)
    root = state_root(helper, main)
    path = ledger_path(helper, root, args.axis)
    operation = OPERATIONS[args.operation]
    if args.operation == "plan":
        state = read_ledger(helper, path, ref, args.axis)
        if args.workload:
            return plan_workload(state, payload, blobs, args.commit, with_cells=args.with_cells)
        return plan(state, payload, blobs, args.commit, stale_paths=args.stale_paths)
    if not root.is_dir() or helper.info(root / "workspace.json") is None:
        root = state_root(helper, main, create=True)
    with helper.exclusive(root / helper.WRITER_LOCK):
        require(primary_checkout(args.repo) == main and state_root(helper, main) == root,
                "The primary checkout or state root changed. Plan again.")
        require(verify_base(main, args.ref, args.commit) == ref, "The default remote ref changed. Plan again.")
        path = ledger_path(helper, root, args.axis)
        state = read_ledger(helper, path, ref, args.axis)
        output = operation(state, payload, blobs, args.commit)
        path = ledger_path(helper, root, args.axis, create=True)
        require(verify_base(main, args.ref, args.commit) == ref, "The default remote ref changed. Plan again.")
        state["last_commit"] = args.commit
        state["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        helper.write_json(path, state)
        require(helper.read_json(path) == state, "Could not verify the saved ledger.")
        return output


def print_result(result):
    # Keep a single JSON line even for non-UTF-8 terminals and unusual Git paths.
    utf8 = (sys.stdout.encoding or "").lower() in ("utf-8", "utf8")
    line = json.dumps(result, ensure_ascii=not utf8, separators=(",", ":"))
    line = re.sub(r"[\x85\u2028\u2029\ud800-\udfff]", lambda m: f"\\u{ord(m[0]):04x}", line)
    print(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=[*OPERATIONS, "base"])
    parser.add_argument("--axis", choices=AXES, default="bugs")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--commit", help="Full commit ID. Required by every operation except base.")
    parser.add_argument("--ref", help="Local origin remote-tracking ref. Defaults to the target of origin/HEAD.")
    parser.add_argument("--items-only", action="store_true", help="Return only plan identity and requested ID details.")
    parser.add_argument("--only-queue", choices=PLAN_QUEUES, help="Return plan identity, statistics and one queue.")
    parser.add_argument("--stale-paths", action="store_true", help="List changed evidence paths for all remaining stale items.")
    parser.add_argument("--workload", action="store_true", help="Return statistics and unique queue IDs across plans.")
    parser.add_argument("--with-cells", action="store_true", help="Include each plan's next cells in --workload.")
    parser.add_argument("--fold-observations", action="store_true", help="Mark plan observations identical to their item except for the lens.")
    args = parser.parse_args()
    if args.operation == "base":
        try:
            print_result(pin_base(args.repo))
        except (LedgerError, OSError, ValueError) as error:
            parser.exit(1, f"{error}\n")
        return
    if not args.commit:
        parser.error("--commit is required.")
    if args.only_queue and (args.operation != "plan" or args.items_only or args.workload or args.stale_paths):
        parser.error("--only-queue requires plan without other selection options.")
    if args.with_cells and not args.workload:
        parser.error("--with-cells requires --workload.")
    if args.stale_paths and (args.operation != "plan" or args.items_only or args.workload or args.fold_observations):
        parser.error("--stale-paths requires plan without other output options.")
    if args.workload and (args.operation != "plan" or args.items_only or args.fold_observations):
        parser.error("--workload requires plan without detail options.")
    if args.items_only and args.operation != "plan":
        parser.error("--items-only requires plan.")
    if args.fold_observations and args.operation != "plan":
        parser.error("--fold-observations requires plan.")
    try:
        helper = load_state_helper()
        raw = sys.stdin.read()
        payload = object_value(json.loads(raw) if raw.strip() else {}, "input")
        if args.only_queue:
            require("ids" not in payload, "--only-queue does not select individual ids.")
        result = run(helper, args, payload)
        if args.items_only:
            require(result["items"], "--items-only requires at least one ID in ids.")
            result = {key: result[key] for key in ("previous_commit", "commit", "ref", "items")}
        if args.fold_observations:
            for group in (*PLAN_QUEUES.values(), "items"):
                for item in result.get(group, []):
                    fold_observations(item)
        if args.only_queue:
            keys = ("previous_commit", "commit", "ref", "statistics", PLAN_QUEUES[args.only_queue])
            result = {key: result[key] for key in keys}
        result["axis"] = args.axis
        print_result(result)
    except (LedgerError, OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    except helper.StateError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
