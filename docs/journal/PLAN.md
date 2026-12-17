# PLAN: merge tool defaults to squash, keeping work traceable tip to tip

**Ask (restated, 2026-12-16):** make `github_merge_pull_request` squash by default, without
making squashed work hard to trace. A squash drops the branch's commit IDs from trunk, so local
tips later look stranded or abandoned. The merge must also provably land the reviewed tip.

**Files in scope:** `src/tools/pulls.ts`, `test/` (a new test file for merging),
`README.md` (tool notes), `CHANGELOG.md` (Unreleased), and `docs/journal/*` (this scaffold).
The tool count stays at 24. No version bump or release; those are Mazze's separate step.

## Design (revised by the 2026-12-16 touchstone pass; see DECISIONS.md)

1. **No hardcoded default.** Resolve the method from the repo's allowed methods, narrowed by the
   base branch's ruleset `pull_request.allowed_merge_methods`. Prefer squash, then rebase, then
   merge. An explicit `merge_method` still wins, and if the repo disallows it GitHub refuses.
2. **Tip pin.** Optional `expected_head_sha` from the caller is the real review protection.
   Without it, the tool pins the head it read itself, which only keeps the trailers consistent
   with what lands. A head that moved gets a 409, explained.
3. **Squash trailers** in one contiguous final block (no blank line, because git reads only the
   last paragraph as trailers): the collected `Signed-off-by` / `Co-Authored-By` lines, then
   `Squashed-Head: <sha>`, then `Squashed-Commit: <sha> <subject>` per commit. A caller's
   `commit_message` gets the block appended. If the list hits the 250-commit API cap, say it's
   incomplete.
4. **Owner sign-off.** Added only when `signoff: true` is passed (it is an attestation). The tool
   always reports `ownerSignedOff`, and warns when it is false.
5. **After the merge,** compare the squash tree with the head tree and return `treeMatchesHead`,
   `headSha`, `mergedSha`, `method`, `commitCount`, plus warnings.

## Phases

- P0: pre-flight and scaffold (this commit)
- P1: implementation in `pulls.ts`
- P2: tests, with a mutant per guard
- P3: docs (README and CHANGELOG), typecheck, full test run, dry-run build
- P4: push, open the PR, and record the outcome

## Constraints

- HIGH posture: a push to `main` deploys the Worker. Changes land through a PR only.
- `main` requires linear history, so this PR itself gets squash-merged.
- The live gateway has a Cloudflare 1101 crash on merge, which is out of scope here
  (see CHECKPOINT.md, deferred).
