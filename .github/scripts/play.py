#!/usr/bin/env python3
"""Route a game issue to the right game.

Usage: play.py <issue title> <issue author>   |   play.py --render
Exit 0 = state changed (commit), 3 = nothing to commit (reply only).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import four_in_a_row  # noqa: E402
import hangman  # noqa: E402
import sea_battle  # noqa: E402

if sys.argv[1:] == ["--render"]:
    hangman.rerender()
    sea_battle.rerender()
    four_in_a_row.update_readme(four_in_a_row.load())
    sys.exit(0)

title, user = sys.argv[1], sys.argv[2]
prefix = title.strip().split("|")[0].lower()
if prefix == "hangman":
    sys.exit(hangman.main(title, user))
if prefix == "battle":
    sys.exit(sea_battle.main(title, user))
if prefix == "four":
    sys.argv = [sys.argv[0], title, user]
    sys.exit(four_in_a_row.main())
sys.exit(3)
