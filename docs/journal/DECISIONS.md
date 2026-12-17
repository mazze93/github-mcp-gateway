# DECISIONS (append-only: date · decision · why · how to reverse)

## 2026-12-16 · Pre-flight: the assumption checked

**Assumption:** this doesn't exist yet. No branch, PR or commit already makes the merge tool
squash or record squashed tips.
**Checked:** the branches contain only `ci/deploy-on-merge`. A PR search for "squash" hits only
#4 (dev config, unrelated). `git log --grep squash` is empty, and `src/tools/pulls.ts:128,138`
hardcodes `"merge"`. Held.
**Also found:** this repo's own `main` requires linear history, so the old default is refused here too.

## 2026-12-16 · Default is resolved per repo, not hardcoded squash

**Why:** a fleet probe (96 owned repos) found `mazze93/stratum` with squash disabled
(merge only), where a hardcoded squash default would fail.
**Reverse:** set the resolver's preference list to `["squash"]` only.

## 2026-12-16 · The automatic tip pin is consistency, not review protection

**Why:** a pin read by the tool itself covers only the milliseconds before the call. A push
made after review but before the call would be pinned and merged. Only a caller-supplied
`expected_head_sha` protects the review. The automatic pin still makes the listed commits
match what merges.
**Reverse:** remove `expected_head_sha` and the automatic pin.

## 2026-12-16 · One contiguous trailer block

**Why:** a probe with `git interpret-trailers --parse` showed one blank line before
`Squashed-Head` stops git counting `Signed-off-by` as a trailer.
**Reverse:** n/a (a format constraint, not a preference).

## 2026-12-16 · Owner sign-off is opt-in, and its absence is always reported

**Why:** a Dependabot PR (#95) carries only `Signed-off-by: dependabot[bot]`, and collecting
trailers cannot create Mazze's sign-off. A sign-off is an attestation, so it is added only on
`signoff: true`. Mazze picked "build it" without choosing among warn-only, refuse and opt-in,
so this is Claude's recommendation, flagged for review in the PR.
**Reverse:** drop the `signoff` parameter and keep only the warning, or make a missing
sign-off a refusal.
