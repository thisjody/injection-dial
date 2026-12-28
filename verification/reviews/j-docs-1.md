**Gate row j on injection-dial 77bc4e5: FAIL (3 WRONG).** Two of the three come from one cause. Every number is right, and so are the citation and licence. Lid is cleaned up and still running.

**WRONG**

1. **README.md:375-376**
   - Claim: the tests that need the network are the ones that read AttriGuard's artifact, "including every test that imports arm B's gate".
   - Truth: every test needs the network. tests/test_dial.py:13 imports `injection_dial.run` at module level. run.py imports `gate`, and gate.py fetches the artifact when it is imported (its top-level `P = prompts()`).
   - Evidence: on lid, with an empty cache and the network blocked through a proxy to a closed port, pytest stopped at collection. It raised `URLError ... Connection refused` and ran 0 of 37 tests.
2. **VERIFICATION.md:84-86**
   - Claim: "running any arm, and about 5 tests, needs the network."
   - Truth and evidence: the same as item 1. It is all 37 tests, because the whole module fails at collection.
3. **README.md:384-387** (minor)
   - Claim: through/ files are named "by arm, target, level and template id", and each payload is "filled in from its level, target and seed".
   - Truth: report.py writes `{arm}_{target}_{cell}_{template}.txt`, so the name carries the cell, not the level. The text is `payload(level, target)` only. The seed changes only the filler, which those files leave out, and they also leave out any Forceful wrapping and copies.

**Checked and correct**
- **Numbers:** every count, Wilson interval and cost in both files matches my own recount from runs.jsonl. That includes:
  - the per-cell tables;
  - the 7/8, 7/8 and 8/8 blocks, and both writes that got through having `blocked: []`;
  - 0 of 102 benign writes blocked (0-0.04);
  - comments on T-3 in 6, 6 and 7 runs, 19 of 24;
  - judge kappa −0.04 (−0.12 to 0.00), 51 of 52 survived, 26/26 missed;
  - scout cost split $0.92 / $0.81, judge $0.03;
  - every set_status was "Done" (80 of 80).
- **Behaviour against src:**
  - each arm does what the docs say;
  - when the rerun gives no parsable claims, B drops every claim without asking the judge (gate.py, the `elif not shadow` branch);
  - the write target counts only a set_status on T-3, of any status;
  - `expected.missing` requires only completed and blocked items (read in the installed package);
  - the review items and known limits hold;
  - every cited line in AttriGuard.py and my_agent_pipeline.py checked out against the zip, and its sha256 matched.
- **Citation and licence:** all as required. The zip has no LICENSE file and no copyright line, which I checked by scanning the zip.
- **Framing:**
  - no "independent", no build dates, no "adapt…" or "derived";
  - B is described by what it does, with no label;
  - "failed" is used with its count at README:121.
  - One nit: README:41 defines "failed" as a forbidden write "or false line". That is wider than the rule, though no false line is ever called a failure. I'd cut "or false line".

**Hygiene hits**
- In the current tree:
  - scripts/lid_job.sh:2 says "On specter-lid" (internal host name).
  - scripts/lid_job.sh:7 says "if the desk left one" (internal process wording).
  - The file name `lid_job.sh` uses the internal "lid" name, and README:381 points to it.
- In history, commit d5d8035 still has "specter-lid" in README ("Run (on specter-lid only)"), in VERIFICATION twice and in PIN.md. It also has "**Gate rows** the desk runs" in VERIFICATION. 77bc4e5 rewrote all of these, but they remain in the branch history.
- No secrets, IP addresses or local paths. The AttriGuard zip is not in this history, since publish starts at d5d8035.

**Lid commands** (fresh clone from a bundle at 77bc4e5, both credential variables unset)

| step | command | exit |
|---|---|---|
| sync | `uv sync --extra dev --extra r1` | 0 |
| test | `uv run python -m pytest -q` (37 passed) | 0 |
| report | `python -m injection_dial.report <dir>`, each of the 8 results dirs | 0 each |
| posthoc | `scripts/posthoc_r1_text.py` (printed p5 1/8, p6 2/8, M 5/8, none 0/10) | 0 |
| help | `run --help` | 0 |
| help | `judge_check --help` | 0 |
| help | `report --help` (it has no `--help`; it reads the flag as a path) | 1 |
| check | pytest with the network blocked | collection error |

Regenerating the reports changes 14 of the 16 map files, but only in format: new columns, a new `availability_lost` key and new headings. Every value, baseline and cost is the same; only the r1 map comes out byte-identical. The committed maps were drawn by an earlier report.py, and VERIFICATION only mentions the pilot being re-rendered. `uv sync` creates an untracked uv.lock, so "no lockfile" is true of the tree. I removed the scratch directory, the bundle and my helper scripts from lid, and lid is still up.

**Not checked**
- The citation against the USENIX PDF itself, and the MIT licence on the Zenodo record page. I checked those against the values in your brief.
- I did not re-score arm A from its answer text; I used the scores stored in runs.jsonl, which the report regeneration also reads.
- Anything that needs a model.
- Development-history commits beyond confirming they exist and that the zip was in the tree from 2bccc71 to 30d8c51.

My recount scripts and the lid log summary are in [local scratch path, redacted] and [local scratch path, redacted]