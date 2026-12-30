#!/usr/bin/env python3
"""Studio Agent helper CLI (stdlib only).

Gates (2026-12-30):
  script / animatic : Clarity, Comedy, Watchability each >= 7.0 to proceed
  final             : each > 6.0 to release
Failed stories are logged in registry/fail-log.json and must not be
reprocessed. Scores at every stage go to registry/score-log.json
(predicted vs actual calibration).

Registry dir: --registry-dir, else $STUDIO_AGENT_REGISTRY_DIR,
else <this file's dir>/registry.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

from studio_pipeline import new_project, validate_render_manifest, validate_scene_plan

METRICS = ("clarity", "comedy", "watchability")
STAGES = ("script", "animatic", "final")


def registry_dir(args) -> Path:
    raw = getattr(args, "registry_dir", None) or os.environ.get(
        "STUDIO_AGENT_REGISTRY_DIR"
    )
    path = Path(raw).expanduser() if raw else Path(__file__).resolve().parent / "registry"
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_list(path: Path):
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise SystemExit(f"{path} must contain a JSON list")
    return data


def save_list(path: Path, data) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def story_hash(title: str, text: str = "") -> str:
    basis = normalize(title) + "\n" + normalize(text)
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()


def text_hash(text: str) -> str:
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def read_text(args) -> str:
    if getattr(args, "text_file", None):
        return Path(args.text_file).expanduser().read_text(encoding="utf-8")
    return getattr(args, "text", "") or ""


def scores_from(args) -> dict:
    return {m: float(getattr(args, m)) for m in METRICS}


def gate_verdict(stage: str, scores: dict):
    """Return (passed, threshold_description, failing_metrics)."""
    if stage in ("script", "animatic"):
        failing = [m for m in METRICS if scores[m] < 7.0]
        return (not failing, "each >= 7.0", failing)
    failing = [m for m in METRICS if scores[m] <= 6.0]
    return (not failing, "each > 6.0", failing)


def cmd_check(args) -> int:
    text = read_text(args)
    h = story_hash(args.title, text)
    title_norm = normalize(args.title)
    fails = load_list(registry_dir(args) / "fail-log.json")
    th = text_hash(text) if normalize(text) else None
    for entry in fails:
        if (entry.get("hash") == h
                or normalize(entry.get("title", "")) == title_norm
                or (th and entry.get("text_hash") == th)):
            print(json.dumps({
                "status": "DO_NOT_REPROCESS",
                "hash": h,
                "prior_failure": entry,
            }, indent=2, ensure_ascii=False))
            return 3
    print(json.dumps({"status": "CLEAR", "hash": h, "title": args.title}, indent=2))
    return 0


def cmd_gate(args) -> int:
    scores = scores_from(args)
    passed, rule, failing = gate_verdict(args.stage, scores)
    print(json.dumps({
        "stage": args.stage,
        "rule": rule,
        "scores": scores,
        "verdict": "PASS" if passed else "FAIL",
        "failing_metrics": failing,
    }, indent=2))
    return 0 if passed else 1


def cmd_log_fail(args) -> int:
    text = read_text(args)
    entry = {
        "title": args.title,
        "hash": story_hash(args.title, text),
        "text_hash": text_hash(text) if normalize(text) else None,
        "stage": args.stage,
        "scores": scores_from(args),
        "reason": args.reason,
        "date": date.today().isoformat(),
    }
    path = registry_dir(args) / "fail-log.json"
    fails = load_list(path)
    if any(e.get("hash") == entry["hash"] for e in fails):
        print(json.dumps({"status": "ALREADY_LOGGED", "entry": entry}, indent=2))
        return 0
    fails.append(entry)
    save_list(path, fails)
    print(json.dumps({"status": "LOGGED_FAIL", "entry": entry}, indent=2))
    return 0


def cmd_log_score(args) -> int:
    entry = {
        "title": args.title,
        "hash": story_hash(args.title, read_text(args)),
        "stage": args.stage,
        "scores": scores_from(args),
        "date": date.today().isoformat(),
    }
    path = registry_dir(args) / "score-log.json"
    log = load_list(path)
    log.append(entry)
    save_list(path, log)
    print(json.dumps({"status": "LOGGED_SCORE", "entry": entry}, indent=2))
    return 0


def cmd_list_fails(args) -> int:
    fails = load_list(registry_dir(args) / "fail-log.json")
    print(json.dumps(fails, indent=2, ensure_ascii=False))
    return 0


def cmd_new_project(args) -> int:
    story = read_text(args)
    if not story.strip():
        raise SystemExit("new-project requires --text or --text-file")
    project = new_project(Path(args.projects_dir).expanduser(), args.title, story, args.language)
    print(json.dumps({"status": "PROJECT_CREATED", "project": str(project)}, indent=2))
    return 0


def cmd_validate_scenes(args) -> int:
    errors = validate_scene_plan(Path(args.path).expanduser())
    print(json.dumps({"status": "PASS" if not errors else "FAIL", "errors": errors}, indent=2))
    return 0 if not errors else 1


def cmd_validate_render(args) -> int:
    errors = validate_render_manifest(Path(args.path).expanduser())
    print(json.dumps({"status": "PASS" if not errors else "FAIL", "errors": errors}, indent=2))
    return 0 if not errors else 1


def add_score_args(p):
    for m in METRICS:
        p.add_argument(f"--{m}", type=float, required=True)


def add_registry_arg(p):
    p.add_argument("--registry-dir", default=None,
                   help="registry folder (default: ./registry next to this script)")


def add_text_args(p):
    p.add_argument("--text", default="", help="story text (for hashing)")
    p.add_argument("--text-file", default=None, help="file containing story text")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="studio_agent.py", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="fail-registry lookup; exit 3 = do not reprocess")
    p.add_argument("--title", required=True)
    add_text_args(p); add_registry_arg(p)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("gate", help="PASS/FAIL for a stage's scores; exit 1 = FAIL")
    p.add_argument("--stage", choices=STAGES, required=True)
    add_score_args(p)
    p.set_defaults(func=cmd_gate)

    p = sub.add_parser("log-fail", help="append a failed story to the fail registry")
    p.add_argument("--title", required=True)
    p.add_argument("--stage", choices=STAGES, required=True)
    p.add_argument("--reason", required=True)
    add_score_args(p); add_text_args(p); add_registry_arg(p)
    p.set_defaults(func=cmd_log_fail)

    p = sub.add_parser("log-score", help="append stage scores to the score log")
    p.add_argument("--title", required=True)
    p.add_argument("--stage", choices=STAGES, required=True)
    add_score_args(p); add_text_args(p); add_registry_arg(p)
    p.set_defaults(func=cmd_log_score)

    p = sub.add_parser("list-fails", help="print the fail registry")
    add_registry_arg(p)
    p.set_defaults(func=cmd_list_fails)

    p = sub.add_parser("new-project", help="create an episode workspace from a story")
    p.add_argument("--title", required=True)
    p.add_argument("--language", default="en")
    p.add_argument("--projects-dir", default="projects")
    add_text_args(p)
    p.set_defaults(func=cmd_new_project)

    p = sub.add_parser("validate-scenes", help="validate a scene plan before rendering")
    p.add_argument("path")
    p.set_defaults(func=cmd_validate_scenes)

    p = sub.add_parser("validate-render", help="validate the portable render manifest")
    p.add_argument("path")
    p.set_defaults(func=cmd_validate_render)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
