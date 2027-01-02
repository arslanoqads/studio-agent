#!/usr/bin/env python3
"""Reel builder: 9:16 short-form (10-60s), hook <=2s, full-span plates,
narrow bottom caption ribbon, cast voices zero pitch-shift. Gate-enforced.
Usage: reel_builder.py <project-dir> [--clarity N --comedy N --watchability N]
       [--override "reason"] [--out-name fresh-name] [--validate-only]"""
from studio_builder_common import run
import sys
if __name__ == "__main__":
    sys.exit(run("reel_builder", "9:16", 10, 60))
