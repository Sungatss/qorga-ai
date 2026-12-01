"""Validate a precomputed bundle, then smoke-test all seven pages. No fitting or inference.

CI also pins the previous production manifest digest for code-only updates.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTCOME_COLUMNS = {"fault_7d", "actual_fault", "days_to_failure"}


def validate_bundle(bundle: Path, release: Path, expected_digest: str | None = None) -> dict:
    """Check exact files, safe paths, bytes/hashes, RELEASE digest and label exclusion.

    RELEASE proves package consistency; expected_digest additionally proves that a
    code-only update retained the approved production bundle.
    """
    import pyarrow.parquet as pq

    bundle, release = Path(bundle), Path(release)
    if bundle.is_symlink() or not bundle.is_dir():
        raise ValueError("bundle must be a real directory")
    manifest_path = bundle / "bundle_manifest.json"
    if manifest_path.is_symlink():
        raise ValueError("bundle symlinks are forbidden")
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    release_metadata = json.loads(release.read_text())
    if not isinstance(release_metadata, dict):
        raise ValueError("RELEASE metadata must be an object")
    if release_metadata.get("bundle_manifest_sha256") != digest:
        raise ValueError("RELEASE bundle manifest digest mismatch")
    if expected_digest is not None and expected_digest != digest:
        raise ValueError("production bundle manifest digest changed")
    man = json.loads(manifest_path.read_text())
    if not isinstance(man, dict):
        raise ValueError("bundle manifest must be an object")
    files = man.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("bundle manifest needs a nonempty file inventory")
    for rel, meta in files.items():
        p = PurePosixPath(rel)
        if (not rel or p.is_absolute() or ".." in p.parts or "\\" in rel or p.as_posix() != rel
                or rel == "bundle_manifest.json"):
            raise ValueError(f"unsafe bundle path: {rel}")
        if p.suffix not in {".parquet", ".json", ".pkl"}:
            raise ValueError(f"unexpected bundle file type: {rel}")
        if not isinstance(meta, dict) or not {"sha256", "bytes"} <= meta.keys():
            raise ValueError(f"missing bundle file metadata: {rel}")
    actual = set()
    for p in bundle.rglob("*"):
        if p.is_symlink():
            raise ValueError(f"bundle symlinks are forbidden: {p.name}")
        if p.is_file():
            actual.add(p.relative_to(bundle).as_posix())
        elif not p.is_dir():
            raise ValueError(f"unsupported bundle entry: {p.name}")
    if actual - {"bundle_manifest.json"} != set(files):
        raise ValueError("bundle inventory mismatch (extra or missing files)")
    for rel, meta in files.items():
        p = bundle / rel
        if p.stat().st_size != meta["bytes"] or hashlib.sha256(p.read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError(f"bundle file changed: {rel}")
    for rel in ("history.parquet", "dashboard/test/scored.parquet"):
        if rel not in files:
            raise ValueError(f"required bundle file missing: {rel}")
        if OUTCOME_COLUMNS & set(pq.read_schema(bundle / rel).names):
            raise ValueError(f"outcome labels forbidden in {rel}")
    history_metadata = man.get("history")
    if not isinstance(history_metadata, dict) or history_metadata.get("label_column_present") is not False:
        raise ValueError("history manifest must declare label exclusion")
    return man


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--expected-bundle-sha256", help="approved production manifest digest for code-only updates")
    args = ap.parse_args(argv)
    bundle = Path(os.environ.get("QORGA_BUNDLE_DIR") or ROOT / "bundle")
    try:
        man = validate_bundle(bundle, ROOT / "RELEASE.json", args.expected_bundle_sha256)
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
    print(f"bundle ok: {len(man['files'])} files, submission sha256 {man['submission_sha256'][:12]}")

    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app")]
    from qorga.data import BUNDLE, available_sources
    if BUNDLE is None or BUNDLE.resolve() != bundle.resolve() or available_sources() != ["test", "backtest"]:
        sys.exit(f"app is not in bundle mode on {bundle}: BUNDLE={BUNDLE}")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=300).run()
    assert not at.exception, at.exception
    n = 0
    for lang in ("ru", "kk", "en"):
        at.session_state["lang"] = lang
        for src in ("test", "backtest"):
            for p in ("overview", "explorer", "asset", "compare", "calendar", "timemachine", "method", "privacy", "terms"):
                at.session_state["src"] = src  # Replay must not reduce other pages' source coverage.
                at.switch_page(f"views/{p}.py").run()
                if at.exception:
                    sys.exit(f"page failed: {lang} {src} {p}: {at.exception}")
                assert at.session_state["ctx"].src == ("backtest" if p == "timemachine" else src)
                n += 1
    bad = sorted(m for m in sys.modules if m.split(".")[0] in ("lightgbm", "catboost", "sklearn"))
    if bad:
        sys.exit(f"ML libraries imported at runtime: {bad}")
    print(f"pages ok: {n} renders, no ML library imported")


if __name__ == "__main__":
    main()
