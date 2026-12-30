#!/usr/bin/env python3
"""Project scaffolding and artifact orchestration for Studio Agent.

This module deliberately does not assume a particular model vendor. Creative
providers communicate through JSON files (or commands supplied by the caller),
so Gemini API, a headless browser agent, or another LLM can be plugged in
without changing the production contract.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def new_project(root: Path, title: str, story: str, language: str = "en") -> Path:
    """Create a self-contained episode workspace and return its path."""
    slug = "-".join(title.lower().split()) or "untitled"
    project = root / slug
    for folder in ("input", "characters", "story", "scenes", "assets/images",
                   "assets/audio", "assets/sfx", "renders", "reviews"):
        (project / folder).mkdir(parents=True, exist_ok=True)
    (project / "input" / "story.txt").write_text(story.strip() + "\n", encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "title": title,
        "language": language,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "intake",
        "source_story": "input/story.txt",
        "character_inputs": [],
        "audio_mode": "generated" if language.lower() in {"en", "english"} else "user_supplied",
        "artifacts": {
            "story_bible": "story/bible.json",
            "optimized_script": "story/optimized.json",
            "scene_plan": "scenes/scene-plan.json",
            "review_log": "reviews/reviews.json",
        },
        "gates": {"script": "pending", "animatic": "pending", "final": "pending"},
    }
    write_json(project / "project.json", manifest)
    write_json(project / "story" / "bible.json", {"title": title, "language": language, "beats": []})
    write_json(project / "story" / "optimized.json", {"title": title, "status": "pending", "beats": []})
    write_json(project / "scenes" / "scene-plan.json", {"scenes": []})
    write_json(project / "scenes" / "render-manifest.json", {
        "schema_version": 1,
        "project_title": title,
        "canvas": {"width": 1080, "height": 1920, "fps": 30, "aspect_ratio": "9:16"},
        "delivery": {"container": "mp4", "video_codec": "h264", "audio_codec": "aac", "audio_lufs": -16},
        "assets": [],
        "timeline": [],
        "audio_mix": {"voice_priority": True, "music_duck_db": -8},
        "intro": {"max_duration_seconds": 0.5, "must_not_delay_hook": True},
        "outro": {"style": "sting_or_loop", "dead_air_allowed": False},
        "render_notes": ["Hook must be legible within 1-2 seconds.", "No static hold longer than 2.5 seconds without a deliberate beat."]
    })
    write_json(project / "reviews" / "reviews.json", [])
    (project / "README.md").write_text(
        f"# {title}\n\nWorkflow workspace created by Studio Agent.\n\n"
        "Add character inputs under `characters/`, then have an LLM provider "
        "fill `story/optimized.json` and `scenes/scene-plan.json`.\n",
        encoding="utf-8",
    )
    return project


def validate_scene_plan(path: Path) -> list[str]:
    """Validate the production contract before rendering."""
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if not isinstance(data.get("scenes"), list) or not data["scenes"]:
        return ["scene plan must contain at least one scene"]
    for i, scene in enumerate(data["scenes"], 1):
        for key in ("id", "duration_seconds", "visual", "dialogue", "audio"):
            if key not in scene:
                errors.append(f"scene {i}: missing {key}")
        if "duration_seconds" in scene and float(scene["duration_seconds"]) <= 0:
            errors.append(f"scene {i}: duration_seconds must be positive")
    return errors


def validate_render_manifest(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    canvas = data.get("canvas", {})
    for key in ("width", "height", "fps"):
        if not canvas.get(key):
            errors.append(f"canvas missing {key}")
    if canvas.get("aspect_ratio") != "9:16":
        errors.append("canvas aspect_ratio must be 9:16")
    if not isinstance(data.get("timeline"), list) or not data["timeline"]:
        errors.append("timeline must contain at least one shot")
    for i, shot in enumerate(data.get("timeline", []), 1):
        for key in ("id", "start_seconds", "end_seconds", "layers", "transition"):
            if key not in shot:
                errors.append(f"shot {i}: missing {key}")
        if shot.get("end_seconds", 0) <= shot.get("start_seconds", 0):
            errors.append(f"shot {i}: end_seconds must be greater than start_seconds")
        if not isinstance(shot.get("layers"), list) or not shot["layers"]:
            errors.append(f"shot {i}: layers must contain at least one layer")
    for key in ("intro", "outro", "audio_mix", "delivery"):
        if key not in data:
            errors.append(f"manifest missing {key}")
    return errors


def copy_character(source: Path, project: Path) -> Path:
    """Copy a user-supplied character prompt/photo into the project intake."""
    target = project / "characters" / source.name
    shutil.copy2(source, target)
    return target
