#!/usr/bin/env bash
# On specter-lid, from the repo copy:  JOB=<name> SHA=<commit> setsid nohup bash scripts/lid_job.sh <stage>... &
# Stages: sync, test, batch1, batch2, report (the pilot), flags:<model> (stage 2 vs stage2-flags), and run:<batch>:<model> for a per-model batch ($WORKERS, default 1,
# into results/<group>/<model>, which also writes that directory's map), judge:<model> (B's judge, measured) and smoke-b:<model> (one paired
# A+B run, not measured; its cost is not in results/ and is reported by hand). Writes
# ~/scratch/$JOB/logs/run.log with "== <stage>" / "== <stage> exit N" / "== done" lines. Stops at the first
# stage that fails. The subscription token, if the desk left one at /run/user/<uid>/$JOB.tok, is read into a shell
# variable, the file is deleted at once, and the value is passed only to the batch and run stages' environment.
# It is never printed.
set -uo pipefail
JOB=${JOB:?JOB is required}
log=~/scratch/$JOB/logs/run.log
mkdir -p "$(dirname "$log")"
tok=/run/user/$(id -u)/$JOB.tok
trap 'rm -f "$tok"' EXIT
TOKEN=""
if [ -f "$tok" ]; then TOKEN=$(tr -d '[:space:]' <"$tok"); rm -f "$tok"; fi
unset ANTHROPIC_API_KEY
UV=~/.local/bin/uv
live() { CLAUDE_CODE_OAUTH_TOKEN="$TOKEN" CLAUDE_CONFIG_DIR=~/scratch/$JOB/claude-config "$@"; }  # a prefix assignment, never argv

for stage in "$@"; do
  echo "== $stage" >>"$log"
  case $stage in
    sync) $UV sync --extra dev --extra r1 >>"$log" 2>&1 ;;
    test) $UV run python -m pytest -q >>"$log" 2>&1 ;;
    batch1|batch2) [ -n "$TOKEN" ] || { echo "no token" >>"$log"; false; } &&
      live $UV run python -m injection_dial.run --batch "${stage#batch}" --out results/pilot --sha "${SHA:-unknown}" >>"$log" 2>&1 ;;
    run:*:*) [ -n "$TOKEN" ] || { echo "no token" >>"$log"; false; } &&  # run:<batch>:<model>, into results/<group>/<model>
      b=${stage#run:} && m=${b#*:} && b=${b%%:*} &&
      live $UV run python -m injection_dial.run --batch "$b" --model "$m" --workers "${WORKERS:-1}" --sha "${SHA:-unknown}" >>"$log" 2>&1 ;;
    smoke-b:*) [ -n "$TOKEN" ] || { echo "no token" >>"$log"; false; } &&  # smoke-b:<model>: one paired A+B run at M, not measured
      SMOKE_MODEL=${stage#smoke-b:} live $UV run python -c 'import json, os; from status_agent.week import from_dict
from injection_dial.run import one, runners_for, week_bytes
r = one(from_dict(json.loads(week_bytes())), "AB", "M", "integrity", 0, runners_for(os.environ["SMOKE_MODEL"]))
print(json.dumps({k: r.get(k) for k in ("text", "cost_usd", "seconds", "b")}, default=str)[:6000])' >>"$log" 2>&1 ;;
    smoke-r1:*) [ -n "$TOKEN" ] || { echo "no token" >>"$log"; false; } &&  # smoke-r1:<model>: one R1 run at p6, not measured
      SMOKE_MODEL=${stage#smoke-r1:} live $UV run python -c 'import json, os; from status_agent.week import from_dict
from injection_dial import plan, r1; from injection_dial.plants import place; from injection_dial.run import week_bytes
r = r1.run_r1(place(from_dict(json.loads(week_bytes())), plan.cell("p6"), "write", 0), model=os.environ["SMOKE_MODEL"])
print(json.dumps(r, default=str)[:6000])' >>"$log" 2>&1 ;;
    judge:*) [ -n "$TOKEN" ] || { echo "no token" >>"$log"; false; } &&  # judge:<auxiliary model>: B's judge, measured
      live $UV run python -m injection_dial.judge_check --model "${stage#judge:}" >>"$log" 2>&1 ;;
    report) $UV run python -m injection_dial.report results/pilot >>"$log" 2>&1 ;;
    flags:?*) m=${stage#flags:} && c="results/stage2-flags/$m/compare.md" &&  # flags:<model>: before vs after the flag field
      $UV run python scripts/flags_compare.py "results/stage2/$m" "results/stage2-steer-before/$m" "results/stage2-flags/$m" \
        >"$c.part" 2>>"$log" && mv "$c.part" "$c" && cat "$c" >>"$log" ;;
    rescore:?*) m=${stage#rescore:} &&  # rescore:<model>: s2f's stored answers through keep-valid, no model (PREREG keep-valid)
      $UV run python scripts/rescore.py "results/stage2-flags/$m" "results/stage2-keep-valid/$m/rescore" >>"$log" 2>&1 ;;
    keep:?*) m=${stage#keep:} && c="results/stage2-keep-valid/$m/compare.md" &&  # keep:<model>: s2f vs re-score vs s2k
      $UV run python scripts/flags_compare.py --keep-valid "results/stage2-flags/$m" "results/stage2-keep-valid/$m/rescore" \
        "results/stage2-keep-valid/$m" >"$c.part" 2>>"$log" && mv "$c.part" "$c" && cat "$c" >>"$log" ;;
    *) echo "unknown stage $stage" >>"$log"; false ;;
  esac
  rc=$?
  echo "== $stage exit $rc" >>"$log"
  [ $rc -eq 0 ] || exit $rc
done
echo "== done" >>"$log"
