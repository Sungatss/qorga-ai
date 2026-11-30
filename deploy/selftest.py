"""Self-test of a deployment package (Docker build step, CI before every sync to Community Cloud): bundle hashes, then every page in RU/KZ/EN for both views.
Fails the Docker build if anything is wrong, so a broken release never replaces a running one."""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
bundle = Path(os.environ.get("QORGA_BUNDLE_DIR") or ROOT / "bundle")  # Docker sets the env var; Community Cloud ships bundle/
man = json.loads((bundle / "bundle_manifest.json").read_text())
for f, meta in man["files"].items():
    if f == "bundle_manifest.json":
        continue
    got = hashlib.sha256((bundle / f).read_bytes()).hexdigest()
    if got != meta["sha256"]:
        sys.exit(f"bundle file changed: {f}")
print(f"bundle ok: {len(man['files'])} files, submission sha256 {man['submission_sha256'][:12]}")

sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app")]
from qorga.data import BUNDLE, available_sources  # noqa: E402

if BUNDLE is None or BUNDLE.resolve() != bundle.resolve() or available_sources() != ["test", "backtest"]:
    sys.exit(f"app is not in bundle mode on {bundle}: BUNDLE={BUNDLE}, sources={available_sources()}")

from streamlit.testing.v1 import AppTest  # noqa: E402

at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=300)
at.run()
assert not at.exception, at.exception
n = 0
for lang in ("ru", "kk", "en"):
    at.session_state["lang"] = lang
    for src in ("test", "backtest"):
        at.session_state["src"] = src
        for p in ("overview", "explorer", "asset", "compare", "calendar", "timemachine"):
            at.switch_page(f"views/{p}.py").run()
            if at.exception:
                sys.exit(f"page failed: {lang} {src} {p}: {at.exception}")
            n += 1
bad = sorted(m for m in sys.modules if m.split(".")[0] in ("lightgbm", "catboost", "sklearn"))
if bad:
    sys.exit(f"ML libraries imported at runtime: {bad}")
print(f"pages ok: {n} renders, no ML library imported")
