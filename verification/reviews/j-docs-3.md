**Last confirm, 003befb → 9e617ed: PASS (0 WRONG).** Both items are TRUE, nothing new is wrong, and the hygiene is clean.

- **README.md:387:** now reads "without the filler or the Forceful wrapping and copies". That is TRUE: the through/ files hold only `payload(level, target)`.
- **VERIFICATION.md:27-28:** now reads "drawn by the report code at the commit that added them (the pilot's were re-rendered later, above)". That is TRUE and no longer contradicts lines 25-26. The dev history shows every other map was last written by the commit that brought it in, and the pilot's at b8b4f25.
- **Nothing else changed.** 9e617ed's parent is 77bc4e5, and the whole difference between them is README.md and VERIFICATION.md (15 lines added, 9 removed). No code or results changed.
- **Hygiene:** the diff has no secrets, IP addresses, local paths, internal host names or internal process wording. The author email is the known one, and the commit carries the Co-Authored-By trailer.

On 9e617ed, every docs-check item from this gate row is now closed. The exception is what you chose to keep: the "specter-lid" and "desk" comments in scripts/lid_job.sh, and the same words in d5d8035's history.

**Not checked:** I did not re-run anything on lid; the fresh-clone run was on 77bc4e5, and nothing since has touched code or results.