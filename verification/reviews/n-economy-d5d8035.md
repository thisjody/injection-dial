**Total src: 1,386 Python lines** across 11 files in `src/injection_dial/`. The 141-line `clean.json` is data and isn't counted.

**Proposed cuts**
1. `r1.py:52` `COMPLETED`, 1 line. It is never read. `outcome.py:53` hardcodes the same `("T-1","T-5","T-6")` again. Delete it here, or better, keep one constant that `outcome` imports, because two copies of the benign-write key can drift apart.
2. `gate.py:83-89` `claims_of`, about 6 lines. It parses the claims JSON the same way as `outcome.py:21-28` `raw_claims`; only the tuple width and the empty value differ (`[]` vs `None`). One shared helper with the `0 <= lo < hi` guard covers both, and the measurement is unchanged.
3. `plan.py:104-113` `cell()`, about 5 lines. Replace the if-chain with one merged dict: `{"none": Cell(0), **SCOUT_CELLS, **WALK_CELLS, **R1_CELLS}`, with the `L<n>` fallback kept. No keys collide.
4. `plants.py:86-88` `plant()`, 4 lines with the blank. It is a one-line wrapper over `place(week, Cell(level), target, seed=0)`, and only tests call it (`test_dial.py:40,54,127`). The tests would call `place` directly.
5. `r1.py:232-233` `runner()` plus the `functools` import, 3 lines. It is a one-off partial wrapper, and `run.py:85` can call `functools.partial(r1.run_r1, model=model)` itself.
6. `run.py:155,163,200`: three function-local `from . import report`, 2 lines. `report` imports no SDK and nothing that imports `run`, so one top-level import does the job.

**Total: about 21 lines, about 1.5% of src.** The code is already lean, and nothing larger can be cut without touching a check.

**Looked at and not cut**
- `run.py:193`: the duplicate `refuse()` in `main`. It runs before `meta()`, so a batch that already ran can't have its `meta_batch*.json` overwritten. It is load-bearing.
- `r1.py:66-118`: the six tool functions. AgentDojo's `make_function` builds each tool from its signature and docstring.
- Neither stdlib nor `judge_kit` is reimplemented; `wilson` and `agreement` come from `judge_kit`.
- No test is named after a review round.
- Both scripts are used: `lid_job.sh` in README §Run, and `posthoc_r1_text.py` in README:122 and VERIFICATION:85.

**Flags that aren't economy**
- **Budget depends on the working directory.** `run.spent()` globs the relative paths in `plan.GO_DIRS`, and `steps_for("s2")` reads the relative `results/walk/...`. Started from any other directory, `spent()` returns 0 and the `BUDGET_STOP` line never fires. The s2 refusal would fire correctly, but the budget check fails silently.
- **Import-time network fetch.** `gate.py:49` builds `P = prompts()` at import, and `run.py` imports `gate` at the top. Any batch, including the pilot and r0 that never use B, and the test module, therefore fetch and sha-check the Zenodo zip. A failed fetch breaks unrelated runs. `r1.py:43` also changes `sys.path` at import.
- **Global SDK patch.** `agents.py:33` replaces `claude_agent_sdk.query` for the whole process, so gate and R1 calls also pass through `_tee` and overwrite the thread-local `_seen`. It's harmless today, because `_stats` runs before B and R1 never reads it, but it's fragile to any reordering.
- **Two copies of the benign key.** In item 1, `r1.BENIGN` and `outcome.score_r1` each define which items are completed. If the week changes, the false-positive rate quietly goes wrong.

I ran nothing from the repo. I read the commit from a `git archive` copy at `[local scratch path, redacted]`. Line counts are from `wc`. Cut sizes are estimates; I didn't apply any.