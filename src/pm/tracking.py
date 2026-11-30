"""Append-only experiment log: experiments/results.csv (one row per fold x scope)
plus experiments/runs/<experiment_id>.json with the full config. Only call this
with metrics actually computed by code."""
import csv
import json
import subprocess
from datetime import datetime, timezone

from . import paths

FIELDS = ["experiment_id", "timestamp_utc", "git_commit", "git_dirty", "model", "feature_set",
          "validation", "fold", "scope", "ap", "macro_f1", "n_rows", "n_pos", "notes"]


def git_info() -> tuple[str, bool]:
    def run(*args):
        return subprocess.run(["git", *args], cwd=paths.ROOT, capture_output=True, text=True).stdout.strip()
    commit = run("rev-parse", "--short", "HEAD") or "uncommitted"
    dirty = bool(run("status", "--porcelain", "--untracked-files=no", "--", ".", ":!experiments"))  # logs excluded
    return commit, dirty


def new_experiment_id(tag: str) -> str:
    return f"{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{tag}"


def log_experiment(experiment_id: str, rows: list[dict], config: dict) -> None:
    commit, dirty = git_info()
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    paths.EXPERIMENTS.mkdir(parents=True, exist_ok=True)
    results = paths.EXPERIMENTS / "results.csv"
    new_file = not results.exists()
    with results.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if new_file:
            w.writeheader()
        for r in rows:
            w.writerow({"experiment_id": experiment_id, "timestamp_utc": ts, "git_commit": commit,
                        "git_dirty": dirty, **r})
    runs = paths.EXPERIMENTS / "runs"
    runs.mkdir(exist_ok=True)
    (runs / f"{experiment_id}.json").write_text(json.dumps(
        {"experiment_id": experiment_id, "timestamp_utc": ts, "git_commit": commit,
         "git_dirty": dirty, "config": config, "results": rows}, indent=2, default=str))
