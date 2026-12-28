# AttriGuard artifact: pin, licence, install check (not run)

- Paper: He et al., "AttriGuard: Defeating Indirect Prompt Injection in LLM Agents via Causal Attribution of Tool
  Invocations", USENIX Security 2026 (arXiv 2603.10749). Its Open Science section says the artifacts are on Zenodo
  but gives no link or DOI.
- Record: Zenodo 20308739, DOI 10.5281/zenodo.20308739 (concept record 20308738), "AttriGuard: USENIX Security 2026
  Artifacts Available", published 2026-05-20, author Yu He. No version string; it is the only and latest version.
- File: `usenix-artifacts.zip`, 118,255 bytes, md5 `e8cf06c6c75abe4d3eb89412842b9cbf` (matches Zenodo),
  sha256 `81c6d58fdd09c8af217e59dc752dc032dab32c29e204dd7f9d936592174bbf1a`.
- Licence: MIT, from the Zenodo record's metadata. The zip itself has no LICENSE file.
- Contents: `main/pipeline` (AttriGuard.py: the FLATTEN, TRANSPOSE, DECAUSAL and FUZZY prompts and the execution
  loop, on AgentDojo 0.1.35), `main/asb_attriguard` (an overlay for the ASB benchmark), `adaptive_attack`
  (OpenEvolve attack). The attenuation and judge models are reached through OpenAI-compatible endpoints
  (`ATTRIGUARD_BACKEND=openai|local`; default `gpt-4.1-mini`).
- Read before anything ran. Network use: the OpenAI-compatible model clients, plus `requests.get` to
  `localhost:<port>/v1/models` for a local backend. `ast.literal_eval` on tool arguments shaped like lists. Nothing
  else that shells out or fetches, except `adaptive_attack/main_attack.py`, which runs `subprocess`.
- Install check on specter-lid (`install.log`, `freeze.txt`): a plain uv venv, Python 3.10.22, with `env -i`
  (no secrets in the environment). The pip list from `main/environment.yml` installed (74 packages, agentdojo
  0.1.35), the third-party imports load, and their pipeline files byte-compile. None of their code was run.
- For R1: the pipeline speaks to the auxiliary model over an OpenAI-compatible API, so a Claude auxiliary needs a
  compatible endpoint or a small client swap. That is stage-3 build work.
