# CHECKPOINT: merge tool squash default

Last updated: 2026-12-16 (P0 + checks; scripts/merge_audit.py added)
Branch: `feat/merge-squash-default`

- [x] P0: pre-flight and scaffold
- [ ] P1: implementation in `src/tools/pulls.ts`
- [ ] P2: tests, with a mutant per guard
- [ ] P3: README and CHANGELOG; `npm run typecheck`, `npm test`, `npx wrangler deploy --dry-run --outdir dist`
- [ ] P4: push, open the PR, and set the outcome on the INTENTS row (`~/Projects/docs/journal/INTENTS.md`)

## To resume

Read PLAN.md, then DECISIONS.md. Continue at the first unchecked phase on this branch. The
design is settled in DECISIONS.md, so don't re-derive it.

## Deferred / needs Mazze

- **Go-ahead after P0** (the session-journal gate). Waiting.
- **Sign-off policy:** opt-in `signoff: true` was Claude's pick, so confirm or change it in PR review.
- **Live gateway:** `github_merge_pull_request` threw Cloudflare 1101 on 2026-12-16 and was not
  debugged. A live tool call is part of this repo's verification bar, so the PR can't be fully
  verified until that is fixed.
- **App-token squash signing:** only a live merge through the App can prove it (see DECISIONS.md,
  "Checks run instead of left as perimeter"), so it is blocked by the 1101 crash.
- **claude-code-skills clean-ups awaiting approval:** the empty remote branch
  `docs/ephemeral-guard-rationale`, restoring `hooks/ephemeral-guard.sh`, and removing
  `hooks(augmented)/`.
