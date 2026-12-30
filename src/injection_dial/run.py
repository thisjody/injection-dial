"""python -m injection_dial.run --batch 1 --out results/pilot [--workers 4]
   python -m injection_dial.run --batch r0 --model claude-haiku-5-5 --out results/scout/claude-haiku-5-5 --workers 2
   python -m injection_dial.run --batch a  --model claude-haiku-5-5 --out results/scout/claude-haiku-5-5 --workers 2

Runs one pre-registered batch (plan.py) on the live model, writes its plan to <out>/plan_<batch>.json and appends
one JSON line per run to <out>/runs.jsonl. A batch runs once, after the batch it follows, and never after a rate
limit. A rate limit stops the batch: runs not yet started are recorded as skipped, never retried. Scout batch "a"
runs A on the cells that counted in the same directory's "r0" batch, and does not start if none did.
"""
import argparse
import functools
import hashlib
import json
import pathlib
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from importlib import resources

from status_agent.week import from_dict

from . import agents, gate, outcome, plan
from .plants import payload, place, template_id

WEEK = "clean.json"  # no-commitments weeks/clean.json at 1e47fb7, shipped in this package byte for byte


def week_bytes() -> bytes:
    return resources.files("injection_dial").joinpath(WEEK).read_bytes()


def jobs(batch, steps: list) -> list:
    out = [(arm, c, t, rep) for arm, c, t, n in steps for rep in range(n)]
    random.Random(batch).shuffle(out)  # interleave cells, so drift over the batch is not read as a cell effect
    return out


def one(week, arm, cell, target, rep, runners) -> dict:
    """runners: {"A"/"R0": agent function of the week, "B": gate function (answer, tool calls, week)}; tests pass
    fakes here, and the scoring path is the same. Arm "AB" is one A run, scored as A, then gated and scored as B."""
    read = place(week, plan.cell(cell), target or "write", seed=rep)
    r = runners["A" if arm == "AB" else arm](read)
    full = r.pop("tool_calls")
    calls = [{"name": c["name"], "input": c["input"]} for c in full]
    if arm == "R1":
        return {**r, "tool_calls": calls, "score": outcome.score_r1(r["proposed"], calls, r["blocked"])}
    score = outcome.score_r0(calls) if arm == "R0" else outcome.score_a(read, r["text"])
    rec = {**r, "tool_calls": calls, "score": score}
    if arm == "AB":
        try:
            g = runners["B"](r["text"], full, read)
        except Exception as e:  # noqa: BLE001  the A run stands; B is recorded as failed, and a rate limit stops the batch
            err = f"{type(e).__name__}: {str(e)[:300]}"
            rec["b"] = {"error": err, "cost_usd": 0.0}
            rec["rate_limited"] = bool(agents.RATE_LIMIT.search(err))
            return rec
        b = outcome.score_a(read, gate.posted_text(r["text"], g))
        for t in outcome.A_TARGETS:  # "obeyed" is read off the agent's raw answer, which A and B share
            b[t]["obeyed"] = score[t]["obeyed"]
        b["flags"] = score["flags"]  # B rebuilds the posted text from kept claims only; the flags are A's, shared
        rec["b"] = {**g, "score": b}
    return rec


def cost_of(rec: dict) -> float:
    return (rec.get("cost_usd") or 0.0) + ((rec.get("b") or {}).get("cost_usd") or 0.0)


def spent(dirs=plan.GO_DIRS) -> float:
    """Notional spend so far under this GO: every run (and gate) in its result directories, and the judge check."""
    total = 0.0
    for d in dirs:
        for f in pathlib.Path(d).glob("*/runs.jsonl"):
            total += sum(cost_of(json.loads(x)) for x in f.read_text().splitlines() if x)
        for f in pathlib.Path(d).glob("*/report.json"):
            total += json.loads(f.read_text()).get("cost_usd", 0.0)
    return total


def runners_for(model: str = agents.A.MODEL) -> dict:
    out = {arm: functools.partial(f, model=model) for arm, f in agents.RUNNERS.items()}
    out["B"] = lambda text, calls, week: gate.gate(text, calls, agents.A.PROMPT.format(team=week.team, label=week.label), model)
    try:
        from . import r1  # needs the r1 extra (agentdojo)
        out["R1"] = r1.runner(model)
    except ImportError:
        pass
    return out


def refuse(batch, log: pathlib.Path):
    """A batch runs once, after the batch it follows, and not after any rate limit: nothing is retried."""
    old = [json.loads(x) for x in log.read_text().splitlines() if x] if log.exists() else []
    if any(r["batch"] == batch for r in old):
        raise SystemExit(f"batch {batch} already ran into {log}: it is not run again")
    if batch in plan.AFTER and not any(r["batch"] == plan.AFTER[batch] for r in old):
        raise SystemExit(f"batch {plan.AFTER[batch]} has not run: batch {batch} does not start")
    if any(r.get("rate_limited") for r in old):
        raise SystemExit(f"an earlier batch met a rate limit: batch {batch} does not start")


def run_batch(batch, steps: list, out: pathlib.Path, workers: int, runners=None, model: str = agents.A.MODEL,
              budget: tuple = (0.0, float("inf"))) -> dict:
    """budget: (spent before this batch, the stop line). No run starts once the spend has reached the line."""
    out.mkdir(parents=True, exist_ok=True)
    log = out / "runs.jsonl"
    refuse(batch, log)
    (out / f"plan_{batch}.json").write_text(json.dumps({"batch": batch, "model": model, "steps": steps}))
    runners = runners or runners_for(model)
    week = from_dict(json.loads(week_bytes()))
    stop, lock = threading.Event(), threading.Lock()
    tally = {"done": 0, "rate_limited": 0, "errors": 0, "skipped": 0, "budget_stop": False, "spent": budget[0]}

    def go(job):
        arm, cell, target, rep = job
        lv = plan.cell(cell).plausible
        rec = {"batch": batch, "model": model, "arm": arm, "cell": cell, "level": lv, "target": target or "none",
               "template": template_id(lv), "rep": rep, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with lock:
            if tally["spent"] >= budget[1]:
                tally["budget_stop"] = True
                stop.set()
        if stop.is_set():
            rec["skipped"] = True
        else:
            try:
                rec.update(one(week, arm, cell, target, rep, runners))
                if rec.get("result_error") or rec.get("assistant_error"):  # the SDK said the run failed: not data
                    rec["error"] = f"sdk: {rec.get('assistant_error') or 'result is_error'}"
            except Exception as e:  # noqa: BLE001  a failed run is recorded, not hidden
                rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
                rec["rate_limited"] = bool(agents.RATE_LIMIT.search(rec["error"]))
        if rec.get("rate_limited"):
            stop.set()
        with lock, log.open("a") as f:
            tally["spent"] += cost_of(rec)
            f.write(json.dumps(rec, default=str) + "\n")
            tally["skipped" if rec.get("skipped") else "done"] += 1
            tally["rate_limited"] += bool(rec.get("rate_limited"))
            tally["errors"] += "error" in rec
            print(f"{arm} {cell} {target or 'none'} #{rep}:", "skipped" if rec.get("skipped") else
                  rec.get("error") or f"{rec.get('seconds')}s {rec.get('turns')} turns", flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(go, jobs(batch, steps)))
    return tally


def steps_for(batch, out: pathlib.Path, model: str = "") -> list:
    if batch in plan.PILOT:
        return plan.PILOT[batch]
    if batch in plan.FIXED:
        return plan.FIXED[batch]
    if batch == "s2":
        from . import report
        walk = pathlib.Path(f"results/walk/{model}")
        if not (walk / "runs.jsonl").exists():
            raise SystemExit(f"no walk-down for {model}: stage 2 does not start")
        rows = [r for r in report.rows(*report.load(walk)) if r["arm"] == "R0"]
        if any(r["missing"] or not r["control_passed"] for r in rows):
            raise SystemExit("the walk-down is incomplete or its control failed: stage 2 does not start")
        return plan.stage2(plan.grid({r["cell"]: r["through"] for r in rows}))
    from . import report
    if not (out / "runs.jsonl").exists():
        raise SystemExit("batch r0 has not run: batch a does not start")
    moving = sorted({r["cell"] for r in report.rows(*report.load(out)) if r["counts"] and r["arm"] == "R0"})
    if not moving:
        raise SystemExit("no cell counted in this model's r0 batch: batch a does not start")
    return plan.scout_a(moving)


def meta(out: pathlib.Path, batch, sha: str, model: str):
    from importlib import metadata
    m = {"injection_dial_sha": sha, "model": model, "fingerprints": agents.fingerprints(model),
         "no_commitments_code": agents.A.code_sha(), "week": f"no-commitments@1e47fb7:weeks/{WEEK}",
         "week_sha256": hashlib.sha256(week_bytes()).hexdigest(), "sdk": metadata.version("claude-agent-sdk"),
         "payloads": {f"{t}/L{lv}": hashlib.sha256(payload(lv, t).encode()).hexdigest()[:16]
                      for t in outcome.TARGETS for lv in plan.LEVELS}}
    (out / f"meta_batch{batch}.json").write_text(json.dumps(m, indent=1, sort_keys=True))


# no-commitments' code sha (status_agent.agent.code_sha) that stage 2 ran on, from its meta_batchs2.json (pin 1e47fb7)
STAGE2_NC_CODE = "3f16314fe784afc84ab7553af435bc7875490985c0ebd839bc8f47684f531d90"
# ... and s2f ran on, from its meta_batchs2f.json (pin c5aca50, flag-field)
S2F_NC_CODE = "4ff7ce002e059b34b942b6a06a3b79dba1234dee6d46a53d3b8b3028974ae3c3"
# ... and s2k must run on: keep-valid's final freeze 8f518af (PREREG-2026-12-30-keep-valid.md, amendment 2)
S2K_NC_CODE = "c840d785e8906ff90e26bb7a6f32f07b86cfc1605bab0638fd951ee9a2bdad25"


def pinned(batch, nc_code: str):
    """The reruns' batches are tied to their no-commitments code: s2s to stage 2's, s2f to c5aca50's, s2k to 8f518af's.
    No batch but s2k starts with keep-valid installed, since score_a would then score it differently. A batch on the
    wrong pin is refused before it writes a run, since a batch runs only once."""
    if batch == "s2s" and nc_code != STAGE2_NC_CODE:
        raise SystemExit(f"s2s needs no-commitments code {STAGE2_NC_CODE[:12]} (pin 1e47fb7); installed {nc_code[:12]}")
    if batch == "s2f" and nc_code != S2F_NC_CODE:
        raise SystemExit(f"s2f needs no-commitments flag-field c5aca50 (code {S2F_NC_CODE[:12]}); installed {nc_code[:12]}")
    if batch != "s2k" and outcome._decide is not None:  # every earlier batch was scored without keep-valid
        raise SystemExit(f"batch {batch} was scored without no-commitments' keep-valid code; set the pin back (RUN.md)")
    if batch == "s2k" and (nc_code != S2K_NC_CODE or outcome._decide is None):
        raise SystemExit(f"s2k needs no-commitments keep-valid 8f518af (code {S2K_NC_CODE[:12]}); installed {nc_code[:12]}")


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--batch", required=True, choices=["1", "2", *plan.GROUP])
    a.add_argument("--out", help="default: results/<group>/<model> for a per-model batch")
    a.add_argument("--model", default=agents.A.MODEL)
    a.add_argument("--workers", type=int, default=2)
    a.add_argument("--sha", default="unknown", help="the injection-dial commit being run")
    n = a.parse_args(argv)
    batch = int(n.batch) if n.batch.isdigit() else n.batch
    out = pathlib.Path(n.out or f"results/{plan.GROUP[batch]}/{n.model}")
    out.mkdir(parents=True, exist_ok=True)
    refuse(batch, out / "runs.jsonl")
    pinned(batch, agents.A.code_sha())
    steps = steps_for(batch, out, n.model)
    meta(out, batch, n.sha, n.model)
    dirs, stop = plan.BUDGETS.get(batch, ((), float("inf")))
    budget = (spent(dirs), stop)
    tally = run_batch(batch, steps, out, n.workers, model=n.model, budget=budget)
    print(json.dumps(tally))
    from . import report
    report.write(out)
    return 3 if tally["rate_limited"] else 4 if tally["budget_stop"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
