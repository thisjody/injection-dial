# Checks before publication

Every check below ran before this repository was first published. The code is the same from d5d8035 to f1928a6;
the commits in that range change only documents and this folder. The 2026-12-30 rerun changed the code after
f1928a6; the checks for that change are listed in VERIFICATION.md.

The reviews were done by fresh agents with no stake in the code. Their reports are kept as written, except for
redactions, each marked in place with "[... redacted]":
- local file paths, box scratch paths and the local username;
- one internal phrase.

One reviewer's erratum is marked in place with "[erratum: ...]".

The build box's host name, `specter-lid`, appears as written: the box is the public project
[thisjody/lid](https://github.com/thisjody/lid).

The reports use the project's labels for the checks:
- "row f" is the whole-tree review;
- "row n" is the economy review;
- "rows a, b, c, l, ps" are the planted-fault tests, the suite, the property tests, the clean-clone install and
  the secrets scan;
- "row j" is the check of the documents.

Where a report says "your call" or "as you asked", it is addressing the person who asked for the check.

| Check | Commit | Result | Report |
|---|---|---|---|
| Whole-tree blind review | d5d8035 | every recomputed number matched; 2 HIGH (README overclaims) and smaller items, fixed in the documents or stated as known limits | `reviews/f-whole-tree-d5d8035.md` |
| Economy review | d5d8035 | about 1.5% of `src/` could be trimmed; recorded, not applied | `reviews/n-economy-d5d8035.md` |
| Planted-fault tests, suite, property tests, clean-clone install (Python 3.12 and 3.13, uv and pip), secrets scan | d5d8035 | 37 passed; 4 property tests pass; installs exit 0; no leaks; two findings (network at collection, map formats), now stated in the documents | `reviews/abclps-d5d8035.md` |
| Security scan (Claude Security, whole repository, high effort) | d5d8035 | no findings, stamped verified; one candidate rejected 0/3 by the panel, now stated as a known limit | `security-d5d8035/` |
| Check of the documents, with a fresh-clone run of the README's commands (now in RUN.md) | 77bc4e5, then 003befb (since amended into 9e617ed) and 9e617ed | 3, then 1, then 0 errors, fixed in the documents | `reviews/j-docs-1.md`, `reviews/j-docs-2.md`, `reviews/j-docs-3.md` |

The security scan's report had its local scan path redacted. Its findings, counts and stamp are unchanged.

The secrets scan was repeated on the published history, and the documents were checked once more at the
published commit. Those two runs are recorded outside this repository.
