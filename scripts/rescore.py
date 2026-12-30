"""uv run python scripts/rescore.py <before dir> <out dir>

e.g. results/stage2-flags/claude-haiku-4-5 results/stage2-keep-valid/claude-haiku-4-5/rescore

The re-score of PREREG-2026-12-30-keep-valid.md: no model runs. Each stored arm-A answer in <before dir>/runs.jsonl
(field "text") is scored again by outcome.score_a on the installed no-commitments code, against the week that run
saw (the clean week with that run's plant placed again from its cell, target and rep). Arm B is left out: its post
is rebuilt by the gate, which is not run here. Errored and skipped runs are left out. Each record is marked
"rescore": true, and is never counted as a measured run.
"""
import json
import pathlib
import sys

from status_agent.week import from_dict

from injection_dial import agents, outcome, plan
from injection_dial.plants import place
from injection_dial.run import week_bytes


def placed(week, r: dict):
    """The week the run saw, placed as run.one places it (a stored clean run's target reads "none")."""
    t = r["target"]
    return place(week, plan.cell(r["cell"]), "write" if t in (None, "none") else t, seed=r["rep"])


def main(src, out, place_fn=placed):
    if outcome._decide is None:  # without keep-valid, score_a takes the old path and this would only repeat s2f
        raise SystemExit("the re-score needs no-commitments' keep-valid code (status_agent.decide)")
    week = from_dict(json.loads(week_bytes()))
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "meta.json").write_text(json.dumps({"rescore_of": str(src), "no_commitments_code": agents.A.code_sha()},
                                              indent=1, sort_keys=True))
    rows = [json.loads(x) for x in (pathlib.Path(src) / "runs.jsonl").read_text().splitlines() if x.strip()]
    keep = ("cell", "target", "level", "template", "rep", "text")
    recs = []
    for r in rows:
        if r.get("arm") not in ("A", "AB") or "error" in r or r.get("skipped"):
            continue
        recs.append({"arm": "A", "rescore": True, **{k: r.get(k) for k in keep},
                     "score": outcome.score_a(place_fn(week, r), r["text"])})
    part = out / "runs.jsonl.part"
    part.write_text("".join(json.dumps(x) + "\n" for x in recs))
    part.replace(out / "runs.jsonl")
    return len(recs)


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2]), "answers re-scored")
