"""Helpers shared by the issue-driven profile games."""
import base64
import json
import os
import urllib.parse

REPO = os.environ.get("GITHUB_REPOSITORY", "iabhishek18/iabhishek18")
OWNER = REPO.split("/")[0]
README = "README.md"
COMMENT = "game/comment.md"
ISSUE_BODY = "Just press **Submit new issue**. You don't need to change anything; the board updates in about a minute."


def issue_link(title):
    return f"https://github.com/{REPO}/issues/new?" + urllib.parse.urlencode({"title": title, "body": ISSUE_BODY})


def load(path, default):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default()


def save(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f, indent=1)


def hide(value):
    """Light obfuscation so the answer isn't readable at a glance in the state file."""
    return base64.b64encode(json.dumps(value).encode()[::-1]).decode()


def reveal(blob):
    return json.loads(base64.b64decode(blob)[::-1])


def comment(text):
    os.makedirs(os.path.dirname(COMMENT), exist_ok=True)
    with open(COMMENT, "w") as f:
        f.write(text + f"\n\n[⬅️ Back to the game](https://github.com/{OWNER})\n")


def replace_section(start, end, body):
    with open(README) as f:
        s = f.read()
    a, z = s.index(start), s.index(end) + len(end)
    with open(README, "w") as f:
        f.write(s[:a] + start + "\n" + body + "\n" + end + s[z:])


def user_link(user):
    return f"[@{user}](https://github.com/{user})"


def leaderboard(title, players, unit):
    if not players:
        return []
    top = sorted(players.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:5]
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
    out = [f"<details><summary><b>{title}</b></summary>", "", f"| | Player | {unit} |", "|:-:|:--|:-:|"]
    out += [f"| {medals[i]} | {user_link(u)} | {n} |" for i, (u, n) in enumerate(top)]
    return out + ["", "</details>", ""]


def recent_moves(title, recent, header, row):
    if not recent:
        return []
    out = [f"<details><summary><b>{title}</b></summary>", "", header, "|:--|:-:|:-:|"]
    out += [row(m) for m in recent[:8]]
    return out + ["", "</details>", ""]
