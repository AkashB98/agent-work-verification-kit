#!/usr/bin/env python3
"""Demo: build every golden run in a temp dir and verify its claim."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from agent_work_verification_kit.cli import main
if __name__ == "__main__":
    raise SystemExit(main(["demo"]))
