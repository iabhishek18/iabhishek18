#!/usr/bin/env python3
"""Route a game issue to the right game.

Usage: play.py <issue title> <issue author>   |   play.py --render
Exit 0 = state changed (commit), 3 = nothing to commit (reply only).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sea_battle  # noqa: E402

if sys.argv[1:] == ["--render"]:
    sea_battle.rerender()
    sys.exit(0)

title, user = sys.argv[1], sys.argv[2]
if title.strip().split("|")[0].lower() == "battle":
    sys.exit(sea_battle.main(title, user))
sys.exit(3)
