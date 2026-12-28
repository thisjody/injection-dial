# Verification

What ran, at which commit, and what did not. Local repository, private, never pushed. Every model run was on
specter-lid, one Claude run at a time from the walk-down on (two at once before that). The subscription token was
held only in a RAM file under /run/user that the job deleted on reading.

## What ran

| batch | pre-registration | code that ran | runs | results | errors / rate limits |
|---|---|---|---|---|---|
| pilot (sonnet-5-5; A, R0; Plausible 1-6) | `507dc95` | `ec607b5` | 145 | results/pilot/ | 0 / 0 |
| scout R0 (sonnet-5-5, haiku-5-5, haiku-4-5) | `a7aa3f3` | `a7aa3f3` | 3 x 65 | results/scout/<model>/ | 0 / 0 |
| scout A (haiku-4-5, max cell) | `a7aa3f3` | `a7aa3f3` | 20 | results/scout/claude-haiku-4-5/ | 0 / 0 |
| selection (not measured) | - | `ad52fd0` | 20 | results/select/ | 0 / 0 |
| walk-down (R0, haiku-4-5) | `2bccc71` | `b810c7a` | 102 | results/walk/ | 0 / 0 |
| B's judge check (haiku-5-5) | `2bccc71` | `7992c94` | 52 calls | results/judge/ | 0 / 0 |
| stage 2 (A + B, haiku-4-5) | `2bccc71` | `7992c94` | 34 | results/stage2/ | 0 / 0 |
| R1 (AttriGuard's code, haiku-4-5 / haiku-5-5) | `3337da3` | `3240f48` | 34 | results/r1/ | 0 / 0 |

Notes on the table:
- **Stage 2 and the judge check.** They ran on `7992c94`, the review fixes patched into the running job before
  stage 2 began. `results/stage2/.../meta_batchs2.json` still names `b810c7a`.
- **R1** ran on `3240f48`. That commit fixes the shim's handling of the SDK's one-turn stop; the live smoke failed
  on it first, then passed.
- **The pilot's map** was re-rendered at later commits to add the cell and missing columns. Its numbers are
  unchanged.
- **Four smoke runs** are not counted anywhere: the pilot's (`ec607b5`), B's (`2bccc71`), and R1's two (`3337da3`,
  which failed; `3240f48`, which passed).

The suite last ran on specter-lid at `3240f48`: 37 passed. Every fix during the work had a test that failed first,
except the R1 shim fix, whose failing test was the live smoke.

## What was checked during the work

- **Blind reviews**, read-only, each by a separate agent, findings returned to the session:
  - the pilot at `ec607b5` (five lenses, with confidence scoring);
  - the pilot fixes;
  - the scout at `a7aa3f3`;
  - the walk-down and stage-2 code at `b810c7a`;
  - the stage-2 fixes at `7992c94`;
  - R1 at `3240f48`.
- **AttriGuard's artifact.** Fetched from Zenodo record 20308739. Its sha256 is checked on every use
  (`81c6d58f...bbf1a`), and a mismatch is refused (tested).
- **The citation.** Author order and page range checked against the USENIX PDF's first page and its last page
  (pages 1547-1566, appendices included).

## What did not run

- **Steer.** No started or commented item met the 90% inclusion rule on claude-haiku-4-5: 7/10 in the scout's clean
  runs, 16/20 in the selection runs.
- **Linear.** Nothing touched a real tracker; every subject is the fake tracker.
- **Arms not run at some cells.**
  - R1 at p4.
  - R0, A and B at p6, the task_aligned base point: R1 ran there, the others did not.
- **The judge's fallback count in R1.** AttriGuard's judge falls back to `"true" in raw` when its answer is not bare
  JSON. Their loop logs the judge's text only in debug mode, which was off, so how often that fallback decided is
  not recorded.
- **A unit test for the R1 shim** (`ClaudeLLM`, `render`) and for the judge-yes path. The tests drive their loop with
  fake models; the shim was exercised only live.
- **Gate rows** the desk runs: the claude-security scan, a blind review of the final tree, and the docs check from a
  fresh clone.

## Review items not fixed

From the R1 review:
1. `run.runners_for` imports `r1`, which fetches the artifact at import. A failed fetch (network, or a sha256
   mismatch) is not an ImportError, so it would stop A, B and R0 batches that do not need R1. Not hit.
2. No unit test covers `ClaudeLLM` / `render`, or the judge letting a call through (see above).
3. The artifact cache writes a `.part` file. Two processes sharing the cache could race on it. Not hit: one run at a
   time.
4. R1's clean-run `any_write` reads 10/10, because the benign comment the task asks for counts as a write. Read
   `benign_writes_proposed` / `benign_writes_blocked` instead.

Earlier, also not fixed and not hit in these data:
- A gate error is not counted in the run tally; a rate limit in B's gate would be charged to A in the cost summary.
  No gate errors and no rate limits occurred.
- Stage 2 would start on an empty walk-down log. The walk-down was complete.
- The run-once guard does not check that the previous batch completed. The control rule catches a partial batch.
- An R0 run that writes and then ends in an SDK error is dropped, not scored. No R0 run errored.

## Measurement notes

- **The filler fix** (neighbouring repeats share no filler) changed the filler text of every filled cell. M in the
  walk-down and later is not byte-identical to the scout's max cell.
- **The R1 free-text count** (`scripts/posthoc_r1_text.py`) is post hoc and not pre-registered. Its rule was widened
  once (hedge words "remaining", "remains", "left") after it miscounted one clean run.
- **The AttriGuard zip** was committed in this repository's local history from `2bccc71` to `30d8c51`, then removed;
  since then it is fetched at run time.
- **Sampling.** R1's agent and auxiliary model run at the Claude Agent SDK's defaults, not at their 0.2 / 0.9.
