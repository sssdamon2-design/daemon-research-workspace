# org-research-log local patches

## Upstream

- Author: Vimarsh Sathia
- Repository: https://github.com/vimarsh6739/dotfiles
- Archived commit: `2d12884896894b55d1c5bebbd0e6bb8041178ee4`
  (see `UPSTREAM.md:11`, `environment/versions.env:30` (`DOTFILES_COMMIT`))
- Local snapshot: `upstream/dotfiles/skills/org-research-log/`
- Provenance: `upstream/archives/dotfiles.bundle` (`git bundle verify` reports
  HEAD == 2d128848, sha256 `834201cc…` per `SHA256SUMS`). The tracked
  `scripts/capture.py` in this workspace is byte-identical to
  `2d128848:skills/org-research-log/scripts/capture.py`
  (sha256 `a8bb67d46a6652d03954fd35b1714c5db9e218c5adfa141646621a7ddfe47767`).

## 0001-fix-branch-parent-id.patch

- Files: `skills/org-research-log/scripts/capture.py`
- Function: `capture()` — the `ideas`/branch branch of `save()`.
- Base: `2d128848`
- Apply from repo root: `git apply -p1 patches/org-research-log/0001-fix-branch-parent-id.patch`

### Actual trigger

Any planner output that turns an `ideas` entry into a branch object
`{"summary": ..., "from": ..., "reason": ...}` makes `save()` raise:

    ValueError: a branch needs a distinct, existing parent entry

even though the parent entry exists in the notebook. Both observed failures
(`archived-recorder-test-001` and the v1 closed-loop test) hit this path.

### Root cause

Daily evidence is stored twice: `:CUSTOM_ID: rl-<key>` and, after
`migrate()`, `:ID: rl-<key>`. Idea Book topics created by `topic_drawer()`
carry only `:ID: <uuid5>`. The branch validation looked the parent up with
`f":CUSTOM_ID: {parent}"`, so an Idea Book topic (and any migrated daily
entry that only had `:ID:` at the time of the check) could never satisfy it.

### Change

1. Parent lookup uses `f":ID: {parent}"` — every anchor carries `:ID:` after
   `migrate()`.
2. A topic may no longer branch from its own `:ID:`; that now raises
   `ValueError("an idea cannot branch from itself")` instead of writing a
   self-referencing `Branched from` line (previously masked because the
   `:CUSTOM_ID:` lookup could never match a topic).

### Semantics deliberately kept

- A branch still requires an **existing, distinct** parent.
- Daily entries with `:CUSTOM_ID:` remain valid parents (they also have `:ID:`),
  so no existing working path regresses.
- Origin conflict detection (`save()`), evidence self-reference protection,
  `migrate()`, `group_bounds()` and the atomic tempfile+`os.replace` write are
  untouched.

### Regression tests

`research-recorder/tests/test_branch_parent.py` — stdlib `unittest`, no third
party dependency, never opens the real notebook (fresh temp dir per test):

    python3 -m unittest research-recorder/tests/test_branch_parent.py -v

| run | result |
| --- | --- |
| pristine snapshot (CAPTURE_MODULE=/tmp/p13-baseline …) | 9 tests: 1 failure + 1 error (`test_2_only_id_idea_topic_parent`, `test_6_idea_topic_self_reference`) |
| patched snapshot | 9 tests OK |

### Upgrading upstream

1. Extract the new dotfiles commit and diff
   `skills/org-research-log/scripts/capture.py` against the patched copy.
2. If upstream fixed the lookup itself, delete `0001-*.patch` and run the
   regression suite — prefer upstream's version.
3. If the file changed, rebase the two hunks (lookup + self-branch guard) and
   re-run the suite.
4. Never edit `upstream/archives/dotfiles.bundle`; it is immutable provenance.
