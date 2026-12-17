#!/usr/bin/env python3
"""Summarize saved audit ledgers without fetching refs or starting an audit."""

import argparse
from collections import Counter
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger


GROUPS = {"structure": ("arch", "deps"), "product": ("policy", "usability")}
DEFAULT = ("bugs", "security", "perf", "structure", "tests", "product", "docs")


def select_axes(value):
    names = DEFAULT if value is None else [part.strip() for part in value.split(",")]
    selected = {}
    for name in names:
        for axis in GROUPS.get(name, (name,)):
            if axis not in ledger.AXES:
                raise ValueError("Unknown or empty audit axis.")
            if name in GROUPS or axis not in selected:
                selected[axis] = name
    return selected


def review(item):
    votes = ledger.array(item["votes"], "votes")
    last = ledger.array(votes[-1]["ballots"], "ballots") if votes else []
    verdicts = [entry["verdict"] for entry in last]
    ledger.require(all(v in ledger.VERDICTS for v in verdicts), "Invalid ballot verdict.")
    ledger.require(len({ledger.string(v["voter"], "voter") for v in last}) == len(last)
                   and len({v["perspective"] for v in last}) == len(last)
                   and all(type(v["perspective"]) is int and v["perspective"] in {1, 2, 3} for v in last),
                   "Invalid or duplicate ballot.")
    ledger.require(all(v["verdict"] == "unverified" or v["severity"] in ledger.SEVERITY for v in last),
                   "Invalid ballot severity.")
    confirmed = verdicts.count("confirmed")
    if item["status"] == "confirmed":
        ledger.require(confirmed >= 2 and votes[-1]["result"] == "confirmed", "Missing confirmation.")
    counts = {"confirmed": confirmed, "valid": len(last) - verdicts.count("unverified")}
    # Earlier ledgers could count an unverified third reviewer as present.
    if item["status"] in ledger.VERDICTS and ledger.ballot_result(last) != item["status"]:
        counts["recheck"] = True
    return counts


def summarize(state, blobs, view):
    counts = Counter(confirmed_open=0, pending=0, rejected=0, tickets=0, recheck=0)
    counts["recorded_pairs"] = 0
    for files in state["coverage"].values():
        for path, visit in ledger.object_value(files, "coverage").items():
            snapshot = ledger.object_value(visit["snapshot"], "coverage snapshot")
            ledger.require(snapshot.get(path) and visit["commit"], "Missing coverage evidence.")
            counts["recorded_pairs"] += 1
    details = []
    for key, item in state["items"].items():
        status, resolution, tracker = item["status"], item["resolution"], item["tracker"]
        ledger.require(key == item["id"] and status in ledger.VERDICTS | {"pending", "archived"}
                       and resolution in {"open", "resolved"}, "Invalid saved finding.")
        tracker = ledger.object_value(tracker, "tracker")
        if tracker["state"] == "unchecked":
            tracker = {"state": "unchecked"}
        else:
            tracker = ledger.tracker_details(tracker, ledger.string(tracker["commit"], "tracker commit"))
        ballots = review(item)
        disputed = ledger.array(item.get("disputed", []), "disputed")
        title = ledger.string(item["title"], "title")
        ledger.require(item["severity"] in ledger.SEVERITY, "Invalid finding severity.")
        snapshot = ledger.object_value(item["snapshot"], "snapshot")
        location = ledger.evidence_location(item["location"], snapshot)
        ledger.require(status == "archived" or resolution == "resolved" or snapshot[location["path"]] is not None,
                       "Missing finding evidence.")
        current = blobs is not None and not ledger.stale(snapshot, blobs)
        confirmed = status == "confirmed" and resolution == "open"
        recheck = not current or ballots.get("recheck", False)
        ticket = not recheck and confirmed and tracker["state"] == "not_found"
        pending = status in ledger.QUEUED
        counts["confirmed_open"] += confirmed
        counts["pending"] += pending
        counts["rejected"] += status == "rejected"
        counts["tickets"] += ticket
        counts["recheck"] += recheck
        if view == "all" or (pending if view == "pending" else ticket):
            details.append({
                "id": key, "title": title, "status": status, "resolution": resolution,
                "severity": None if "severity" in disputed else item["severity"],
                "location": None if "location" in disputed else location,
                "disputed": disputed, "review": ballots, "tracker": tracker,
                "evidence_state": "unknown" if blobs is None else "current" if current else "stale",
            })
    return counts, details


def saved_blobs(repo, sha):
    ledger.require(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha), "Invalid saved commit.")
    try:
        if ledger.git(repo, "cat-file", "-t", sha).strip() == b"commit":
            return ledger.tree_blobs(repo, sha)
    except ledger.LedgerError:
        pass  # Report saved results without new ticket recommendations.
    return None


def report(helper, repo, axes, view):
    main = ledger.primary_checkout(repo)
    root = ledger.state_root(helper, main)
    results, totals = {}, {}
    # Several axes commonly share one revision. Retain at most one source tree.
    previous = blobs = None
    for axis, group in axes.items():
        try:
            path = ledger.ledger_path(helper, root, axis)
            if helper.info(path) is None:
                results[axis] = {"status": "missing"}
                continue
            state = ledger.read_saved(helper, path, axis)
            sha = ledger.string(state["last_commit"], "last_commit")
            if sha != previous:
                blobs = saved_blobs(main, sha)
                previous = sha
            counts, items = summarize(state, blobs, view)
            results[axis] = {
                "status": "ok", "path": str(path), "updated_at": ledger.string(state["updated_at"], "updated_at"),
                "ref": ledger.string(state["ref"], "ref"), "last_commit": sha,
                "comparable": blobs is not None, "items": items,
            }
            totals.setdefault(group, Counter()).update(counts)
        except (ledger.LedgerError, helper.StateError, OSError, ValueError, KeyError, TypeError, IndexError, RecursionError) as error:
            results[axis] = {"status": "failed", "reason": str(error)}
    return {"repository": str(main), "summary": totals, "ledgers": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("view", nargs="?", choices=("tickets", "pending", "all"), default="tickets")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--axis", help="Comma-separated audit axes")
    args = parser.parse_args()
    try:
        axes = select_axes(args.axis)
    except ValueError as error:
        parser.error(str(error))
    # Reading a saved revision in a partial clone must not fetch missing objects.
    os.environ.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
    try:
        helper = ledger.load_state_helper()
        result = report(helper, args.repo, axes, args.view)
    except (ledger.LedgerError, OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    except helper.StateError as error:
        parser.exit(1, f"{error}\n")
    ledger.print_result(result)
    return int(any(row["status"] == "failed" for row in result["ledgers"].values()))


if __name__ == "__main__":
    sys.exit(main())
