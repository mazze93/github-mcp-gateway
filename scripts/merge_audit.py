#!/usr/bin/env python3
"""merge_audit: what did each merged PR actually land on the base branch?

For the most recent merged PRs of one repo, report one deterministic TSV row each:

  pr  method  merged_by  merge_actor  via_app  verified  committer  tree_eq_head  squashed_head  owner_signoff

  method         squash-or-rebase (1 parent) | merge (2 parents)
  via_app        slug of the GitHub App that performed the merge, or "-" (from the timeline)
  verified       GitHub's signature verdict on the merge commit, plus its reason
  tree_eq_head   the merge commit's tree equals the PR head's tree (the tip-to-tip check)
  squashed_head  "match" if a Squashed-Head trailer names the PR head, "mismatch", or "-"
  owner_signoff  a Signed-off-by trailer for the owner name is present (yes/no)

Subcommands
  audit --repo OWNER/NAME [--limit N] [--owner-name NAME]
  limits      what this script cannot see
  self-test   checks the trailer parser against fixtures, including the blank-line trap

Read-only: it only calls `gh api` with GET. Output is sorted by PR number, with no timestamps.
Exit codes: 0 means the report was written, 1 means an error (gh failed, bad input), and
2 means the self-test failed.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from typing import Any

LIMITS = """\
limits:
- Only the most recent --limit merged PRs (closed PRs, newest updated first), up to 100.
- The tree check needs the PR head commit to still exist on GitHub. If it was garbage-collected,
  the result is "unknown".
- via_app comes from the PR timeline's "merged" event. A merge done in the web UI or by gh
  shows "-".
- Trailers are parsed the way git does: only the last paragraph counts, and every line in it
  must be "Token: value". Continuation lines are not supported.
- It reports what happened; it does not judge whether the repo's rules allowed it.
"""


def gh(path: str) -> Any:
    p = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path],
                       capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"gh api {path} failed: {p.stderr.strip()[:200]}")
    return json.loads(p.stdout)


def trailers(message: str) -> list[tuple[str, str]]:
    """Parse the trailer block the way git does: the last paragraph, only if every line is a trailer."""
    paras = [p for p in message.strip().split("\n\n") if p.strip()]
    if len(paras) < 2:
        return []
    out = []
    for line in paras[-1].splitlines():
        key, sep, value = line.partition(":")
        if not sep or not key or " " in key.strip() or key != key.strip():
            return []
        out.append((key.strip().lower(), value.strip()))
    return out


def row(repo: str, pr: dict, owner_name: str) -> list[str]:
    n = pr["number"]
    sha = pr.get("merge_commit_sha")
    if not sha:
        return [str(n), "unknown"] + ["-"] * 8
    c = gh(f"repos/{repo}/commits/{sha}")
    parents = len(c.get("parents", []))
    method = "merge" if parents >= 2 else "squash-or-rebase"
    ver = c["commit"].get("verification") or {}
    verified = f"{str(ver.get('verified')).lower()}:{ver.get('reason')}"
    committer = (c["commit"].get("committer") or {}).get("name", "-")
    head = pr["head"]["sha"]
    try:
        head_tree = gh(f"repos/{repo}/commits/{head}")["commit"]["tree"]["sha"]
        tree_eq = "yes" if head_tree == c["commit"]["tree"]["sha"] else "no"
    except RuntimeError:
        tree_eq = "unknown"
    via, actor = "-", "-"
    for ev in gh(f"repos/{repo}/issues/{n}/timeline?per_page=100"):
        if ev.get("event") == "merged":
            actor = (ev.get("actor") or {}).get("login", "-")
            via = (ev.get("performed_via_github_app") or {}).get("slug", "-")
    t = trailers(c["commit"]["message"])
    heads = [v for k, v in t if k == "squashed-head"]
    sq = "-" if not heads else ("match" if heads[0] == head else "mismatch")
    signed = "yes" if any(k == "signed-off-by" and v.startswith(owner_name) for k, v in t) else "no"
    # The list endpoint omits merged_by; only the single-PR endpoint carries it.
    merged_by = (gh(f"repos/{repo}/pulls/{n}").get("merged_by") or {}).get("login", "-")
    return [str(n), method, merged_by, actor, via, verified, committer, tree_eq, sq, signed]


def cmd_audit(a) -> int:
    pulls = gh(f"repos/{a.repo}/pulls?state=closed&sort=updated&direction=desc&per_page={min(a.limit * 3, 100)}")
    merged = [p for p in pulls if p.get("merged_at")][: a.limit]
    rows = sorted((row(a.repo, p, a.owner_name) for p in merged), key=lambda r: int(r[0]))
    print("\t".join(["pr", "method", "merged_by", "merge_actor", "via_app", "verified", "committer",
                     "tree_eq_head", "squashed_head", "owner_signoff"]))
    for r in rows:
        print("\t".join(r))
    print(f"STAGE audit: {a.repo} merged_prs={len(rows)}", file=sys.stderr)
    return 0


def cmd_self_test(_a) -> int:
    good = "t\n\nbody\n\nSigned-off-by: A <a@x>\nSquashed-Head: abc\nSquashed-Commit: def x: y"
    split = "t\n\nSigned-off-by: A <a@x>\n\nSquashed-Head: abc"
    prose = "t\n\nThis is a sentence: not a trailer block\nmore prose here"
    checks = [
        ("contiguous block parses", lambda: [k for k, _ in trailers(good)] == ["signed-off-by", "squashed-head", "squashed-commit"]),
        ("subject with colon stays in value", lambda: trailers(good)[2][1] == "def x: y"),
        ("blank line drops earlier trailers", lambda: [k for k, _ in trailers(split)] == ["squashed-head"]),
        ("prose paragraph is not trailers", lambda: trailers(prose) == []),
        ("title-only message has none", lambda: trailers("just a title") == []),
        # git agrees (checked with `git interpret-trailers --parse`): a subject is never a trailer.
        ("conventional title alone is not a trailer", lambda: trailers("fix: handle x") == []),
    ]
    cases = []
    for name, check in checks:
        try:
            cases.append((name, bool(check())))
        except Exception:  # a crashing check is a failed check, not a crashed self-test
            cases.append((name, False))
    bad = [name for name, okay in cases if not okay]
    for name, okay in cases:
        print(f"{'ok  ' if okay else 'FAIL'} {name}")
    print(f"STAGE self-test: {len(cases) - len(bad)}/{len(cases)} passed")
    return 2 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="merge_audit", description=(__doc__ or "").split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("audit")
    p.add_argument("--repo", required=True)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--owner-name", default="Mazze LeCzzare Frazer")
    p.set_defaults(fn=cmd_audit)
    sub.add_parser("limits").set_defaults(fn=lambda _a: print(LIMITS, end="") or 0)
    sub.add_parser("self-test").set_defaults(fn=cmd_self_test)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except (RuntimeError, ValueError, KeyError) as e:
        print(f"× {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
