# -*- coding: utf-8 -*-
"""
download.py -- resumable, hash-verified download of a pinned model file (D-0148).

A 2.7 GB GGUF over a slow or unstable link must not restart from zero after a
drop, and a file fetched through a mirror must be byte-identical to what the
publisher released. So:

  * The partial file is kept as <name>.part and resumed with an HTTP Range
    request. A server that ignores Range (answers 200) restarts cleanly.
  * Retries are bounded, with backoff. 429 honours Retry-After; 401/403/404
    are never retried, because asking again gets the same answer.
  * The finished file must match the pinned size and sha256 from
    scripts/phase4_lib.KNOWN_MODEL_FILES. A mismatch deletes nothing: the file
    is renamed *.rejected so the user can inspect it, and the caller gets an
    error. A mirror is a transport, never an authority.
  * HTTPS only; certificate checks stay on. A --base-url mirror must be https.

Standard library only; the network and the clock are injectable for tests.
"""
import hashlib
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, Optional

CHUNK = 1024 * 1024
RETRIES = 5
BACKOFF_S = (2.0, 5.0, 15.0, 30.0, 60.0)
RETRY_AFTER_MAX_S = 300.0
NEVER_RETRY = (400, 401, 403, 404, 410)


class DownloadError(Exception):
    pass


def model_url(repo: str, filename: str, revision: str, base_url: str = "https://huggingface.co") -> str:
    """The resolve URL for one file at one revision. Mirrors must keep the same path layout."""
    parts = urllib.parse.urlsplit(base_url)
    if parts.scheme != "https" or not parts.netloc:
        raise DownloadError("base URL must be https://host (got %r); plain http is refused" % base_url)
    return "%s/%s/resolve/%s/%s" % (base_url.rstrip("/"), repo, revision, urllib.parse.quote(filename))


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def _retry_after(exc: urllib.error.HTTPError) -> Optional[float]:
    v = exc.headers.get("Retry-After") if getattr(exc, "headers", None) else None
    try:
        return min(float(v), RETRY_AFTER_MAX_S) if v is not None else None
    except ValueError:
        return None


def fetch(url: str, dest: str, sha256: str, size_bytes: int,
          opener: Callable[..., Any] = urllib.request.urlopen,
          sleep: Callable[[float], None] = time.sleep,
          progress: Optional[Callable[[int, int], None]] = None,
          hasher: Callable[[str], str] = sha256_file,
          timeout: float = 60.0) -> Dict[str, Any]:
    """Download url to dest, resuming dest.part. Returns a small report dict."""
    if urllib.parse.urlsplit(url).scheme != "https":
        raise DownloadError("refusing a non-https download: %r" % url)
    if os.path.isfile(dest) and os.path.getsize(dest) == size_bytes and hasher(dest) == sha256:
        return {"path": dest, "status": "already-verified", "attempts": 0, "resumed_from": 0}
    part = dest + ".part"
    attempts, resumed_from = 0, (os.path.getsize(part) if os.path.isfile(part) else 0)
    if resumed_from > size_bytes:                    # cannot be a prefix of the real file
        os.replace(part, part + ".rejected")
        resumed_from = 0
    ctx = ssl.create_default_context()
    while True:
        have = os.path.getsize(part) if os.path.isfile(part) else 0
        if have == size_bytes:
            break
        attempts += 1
        headers = {"User-Agent": "Andarz-fetch-model/1"}
        if have:
            headers["Range"] = "bytes=%d-" % have
        try:
            with opener(urllib.request.Request(url, headers=headers), timeout=timeout, context=ctx) as resp:
                status = getattr(resp, "status", None) or resp.getcode()
                mode = "ab" if (have and status == 206) else "wb"   # 200 to a Range request: start over
                done = have if mode == "ab" else 0
                with open(part, mode) as out:
                    for block in iter(lambda: resp.read(CHUNK), b""):
                        out.write(block)
                        done += len(block)
                        if progress:
                            progress(done, size_bytes)
            if os.path.getsize(part) >= size_bytes:
                break
            wait, err = None, "connection closed early"
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and have:                 # server rejects our offset: the .part is not a prefix
                os.replace(part, part + ".rejected")
            if exc.code in NEVER_RETRY:
                raise DownloadError("HTTP %d from %s: not retried (the answer would be the same)"
                                    % (exc.code, urllib.parse.urlsplit(url).netloc))
            wait = _retry_after(exc) if exc.code == 429 else None
            err = "HTTP %d" % exc.code
        except (urllib.error.URLError, OSError) as exc:
            wait, err = None, str(getattr(exc, "reason", exc))[:200]
        if attempts > RETRIES:
            raise DownloadError("gave up after %d attempts (%s); the partial file %s is kept for the "
                                "next run" % (attempts, err, part))
        sleep(wait if wait is not None else BACKOFF_S[min(attempts - 1, len(BACKOFF_S) - 1)])
    got = os.path.getsize(part)
    digest = hasher(part)
    if got != size_bytes or digest != sha256:
        os.replace(part, dest + ".rejected")
        raise DownloadError("verification failed: size %d (want %d), sha256 %s (want %s). The file was "
                            "kept as %s.rejected and NOT installed." % (got, size_bytes, digest, sha256, dest))
    os.replace(part, dest)
    return {"path": dest, "status": "downloaded", "attempts": attempts, "resumed_from": resumed_from}
