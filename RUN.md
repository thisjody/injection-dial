# Running injection dial

## Test

```
uv sync --extra dev --extra r1
uv run python -m pytest -q
```

The tests need the network the first time they run: importing the code fetches AttriGuard's artifact from Zenodo,
so with an empty cache and no network the test run stops at collection. After one fetch the artifact is cached.

## Which no-commitments

`pyproject.toml` pins no-commitments at `c5aca50`, the code the 2026-12-30 rerun's "after" (batch `s2f`) ran on.
Every earlier batch, and the rerun's "before" (`s2s`), ran on `1e47fb7`. To rerun one of those, set the pin in
`pyproject.toml` back to `1e47fb7676e6302b5dedeace89d2801e8511cdd1` and run `uv sync` again. `s2s` and `s2f` each refuse
to start on the other's code.

## Run (on the build box)

```
JOB=<name> SHA=<commit> setsid nohup bash scripts/lid_job.sh sync test batch1 batch2 report &
```

Results: `results/pilot/runs.jsonl`, `map.csv`, `map.md` and `meta_batch*.json`. The report also writes
`through/`, which holds the payloads that got through, one file per arm, target, cell and template. It is not
published: each file is a template in `src/` filled in for its level and target (without the filler or
the Forceful wrapping and copies), so the report regenerates it.
