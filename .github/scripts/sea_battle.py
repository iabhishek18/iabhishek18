"""Community Sea Battle: find the hidden fleet. Issue title: ``battle|fire|<A-H><1-8>``."""
import random

import games_common as g

STATE = "game/sea_battle.json"
START, END = "<!-- BATTLE:START -->", "<!-- BATTLE:END -->"
SIZE = 8
COLS = "ABCDEFGH"
FLEET = [("Carrier", 4), ("Cruiser", 3), ("Submarine", 3), ("Destroyer", 2), ("Patrol Boat", 2)]
WATER, MISS, HIT, SUNK = "🟦", "⬜", "💥", "🔥"


def place_fleet():
    while True:
        taken, ships = set(), []
        ok = True
        for name, size in FLEET:
            for _ in range(200):
                horizontal = random.random() < 0.5
                r = random.randrange(SIZE if horizontal else SIZE - size + 1)
                c = random.randrange(SIZE - size + 1 if horizontal else SIZE)
                cells = [(r, c + i) if horizontal else (r + i, c) for i in range(size)]
                # ships may not touch each other, not even diagonally
                halo = {(rr + dr, cc + dc) for rr, cc in cells for dr in (-1, 0, 1) for dc in (-1, 0, 1)}
                if not halo & taken:
                    taken |= set(cells)
                    ships.append({"name": name, "cells": cells})
                    break
            else:
                ok = False
                break
        if ok:
            return ships


def new_game(state):
    state.update(game=state.get("game", 0) + 1, fleet=g.hide(place_fleet()), shots={}, sunk=[], fired=0)


def default():
    s = {"stats": {"won": 0, "best": None}, "players": {}, "recent": [], "last_result": ""}
    new_game(s)
    return s


def label(r, c):
    return f"{COLS[c]}{r + 1}"


def cell_state(state, r, c):
    return state["shots"].get(label(r, c))


def board(state, links):
    out = ["| | " + " | ".join(f"**{ch}**" for ch in COLS) + " |", "|:-:|" + ":-:|" * SIZE]
    for r in range(SIZE):
        row = []
        for c in range(SIZE):
            mark = cell_state(state, r, c)
            if mark:
                row.append(mark)
            elif links:
                row.append(f"[{WATER}]({g.issue_link(f'battle|fire|{label(r, c)}')})")
            else:
                row.append(WATER)
        out.append(f"| **{r + 1}** | " + " | ".join(row) + " |")
    return out


def fleet_status(fleet, sunk):
    return " · ".join(("~~" if s["name"] in sunk else "") + f"{s['name']} ({len(s['cells'])})" +
                      ("~~" if s["name"] in sunk else "") for s in fleet)


def render(state):
    fleet = g.reveal(state["fleet"])
    st = state["stats"]
    best = f"{st['best']} shots" if st["best"] else "—"
    out = ['<div align="center">', "",
           f"**Battle #{state['game']}** · Shots fired: **{state['fired']}** · Ships left: "
           f"**{len(fleet) - len(state['sunk'])}/{len(fleet)}**", "",
           "Click any 🟦 square to fire a shot", ""]
    out += board(state, links=True)
    out += ["", f"{MISS} miss · {HIT} hit · {SUNK} sunk", "",
            f"🚢 Fleet: {fleet_status(fleet, state['sunk'])}", "",
            f"🏆 Fleets destroyed: **{st['won']}** · 🎯 Fewest shots to win: **{best}**", ""]
    if state["last_result"]:
        out += [f"_Last battle: {state['last_result']}_", ""]
    out += ["</div>", ""]
    out += g.recent_moves("🕹️ Last shots", state["recent"], "| Player | Target | Result |",
                          lambda m: f"| {g.user_link(m['user'])} | {m['cell']} | {m['result']} |")
    out += g.leaderboard("🥇 Top gunners", state["players"], "Hits")
    return "\n".join(out)


def main(title, user):
    parts = title.strip().split("|")
    target = parts[2].strip().upper() if len(parts) == 3 else ""
    if len(parts) != 3 or parts[1].lower() != "fire" or len(target) != 2 \
            or target[0] not in COLS or target[1] not in "12345678":
        g.comment(f"🤔 @{user}, I couldn't read that target. Use the 🟦 squares on the profile to fire.")
        return 3
    state = g.load(STATE, default)
    if target in state["shots"]:
        g.comment(f"🔁 @{user}, **{target}** has already been hit this battle. Pick another 🟦 square on the profile.")
        return 3

    fleet = g.reveal(state["fleet"])
    r, c = int(target[1]) - 1, COLS.index(target[0])
    state["fired"] += 1
    ship = next((s for s in fleet if [r, c] in s["cells"]), None)
    if ship is None:
        state["shots"][target] = MISS
        result, text = "🌊 miss", f"🌊 @{user}, **{target}** is a miss. Only water there."
    else:
        state["shots"][target] = HIT
        state["players"][user] = state["players"].get(user, 0) + 1
        result, text = "💥 hit", f"💥 @{user}, **{target}** is a **hit**!"
        if all(state["shots"].get(label(rr, cc)) for rr, cc in ship["cells"]):
            for rr, cc in ship["cells"]:
                state["shots"][label(rr, cc)] = SUNK
            state["sunk"].append(ship["name"])
            result = f"🔥 sank {ship['name']}"
            text = f"🔥 @{user}, **{target}** is a hit, and you **sank the {ship['name']}** ({len(ship['cells'])})!"
    state["recent"] = ([{"user": user, "cell": target, "result": result}] + state["recent"])[:20]

    if len(state["sunk"]) == len(fleet):
        st = state["stats"]
        st["won"] += 1
        record = st["best"] is None or state["fired"] < st["best"]
        if record:
            st["best"] = state["fired"]
        final = "\n".join(board(state, links=False))
        state["last_result"] = f"🏆 the fleet was destroyed in {state['fired']} shots, final blow by @{user}"
        g.comment(f"{text}\n\n🏆 **That was the last ship. The whole fleet is destroyed in {state['fired']} shots!**"
                  f"{' 🎯 New record!' if record else ''}\n\n{final}\n\nA new fleet has been hidden on the profile.")
        new_game(state)
    else:
        left = len(fleet) - len(state["sunk"])
        g.comment(f"{text}\n\n" + "\n".join(board(state, links=False)) +
                  f"\n\n{left} ship{'s' if left != 1 else ''} still hiding. Come back for another shot or invite a friend!")

    g.save(STATE, state)
    g.replace_section(START, END, render(state))
    return 0


def rerender():
    state = g.load(STATE, default)
    g.save(STATE, state)
    g.replace_section(START, END, render(state))
