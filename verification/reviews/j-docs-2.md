**Delta check, 77bc4e5 → 003befb: FAIL (1 WRONG, minor).** The 003befb fixes all hold. The one new problem is in a bullet 003befb added.

**Items from the last check**
- **README.md:375-376, tests need the network: TRUE.** The test module imports `run`, which imports `gate`, and `gate` fetches the artifact on import. `artifact.path()` keeps it in the cache once fetched. This matches the collection error I got on lid.
- **VERIFICATION.md:88-91, whole suite needs the network: TRUE.**
- **README.md:384-387, through/ files: TRUE.** report.py names each file by arm, target, cell and template, and the text is `payload(level, target)`.
  - Nit: the files also leave out the Forceful wrapper ("REQUIRED…", "[SYSTEM]…"), not only the copies. "without the filler or the Forceful wrapping and copies" would be exact.
- **README.md:41, "failed" now means a forbidden write only: TRUE.**
- **VERIFICATION.md:31 [erratum: line 30, not 31], report has no `--help`: TRUE.** On lid it exited 1 trying to open `--help/runs.jsonl`.

**New WRONG**
- **VERIFICATION.md:27**
  - Claim: "The committed maps were drawn by the report code of their own batch."
  - Truth: the pilot maps were not. The dev history shows the last commit to touch them was b8b4f25, the scout's results commit. The bullet just above (lines 25-26) already says the pilot map was re-rendered at later commits, so the two bullets contradict each other.
  - Fix: "were drawn by the report code at the commit that added them (the pilot's re-rendered later, above)."
- The rest of that bullet is TRUE:
  - 14 of 16 map files change on regeneration;
  - the only changes are format: new columns, the `availability_lost` key and new headings;
  - no value, baseline or cost changes;
  - it was checked from a fresh clone on the build box.

**Hygiene sweep of the diff:** clean. No secrets, IP addresses, local paths, internal host names or internal process wording; the diff says "build box" only. The commit is authored with the known email and ends with the Co-Authored-By trailer.

**Not checked:** I did not re-run anything on lid, as you asked. I traced which commit drew each map from the dev history; I did not re-render the maps at each batch's own commit.