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

## 2026-12-16 · Checks run instead of left as perimeter (Mazze: "go check")

- **250-commit cap is real.** Two sources: the docs page's verbatim text, and Octokit's bundled
  OpenAPI types (`node_modules/@octokit/openapi-types/types.d.ts:126848`). The design flags a
  commit list as incomplete at 250.
- **`sha` mismatch → 409, merge impossible → 405.** Same two sources (types.d.ts:126967, 126986,
  126995). The spec also says (types.d.ts:127034) that without `sha` GitHub cancels a merge if
  the PR is pushed while the merge request is in flight. So the automatic pin adds only one
  thing: the trailers list exactly the commits that land. Review protection comes only from
  `expected_head_sha`.
- **Admin-bypass claim confirmed.** `rulesets/rule-suites` on claude-code-skills `main` records
  `ff73b9b` (#53's merge commit) as `bypass` by mazze93. There are 18 bypasses from 11-25 to
  12-12; #54 and #56 record `pass`.
- **Sign-off gap is real and wide.** `scripts/merge_audit.py` over the last 8 merges in each of
  two repos: the owner's `Signed-off-by` appears on 2 of 16 (#48 and #56). GitHub's default
  squash and merge messages drop it, even on Mazze's own PR #54. That's stronger support for
  the opt-in `signoff` plus an always-on `ownerSignedOff` report.
- **App-token signing is still unproven, and the reason is now stated.** All 16 merges are
  GitHub-committed and verified, but all were done by mazze93 without an App: timeline
  `performed_via_github_app` is set for cursor, dependabot, strix-security and codex, never for
  `mcp-gateway-gh93`. The only proof left is a live merge through the App, which the 1101 crash
  blocks.
- **Tool built:** `scripts/merge_audit.py`, read-only, with `audit` / `limits` / `self-test`. Its
  self-test has 6 cases. Three mutants (every paragraph parsed, prose accepted, no minimum
  paragraph count) are all killed after the unmutated control passed. Found and fixed while
  dogfooding it: the list endpoint omits `merged_by`, and a crashing check used to crash the
  self-test instead of failing it.
