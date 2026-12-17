# AGENTS.md: rules for anyone (human or AI) changing this repository

Andarz is a local, CPU-only, bilingual financial assistant. Its users are often on
slow, filtered or unstable networks. These rules come from D-0148, which adapted
[iran-dev-skill](https://github.com/moeinforoughi/iran-dev-skill) (network
diagnosis and offline-first delivery) and
[anti-slop](https://github.com/miqdadbadjuber/anti-slop) (no generic output) to
this project. `tests/test_d0148.py` enforces the checkable ones.

## 1. Code and dependencies

- `src/` is standard-library only. Runtime extras live in `requirements.txt`.
- Every change gets a decision in `DECISIONS.md`, a `PROJECT_STATE.json` entry and
  a test in `tests/`. `bash tests/run_all.sh` must pass before a commit.
- Never edit history: past decisions are appended to, not rewritten.

## 2. Network

- Measure before you fix. Use `python scripts/doctor.py`; it is offline unless
  `--probe` is given, probes at most 3 targets per run, and `--all` needs `--yes`.
- Classify the failure (DNS, TCP timeout, reset, TLS, 401/403/404/429/5xx) and
  pick the fix for that class. Never retry 401/403/404. Honour `Retry-After`.
- TLS verification stays on. No `verify=False`, `ssl.CERT_NONE`,
  `_create_unverified_context` or `--trusted-host`, in code or in docs.
- HTTPS only. A mirror is a transport, not an authority: anything downloaded
  must match a pinned size and sha256 (`scripts/phase4_lib.KNOWN_MODEL_FILES`).
- Large downloads must resume (`src/net/download.py`). Keep the `.part` file.
- Proxy settings are per process (`HTTPS_PROXY` in the same console). Do not
  change system proxy, DNS or certificates. Redact proxy credentials in output.
- Every network result carries a UTC timestamp: it is true for one network at
  one moment.
- Prefer an offline path: wheelhouse + `pip install --no-index`, `git bundle`,
  a copied model checked with `scripts/fetch_model.py --verify`.

## 3. Writing (user-facing copy: README, guides, UI, brand)

- No em dash (U+2014) in new user-facing prose. Use a colon, comma, semicolon or
  a new sentence. The UI keeps a lone em dash only as the empty-cell marker.
- No number without a source or a measurement label. The project's evidence tags
  (M measured, V verified, S sourced, A assumption) apply to copy too.
- No hype words ("seamless", "powerful", "revolutionary", "cutting-edge").
  Say what it does and how it was checked.
- Persian copy is written for Persian readers, not translated word by word.

## 4. Code comments

- A comment says why, or records a constraint that the code cannot show.
- No decorative separator lines (`# ------`, `# ======`). Use a blank line or a
  one-line heading comment.
- No commented-out code, no "TODO" without a decision or issue number.

## 5. UI and brand

- Every view handles loading, empty, error and success states.
- Visible keyboard focus, 44 px tap targets, `prefers-reduced-motion` covers every
  animated class (tested in `tests/test_d0145.py`).
- Brand assets are generated: edit `tools/build_brand.py`, run it, and
  `python tools/build_brand.py --check` must report no drift. See `DESIGN.md`.

## 6. Before you say "done"

- Run the tests and read the output; render visual changes and look at them.
- Report what was not done, and why, next to what was.
