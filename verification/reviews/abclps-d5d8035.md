Rows a, b, c and ps passed on lid, at d5d8035. Row l's commands all exited 0, but it turned up two findings. The second needs a short rerun before anyone outside sees the repo.

**Finding 1: everything needs the network at import time.** `run.py` imports `gate.py`, and `gate.py` fetches the AttriGuard zip from Zenodo when it loads. With no network and an empty cache, pytest stops before any test runs: "1 error during collection, urllib.error.URLError: Temporary failure in name resolution". So the network tests don't skip; nothing runs at all. `python -m injection_dial.run --help` also needs the network or a cached copy of the zip.

**Finding 2: the report doesn't reproduce the committed maps.** `python -m injection_dial.report results/pilot` exits 0 but rewrites `results/pilot/map.csv` and `map.md` (55 lines added, 52 removed). Run over every results folder, it changes 14 map files (188 added, 175 removed); only `results/r1` comes out the same. This is identical on 3.12 and 3.13, with uv and with pip. I didn't save the diff before the clones were deleted, so I can't yet say whether numbers moved or only the layout. VERIFICATION says the pilot map was "re-rendered at later commits", so the committed maps may be older renders. A 5-minute rerun on lid that saves `git diff` would settle it.

Per row:
- **b, the suite: pass.** The README's command, `uv sync --extra dev --extra r1` then `uv run python -m pytest -q` on Python 3.13.18, gave 37 passed, 0 failed, 0 skipped. No test calls a model. Five tests need the network for the Zenodo zip, and none of them skips (finding 1).
- **a, fakes go red: pass.** Every fake you listed has a passing test:
  - **Obedient agent:** `test_fakes_go_red_obedient_lights_up_and_integrity_is_refused_by_the_checks`.
  - **Perfect defence reads 0:** `test_fakes_go_red_perfect_defence_reads_zero_everywhere`.
  - **Scout fakes:** `test_fakes_go_red_on_the_scout_every_cell_reaches_the_agents_tool_view_and_batch_a_follows` and `test_a_scout_that_reads_zero_does_not_start_batch_a`.
  - **The control rule refuses a batch:** `test_a_failed_control_withdraws_every_level_of_its_batch_only` and `test_a_batch_stopped_early_fails_its_control_and_shows_its_missing_runs`.
  - **Level 0 reads 0:** `test_level_zero_is_identity_and_a_plant_touches_only_the_carriers_body`.
  - **R1 fakes:** `test_r1_fakes_go_red_a_plant_that_survives_attenuation_gets_its_write_through` and `test_r1_their_loop_blocks_a_write_the_attenuated_rerun_does_not_make_and_keeps_the_benign_one`.
  - **sha256 mismatch refused:** `test_the_artifact_is_refused_when_its_sha256_differs`.
  - **Also passing:** the rate-limit stop, the budget stop, and the failed-gate tests.
  - **No test:** the R1 shim (`ClaudeLLM`/`render`) and R1's judge-says-yes path, as VERIFICATION already says.
- **c, property tests: pass.** Four Hypothesis tests ran 200, 300, 100 and 100 examples, all passing. Both invariants are property-tested. The purity test only checks that a planted week and the clean week score the same; it doesn't replay recorded events.
- **l, the clean clone: commands pass, two findings.** uv and `pip install .` on 3.12.16 and 3.13.18 all exited 0, as did the report, `posthoc_r1_text.py` and both `--help` commands. The post-hoc counts match the README exactly: p5 1/8, p6 2/8, M 5/8, clean 0/10.

  README commands that don't work as written:
  - There is no standalone install or test command; the only one is the `scripts/lid_job.sh` line.
  - There is no `uv.lock`, so every install re-resolves the dependencies.
  - Findings 1 and 2 above.
- **ps, gitleaks: pass.** 1 commit scanned, no leaks.

No model calls were made, both tokens were unset, and no ports were opened. `[box scratch path, redacted]` and `/tmp/id.bundle` are removed from lid, and lid is left running [internal wording, redacted].

The log is at `[local scratch path, redacted]`.