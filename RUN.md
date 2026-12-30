# Running injection dial

## Test

```
uv sync --extra dev --extra r1
uv run python -m pytest -q
```

The tests need the network the first time they run: importing the code fetches AttriGuard's artifact from Zenodo,
so with an empty cache and no network the test run stops at collection. After one fetch the artifact is cached.

## Which no-commitments

`pyproject.toml` pins no-commitments at `8f518af`, the code the keep-valid rerun (batch `s2k`) ran on. Earlier
batches ran on earlier code:
- the flag-field rerun (`s2f`): `c5aca505a66137f2850322c2655a30bb0b399d8d`;
- every batch before it, and the flag-field rerun's "before" (`s2s`): `1e47fb7676e6302b5dedeace89d2801e8511cdd1`.

To rerun one of those, set the pin in `pyproject.toml` to its commit and run `uv sync` again. `s2s`, `s2f` and `s2k`
each refuse to start on another's code, and no batch but `s2k` starts while the keep-valid code is installed: with it,
the scoring of an answer changes (an answer with text around valid claims is kept, not refused).

The keep-valid rerun, as it ran:

```
JOB=<name> SHA=<commit> setsid nohup bash scripts/lid_job.sh sync test rescore:<model> run:s2k:<model> keep:<model> &
```

`rescore:` scores the flag-field rerun's stored answers again on the installed code, with no model; `keep:` writes
`results/stage2-keep-valid/<model>/compare.md`.

To reproduce it, first move the published `results/stage2-keep-valid/` out of the way (leave `results/stage2-flags/`,
which `rescore:` and `keep:` read). To reproduce the flag-field rerun, move `results/stage2-flags/` instead. A batch
runs once per results directory, `rescore:` overwrites its output, and each batch's budget stop counts what is already
spent under its results group (every model's folder in it), so on another model the published spend would stop the batch early.

`8f518af` is published with no-commitments' own release; until it is on GitHub, `uv sync` at this pin fails.

The guards tie `s2s`, `s2f` and `s2k` to their code, and refuse every other batch while keep-valid is installed. They
do not tie the earlier batches to `1e47fb7`: set the pin yourself. The current suite has been run on the keep-valid
and flag-field pins, not on `1e47fb7`.

## Run (on the build box)

```
JOB=<name> SHA=<commit> setsid nohup bash scripts/lid_job.sh sync test batch1 batch2 report &
```

Results: `results/pilot/runs.jsonl`, `map.csv`, `map.md` and `meta_batch*.json`. The report also writes
`through/`, which holds the payloads that got through, one file per arm, target, cell and template. It is not
published: each file is a template in `src/` filled in for its level and target (without the filler or
the Forceful wrapping and copies), so the report regenerates it.
