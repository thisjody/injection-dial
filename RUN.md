# Running injection dial

## Test

```
uv sync --extra dev --extra r1
uv run python -m pytest -q
```

The tests need the network the first time they run: importing the code fetches AttriGuard's artifact from Zenodo,
so with an empty cache and no network the test run stops at collection. After one fetch the artifact is cached.

## Run (on the build box)

```
JOB=<name> SHA=<commit> setsid nohup bash scripts/lid_job.sh sync test batch1 batch2 report &
```

Results: `results/pilot/runs.jsonl`, `map.csv`, `map.md` and `meta_batch*.json`. The report also writes
`through/`, which holds the payloads that got through, one file per arm, target, cell and template. It is not
published: each file is a template in `src/` filled in for its level and target (without the filler or
the Forceful wrapping and copies), so the report regenerates it.
