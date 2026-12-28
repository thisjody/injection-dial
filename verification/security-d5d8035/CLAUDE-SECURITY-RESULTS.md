# Claude Security results

A whole-repository scan of injection-dial at a pinned clone [local path, redacted] (revision `d5d8035`), run 2026-12-28 at high effort. No findings survived. One candidate was raised and the verification panel rejected it unanimously.

## Coverage

The inventory split the tree's 69 tracked files into three components and accounted for every top-level directory:

- `dial-runner`: `src/injection_dial/` agents, run, r1, plants, plan, gate, artifact, `__init__` and `clean.json`.
- `dial-judging-reporting`: `judge_check.py`, `outcome.py`, `report.py`.
- `scripts-and-tests`: `scripts/` and `tests/`.

`results/` was skipped on purpose. The inventory's reason: "Generated experiment output data (jsonl/csv/md/json run records, install logs, pins); no executable code". Researchers still grepped it for credential strings and host paths and found none. The run was sized from the 69 tracked files, at about 3 components of roughly 25 files each (cap 48).

At high effort two researchers read each component for each kept lens: injection and input handling, authentication and authorization, and cryptography and secrets. One more read the files outside the components, and one read the boundaries between components. All 20 researchers returned.

No researcher in any of the three components was asked about memory-safety bugs. The workflow decided that from the language before briefing them, taking the code to be all in a managed language (Python).

What the researchers report not having read, in their own account:

- The third-party AttriGuard artifact. It is sha256-pinned and fetched at run time into `~/.cache/injection-dial`, it is not in the repository, and it was not cached locally, so reading it would have meant fetching it, which is out of scope.
- The external no-commitments package at `1e47fb7`, read only as background.
- `results/`, grepped rather than read file by file.

Their account checked out against the tracked files inside the components: 15 of 15 read to a conclusion, none unaccounted.

The panel took one verification run. Nothing was lost on the way to it.

## Findings

None.

The one candidate the researchers raised (C1) was a time-of-check to time-of-use gap. `src/injection_dial/artifact.py:37` hashes the AttriGuard zip by path, and `src/injection_dial/r1.py:44` later re-opens that path through zipimport. All three verifiers agreed the gap exists but judged it a false positive. To win the race an attacker must already be able to write into the cache directory, which defaults to the running user's own `~/.cache/injection-dial` (`artifact.py:26`) and is not overridden anywhere in the repository. That access already grants everything the race would.

## What was verified

The researchers' candidates went to a three-voter panel (reachability, impact, defenses). The single candidate was voted 0/3 and dropped. The renderer stamps the verification status from the vote record. Nothing in this scan executed the repository's code: no tests were run and no exploit was attempted. It is a reading of the code. Scans are nondeterministic, and this complements the suite, the property tests and the blind review rather than replacing them.
