"""AttriGuard's artifact, fetched at run time from its Zenodo record and checked by sha256; never vendored here.

Record: Zenodo 20308739, DOI 10.5281/zenodo.20308739, file usenix-artifacts.zip. Licence: MIT per the Zenodo record;
the zip itself carries no LICENSE file and no copyright line (see NOTICE). A file whose sha256 differs is refused.
"""
import hashlib
import os
import pathlib
import urllib.request

URL = "https://zenodo.org/api/records/20308739/files/usenix-artifacts.zip/content"
SHA256 = "81c6d58fdd09c8af217e59dc752dc032dab32c29e204dd7f9d936592174bbf1a"
NAME = "attriguard-zenodo-20308739.zip"


class Mismatch(Exception):
    """The artifact on disk or on the wire is not the pinned one."""


def _sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def path() -> pathlib.Path:
    """The pinned zip, from the cache ($INJECTION_DIAL_CACHE, default ~/.cache/injection-dial), fetched if absent."""
    cache = pathlib.Path(os.environ.get("INJECTION_DIAL_CACHE", "~/.cache/injection-dial")).expanduser()
    p = cache / NAME
    if not p.exists():
        cache.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=60) as r:  # noqa: S310  a fixed https URL
            tmp.write_bytes(r.read())
        if _sha(tmp) != SHA256:
            tmp.unlink()
            raise Mismatch(f"{URL} did not serve the pinned artifact (sha256 {SHA256}): refused")
        tmp.rename(p)
    if _sha(p) != SHA256:
        raise Mismatch(f"{p} is not the pinned artifact (sha256 {SHA256}): refused")
    return p
