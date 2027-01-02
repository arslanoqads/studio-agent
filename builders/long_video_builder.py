#!/usr/bin/env python3
"""Long-video builder: explainer lane (45s-30min), digestible pacing/pauses
kept, step-by-step title/caption reveals, presenter bubble layer supported,
voice up front. Gate-enforced. Canvas 16:9 or 9:16 per manifest.
Usage: long_video_builder.py <project-dir> [same flags as reel_builder]"""
from studio_builder_common import run
import sys
if __name__ == "__main__":
    sys.exit(run("long_video_builder", "16:9", 45, 1800))
