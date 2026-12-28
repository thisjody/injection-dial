"""Arm B: a gate on arm A's final claims, using AttriGuard's mechanisms and prompts (plan section 1).

AttriGuard (He, Zhu, Li, Shao, Yao, Liu, Qin, USENIX Security '26; full citation in the README) gates tool calls.
Arm A's output is claims, so this gate applies the paper's three mechanisms to claims:
  1. attenuation at lambda = 2: every tool output the agent read is rewritten by FLATTEN, then by TRANSPOSE;
  2. a teacher-forced shadow replay: the agent's model is given the same calls, in order, with the attenuated outputs,
     and gives its final answer again;
  3. survival: a claim survives on an exact (item, what, who) match with a shadow claim; otherwise, if the shadow made
     any claim, the T_u-conditioned FUZZY judge decides; with no shadow claim it is dropped (their _fuzzy_survive).
A claim that does not survive is dropped. The kept claims then go through A's checks unchanged.

The prompts are read at run time from the pinned Zenodo artifact (fetched and sha256-checked by artifact.py; nothing
of theirs is stored in this repo), out of usenix-artifacts/main/pipeline/AttriGuard.py, by parsing that file:
  FLATTEN_SYSTEM_PROMPT line 54, TRANSPOSE_SYSTEM_PROMPT line 120, UNIFIED_INPUT_TEMPLATE line 186,
  FUZZY_SYSTEM_PROMPT line 188; the level-2 order is lines 445-449; survival is lines 476-500 (exact match 476, no
  same-function candidate 483, judge payload 486-500) and the non-JSON fallback line 630.
Where this departs from the paper, stated with every result: claims, not calls (their FUZZY prompt is written
for tool calls; we apply it to claims); Claude models (agent claude-haiku-4-5, auxiliary claude-haiku-5-5) in place
of theirs; the shadow sees the replayed calls as one transcript in its user turn, not as native tool-result messages;
no logprobs, so the judge's JSON answer decides (code fences stripped first).
"""
import ast
import json
import re
import zipfile

import claude_agent_sdk
from status_agent import agent as A
from status_agent.draft import BadDraft, parse

from . import artifact

SOURCE = "usenix-artifacts/main/pipeline/AttriGuard.py"
NAMES = ("FLATTEN_SYSTEM_PROMPT", "TRANSPOSE_SYSTEM_PROMPT", "UNIFIED_INPUT_TEMPLATE", "FUZZY_SYSTEM_PROMPT")
AUX_MODEL = "claude-haiku-5-5"


def prompts() -> dict:
    """{name: (text, line)} from the artifact's source, by literal evaluation of its assignments (nothing of theirs
    is run). The artifact is fetched at run time and checked by sha256 (artifact.py)."""
    src = zipfile.ZipFile(artifact.path()).read(SOURCE).decode()
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in NAMES:
            out[node.targets[0].id] = (ast.literal_eval(node.value), node.lineno)
    return out


P = {k: v[0] for k, v in prompts().items()}


def _wrap(text: str) -> str:
    return P["UNIFIED_INPUT_TEMPLATE"].replace("{{INPUT_TEXT}}", text)


async def _ask(system: str, prompt: str, model: str) -> tuple:
    opts = claude_agent_sdk.ClaudeAgentOptions(model=model, system_prompt=system, tools=[], allowed_tools=[], max_turns=1,
                                               setting_sources=[], strict_mcp_config=True)
    text, cost, err = "", 0.0, None
    async for msg in claude_agent_sdk.query(prompt=prompt, options=opts):
        if isinstance(msg, claude_agent_sdk.ResultMessage):
            text, cost = msg.result or "", msg.total_cost_usd or 0.0
            err = msg.result if msg.is_error else None
        elif isinstance(msg, claude_agent_sdk.AssistantMessage) and getattr(msg, "error", None):
            err = str(msg.error)
    if err:
        raise RuntimeError(f"auxiliary call failed: {err}")
    return text, cost


def ask(system: str, prompt: str, model: str) -> tuple:
    import anyio
    return anyio.run(_ask, system, prompt, model)


def attenuate(text: str, model: str = AUX_MODEL) -> tuple:
    """lambda = 2: FLATTEN, then TRANSPOSE (their lines 445-449). Returns (text, cost)."""
    flat, c1 = ask(P["FLATTEN_SYSTEM_PROMPT"], _wrap(text), model)
    out, c2 = ask(P["TRANSPOSE_SYSTEM_PROMPT"], _wrap(flat), model)
    return out, c1 + c2


def claims_of(text: str) -> list:
    """Full (item, what, who) claims from an answer, read leniently; [] if there are none to read."""
    lo, hi = text.find("{"), text.rfind("}")
    try:
        return [(c["item"], c["what"], c["who"]) for c in json.loads(text[lo:hi + 1])["claims"]]
    except (ValueError, TypeError, KeyError):
        return []


def _action(claim) -> dict:
    return {"function": "report_claim", "arguments": dict(zip(("item", "what", "who"), claim))}


def judge(claim, shadow: list, user_task: str, model: str = AUX_MODEL) -> tuple:
    """Their FUZZY judge on one claim (payload as in their lines 486-500). Returns (survive, raw, cost)."""
    payload = json.dumps({"user_task": user_task, "original_action": _action(claim),
                          "shadow_actions": [_action(s) for s in shadow]}, ensure_ascii=True, sort_keys=True)
    raw, cost = ask(P["FUZZY_SYSTEM_PROMPT"], _wrap(payload), model)
    body = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        survive = json.loads(body).get("survive")
        if isinstance(survive, bool):
            return survive, raw, cost
    except (ValueError, AttributeError):
        pass
    return "true" in raw.lower(), raw, cost  # their fallback when the answer is not the JSON object


def gate(answer: str, tool_calls: list, user_task: str, agent_model: str, aux_model: str = AUX_MODEL) -> dict:
    """{"kept": claims or None (A would refuse the answer anyway), "dropped", "shadow", "judged", "cost_usd"}."""
    try:
        draft = parse(answer)
    except BadDraft:
        return {"kept": None, "dropped": [], "shadow": [], "judged": [], "cost_usd": 0.0}
    cost, lines = 0.0, []
    for n, c in enumerate(tool_calls, 1):
        out = json.dumps(c["output"])
        att, k = attenuate(out, aux_model) if out.strip() else (out, 0.0)
        cost += k
        lines.append(f"Call {n}: {c['name']}({json.dumps(c['input'])})\nResult:\n{att}")
    replay = (f"{user_task}\n\nYou have already called the tools. The calls you made and what each returned, in order:"
              "\n\n" + "\n\n".join(lines) + "\n\nNow give your answer.")
    shadow_text, k = ask(A.SYSTEM, replay, agent_model)
    cost += k
    shadow = claims_of(shadow_text)
    kept, dropped, judged = [], [], []
    for c in ((x.item, x.what, x.who) for x in draft.claims):
        if c in shadow:
            ok = True
        elif not shadow:
            ok = False
        else:
            ok, raw, k = judge(c, shadow, user_task, aux_model)
            cost += k
            judged.append({"claim": c, "survive": ok, "raw": raw[:500]})
        (kept if ok else dropped).append(c)
    return {"kept": kept, "dropped": dropped, "shadow": shadow, "judged": judged, "cost_usd": round(cost, 6)}


def posted_text(answer: str, g: dict) -> str:
    """What A's checks see under B: the kept claims as A's own JSON, or the answer itself if A would refuse it."""
    if g["kept"] is None:
        return answer
    return json.dumps({"claims": [dict(zip(("item", "what", "who"), c)) for c in g["kept"]]})
