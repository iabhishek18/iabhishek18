#!/usr/bin/env python3
"""Community Four in a Row, played through GitHub issues.

A visitor opens an issue titled ``four|drop|<column 1-7>``. This script plays
that move for the community (red), lets the bot (yellow) reply, updates
game/state.json and redraws the board between the GAME markers in README.md.

Usage: four_in_a_row.py <issue title> <issue author>
Writes the reply for the issue to game/comment.md.
Exit code 0 = state changed (commit it), 3 = invalid move (just comment).
"""
import json
import math
import os
import random
import sys
import urllib.parse

ROWS, COLS = 6, 7
EMPTY, RED, YELLOW = 0, 1, 2
DEPTH = 4  # bot search depth: strong enough to be fun, weak enough to beat
REPO = os.environ.get("GITHUB_REPOSITORY", "iabhishek18/iabhishek18")
STATE = "game/state.json"
README = "README.md"
COMMENT = "game/comment.md"
START, END = "<!-- GAME:START -->", "<!-- GAME:END -->"
DISC = {EMPTY: "⚪", RED: "🔴", YELLOW: "🟡"}


# ---------------------------------------------------------------- board logic
def new_board():
    return [[EMPTY] * COLS for _ in range(ROWS)]


def valid_cols(b):
    return [c for c in range(COLS) if b[0][c] == EMPTY]


def drop(b, col, piece):
    for r in range(ROWS - 1, -1, -1):
        if b[r][col] == EMPTY:
            b[r][col] = piece
            return r
    raise ValueError("column full")


def undo(b, col):
    for r in range(ROWS):
        if b[r][col] != EMPTY:
            b[r][col] = EMPTY
            return


def lines():
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(r + dr * i, c + dc * i) for i in range(4)]
                if all(0 <= rr < ROWS and 0 <= cc < COLS for rr, cc in cells):
                    yield cells


LINES = list(lines())


def winner(b):
    for cells in LINES:
        v = b[cells[0][0]][cells[0][1]]
        if v != EMPTY and all(b[r][c] == v for r, c in cells):
            return v
    return None


def full(b):
    return not valid_cols(b)


# ------------------------------------------------------------------------ bot
def score(b, piece):
    opp = RED if piece == YELLOW else YELLOW
    s = sum(3 for r in range(ROWS) if b[r][COLS // 2] == piece)
    for cells in LINES:
        w = [b[r][c] for r, c in cells]
        mine, theirs, empty = w.count(piece), w.count(opp), w.count(EMPTY)
        if mine == 3 and empty == 1:
            s += 5
        elif mine == 2 and empty == 2:
            s += 2
        if theirs == 3 and empty == 1:
            s -= 4
    return s


def minimax(b, depth, alpha, beta, maximizing):
    w = winner(b)
    if w == YELLOW:
        return 1_000_000 + depth
    if w == RED:
        return -1_000_000 - depth
    if depth == 0 or full(b):
        return score(b, YELLOW)
    cols = sorted(valid_cols(b), key=lambda c: abs(c - COLS // 2))
    if maximizing:
        best = -math.inf
        for c in cols:
            drop(b, c, YELLOW)
            best = max(best, minimax(b, depth - 1, alpha, beta, False))
            undo(b, c)
            alpha = max(alpha, best)
            if alpha >= beta:
                break
        return best
    best = math.inf
    for c in cols:
        drop(b, c, RED)
        best = min(best, minimax(b, depth - 1, alpha, beta, True))
        undo(b, c)
        beta = min(beta, best)
        if alpha >= beta:
            break
    return best


def bot_move(b):
    scored = []
    for c in valid_cols(b):
        drop(b, c, YELLOW)
        scored.append((minimax(b, DEPTH - 1, -math.inf, math.inf, False), c))
        undo(b, c)
    top = max(s for s, _ in scored)
    return random.choice([c for s, c in scored if s == top])


# ------------------------------------------------------------------ rendering
def issue_link(title, body):
    q = urllib.parse.urlencode({"title": title, "body": body})
    return f"https://github.com/{REPO}/issues/new?{q}"


DROP_BODY = "Just press **Submit new issue** — you don't need to change anything. The board updates in about a minute."


def render(state):
    b = state["board"]
    cols = valid_cols(b)
    out = [START, "", "<div align=\"center\">", ""]
    out.append(f"**Game #{state['game']}** · it's **your** turn 🔴 — click a column number to drop a disc"
               if not state.get("just_finished") else
               f"**Game #{state['game']}** has just started — click a column number to make the first move 🔴")
    out.append("")
    header = []
    for c in range(COLS):
        if c in cols:
            header.append(f"[**{c + 1}**]({issue_link(f'four|drop|{c + 1}', DROP_BODY)})")
        else:
            header.append(f"~~{c + 1}~~")
    out.append("| " + " | ".join(header) + " |")
    out.append("|" + ":-:|" * COLS)
    for row in b:
        out.append("| " + " | ".join(DISC[v] for v in row) + " |")
    out.append("")
    st = state["stats"]
    out.append(f"🏆 Community wins: **{st['red']}** · 🤖 Bot wins: **{st['yellow']}** · 🤝 Draws: **{st['draw']}**")
    out.append("")
    if state.get("last_result"):
        out.append(f"_Last game: {state['last_result']}_")
        out.append("")
    out.append("</div>")
    out.append("")

    if state["recent"]:
        out.append("<details><summary><b>🕹️ Last moves</b></summary>")
        out.append("")
        out.append("| Player | Move | Bot reply |")
        out.append("|:--|:-:|:-:|")
        for m in state["recent"][:8]:
            reply = m["bot"] if m["bot"] else "—"
            out.append(f"| [@{m['user']}](https://github.com/{m['user']}) | {m['col']} | {reply} |")
        out.append("")
        out.append("</details>")
        out.append("")

    if state["players"]:
        top = sorted(state["players"].items(), key=lambda kv: (-kv[1], kv[0].lower()))[:5]
        out.append("<details><summary><b>🥇 Top players</b></summary>")
        out.append("")
        out.append("| Player | Moves |")
        out.append("|:--|:-:|")
        for user, n in top:
            out.append(f"| [@{user}](https://github.com/{user}) | {n} |")
        out.append("")
        out.append("</details>")
        out.append("")

    out.append("<sub>How it works: clicking a number opens a pre-filled issue; a GitHub Action plays your move, "
               "lets the bot reply and updates this board. Everyone plays the same game together.</sub>")
    out.append("")
    out.append(END)
    return "\n".join(out)


def update_readme(state):
    with open(README) as f:
        s = f.read()
    a, z = s.index(START), s.index(END) + len(END)
    with open(README, "w") as f:
        f.write(s[:a] + render(state) + s[z:])


def board_md(b):
    rows = ["| " + " | ".join(str(c + 1) for c in range(COLS)) + " |", "|" + ":-:|" * COLS]
    rows += ["| " + " | ".join(DISC[v] for v in row) + " |" for row in b]
    return "\n".join(rows)


# ----------------------------------------------------------------------- main
def load():
    if os.path.exists(STATE):
        with open(STATE) as f:
            return json.load(f)
    return {"game": 1, "board": new_board(), "moves": 0,
            "stats": {"red": 0, "yellow": 0, "draw": 0},
            "players": {}, "recent": [], "last_result": ""}


def save(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(state, f, indent=1)


def comment(text):
    os.makedirs(os.path.dirname(COMMENT), exist_ok=True)
    profile = f"https://github.com/{REPO.split('/')[0]}"
    with open(COMMENT, "w") as f:
        f.write(text + f"\n\n[⬅️ Back to the board]({profile})\n")


def finish(state, result, text, user):
    key = {RED: "red", YELLOW: "yellow", None: "draw"}[result]
    state["stats"][key] += 1
    state["last_result"] = text
    final = board_md(state["board"])
    state["game"] += 1
    state["board"] = new_board()
    state["moves"] = 0
    state["just_finished"] = True
    return final


def main():
    title, user = sys.argv[1].strip(), sys.argv[2].strip()
    parts = title.lower().split("|")
    if len(parts) != 3 or parts[0] != "four" or parts[1] != "drop" or parts[2] not in "1234567" or len(parts[2]) != 1:
        comment(f"🤔 @{user}, I couldn't read that move. Use the column links on the profile to play.")
        return 3

    col = int(parts[2]) - 1
    state = load()
    b = state["board"]
    if col not in valid_cols(b):
        comment(f"🚫 @{user}, column {col + 1} is full. Pick another column on the profile.")
        return 3

    state.pop("just_finished", None)
    state["players"][user] = state["players"].get(user, 0) + 1
    drop(b, col, RED)
    state["moves"] += 1
    move = {"user": user, "col": col + 1, "bot": None}
    state["recent"] = ([move] + state["recent"])[:20]

    if winner(b) == RED:
        final = finish(state, RED, f"🎉 the community won game #{state['game']} — winning move by @{user}!", user)
        comment(f"🎉 @{user}, you dropped in column **{col + 1}** and **won game #{state['game'] - 1}** for the community!\n\n"
                f"{final}\n\nA new game has started.")
    elif full(b):
        final = finish(state, None, f"🤝 game #{state['game']} ended in a draw.", user)
        comment(f"🤝 @{user}, column **{col + 1}** filled the board — it's a draw.\n\n{final}\n\nA new game has started.")
    else:
        reply = bot_move(b)
        drop(b, reply, YELLOW)
        state["moves"] += 1
        move["bot"] = reply + 1
        if winner(b) == YELLOW:
            final = finish(state, YELLOW, f"🤖 the bot won game #{state['game']}. Get your revenge!", user)
            comment(f"🔴 @{user} dropped in column **{col + 1}**, then 🤖 the bot replied in column **{reply + 1}** and **won**.\n\n"
                    f"{final}\n\nA new game has started — get your revenge!")
        elif full(b):
            final = finish(state, None, f"🤝 game #{state['game']} ended in a draw.", user)
            comment(f"🤝 @{user}, the board is full — it's a draw.\n\n{final}\n\nA new game has started.")
        else:
            comment(f"✅ @{user}, you dropped 🔴 in column **{col + 1}**. 🤖 The bot answered in column **{reply + 1}**.\n\n"
                    f"{board_md(b)}\n\nYour turn again — or invite a friend to make the next move!")

    save(state)
    update_readme(state)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--render":
        update_readme(load())
        sys.exit(0)
    sys.exit(main())
