"""Community Hangman with developer words. Issue title: ``hangman|guess|<letter>``."""
import random
import string

import games_common as g

STATE = "game/hangman.json"
START, END = "<!-- HANGMAN:START -->", "<!-- HANGMAN:END -->"
MAX_WRONG = 6

WORDS = {
    "Languages": ["PYTHON", "JAVASCRIPT", "TYPESCRIPT", "KOTLIN", "GOLANG", "HASKELL", "ELIXIR", "RUST", "SWIFT", "SCALA"],
    "Tools": ["DOCKER", "KUBERNETES", "GITHUB", "WEBPACK", "TERMINAL", "POSTGRES", "REDIS", "NGINX", "LINUX", "VSCODE"],
    "Concepts": ["RECURSION", "ALGORITHM", "COMPILER", "CLOSURE", "PROMISE", "MUTEX", "REGEX", "BOOLEAN", "POINTER",
                 "INTERFACE", "ITERATOR", "DEADLOCK", "MIDDLEWARE", "WEBSOCKET", "FRAMEWORK", "DEBUGGER", "VARIABLE"],
    "AI & ML": ["TENSOR", "GRADIENT", "NEURAL", "TRANSFORMER", "EMBEDDING", "DATASET", "PROMPT", "TOKENIZER", "BACKPROP",
                "OVERFITTING", "INFERENCE", "ATTENTION"],
    "Web": ["FRONTEND", "BACKEND", "COOKIE", "BROWSER", "ROUTER", "COMPONENT", "SERVERLESS", "GRAPHQL", "DATABASE"],
}

GALLOWS = [
    ["  +---+", "  |   |", "      |", "      |", "      |", "      |", "========="],
    ["  +---+", "  |   |", "  O   |", "      |", "      |", "      |", "========="],
    ["  +---+", "  |   |", "  O   |", "  |   |", "      |", "      |", "========="],
    ["  +---+", "  |   |", "  O   |", " /|   |", "      |", "      |", "========="],
    ["  +---+", "  |   |", "  O   |", " /|\\  |", "      |", "      |", "========="],
    ["  +---+", "  |   |", "  O   |", " /|\\  |", " /    |", "      |", "========="],
    ["  +---+", "  |   |", "  O   |", " /|\\  |", " / \\  |", "      |", "========="],
]


def pick_word(used):
    pool = [(cat, w) for cat, ws in WORDS.items() for w in ws if w not in used]
    if not pool:
        used.clear()
        pool = [(cat, w) for cat, ws in WORDS.items() for w in ws]
    return random.choice(pool)


def new_round(state):
    cat, word = pick_word(state.setdefault("used", []))
    state["used"].append(word)
    state.update(round=state.get("round", 0) + 1, category=cat, secret=g.hide(word), guessed=[], wrong=0)


def default():
    s = {"stats": {"solved": 0, "failed": 0}, "players": {}, "recent": [], "last_result": ""}
    new_round(s)
    return s


def masked(word, guessed):
    return " ".join(c if c in guessed else "_" for c in word)


def render(state):
    word = g.reveal(state["secret"])
    guessed, wrong = state["guessed"], state["wrong"]
    lives = "❤️" * (MAX_WRONG - wrong) + "🖤" * wrong
    out = ['<div align="center">', "",
           f"**Round #{state['round']}** · Category: **{state['category']}** · {len(word)} letters · {lives}", "",
           "```text", *GALLOWS[wrong], "", "   " + masked(word, guessed), "```", "",
           "**Pick a letter:**", ""]
    for row in ("ABCDEFGHI", "JKLMNOPQR", "STUVWXYZ"):
        keys = []
        for ch in row:
            if ch not in guessed:
                keys.append(f"[**{ch}**]({g.issue_link(f'hangman|guess|{ch}')})")
            else:
                keys.append(f"~~{ch}~~{'✅' if ch in word else '❌'}")
        out.append(" · ".join(keys) + "  ")
    st = state["stats"]
    out += ["", f"🧠 Words solved: **{st['solved']}** · 💀 Words lost: **{st['failed']}**", ""]
    if state["last_result"]:
        out += [f"_Last round: {state['last_result']}_", ""]
    out += ["</div>", ""]
    out += g.recent_moves("🕹️ Last guesses", state["recent"], "| Player | Letter | Result |",
                          lambda m: f"| {g.user_link(m['user'])} | {m['letter']} | {m['result']} |")
    out += g.leaderboard("🥇 Top word hunters", state["players"], "Letters found")
    return "\n".join(out)


def main(title, user):
    parts = title.strip().split("|")
    if len(parts) != 3 or parts[1].lower() != "guess" or len(parts[2].strip()) != 1 \
            or parts[2].strip().upper() not in string.ascii_uppercase:
        g.comment(f"🤔 @{user}, I couldn't read that guess. Use the letter links on the profile to play.")
        return 3
    letter = parts[2].strip().upper()
    state = g.load(STATE, default)
    word = g.reveal(state["secret"])
    if letter in state["guessed"]:
        g.comment(f"🔁 @{user}, **{letter}** has already been guessed this round. Pick another letter on the profile.")
        return 3

    state["guessed"].append(letter)
    hits = word.count(letter)
    if hits:
        state["players"][user] = state["players"].get(user, 0) + hits
        result = f"✅ ×{hits}"
    else:
        state["wrong"] += 1
        result = "❌"
    state["recent"] = ([{"user": user, "letter": letter, "result": result}] + state["recent"])[:20]

    view = "```text\n" + "\n".join(GALLOWS[state["wrong"]]) + "\n\n   " + masked(word, state["guessed"]) + "\n```"
    solved = all(c in state["guessed"] for c in word)
    if solved:
        state["stats"]["solved"] += 1
        state["last_result"] = f"🎉 **{word}** was solved by @{user}"
        g.comment(f"🎉 @{user}, **{letter}** completed the word **{word}**! Round #{state['round']} is solved.\n\n"
                  f"{view}\n\nA new word is waiting on the profile.")
        new_round(state)
    elif state["wrong"] >= MAX_WRONG:
        state["stats"]["failed"] += 1
        state["last_result"] = f"💀 nobody found **{word}**"
        g.comment(f"💀 @{user}, **{letter}** isn't in the word, and that was the last life. The word was **{word}**.\n\n"
                  f"{view}\n\nA new word is waiting on the profile. Get revenge!")
        new_round(state)
    elif hits:
        g.comment(f"✅ @{user}, **{letter}** appears **{hits}×** in the word!\n\n{view}\n\n"
                  f"{MAX_WRONG - state['wrong']} lives left. Come back for another letter or invite a friend.")
    else:
        g.comment(f"❌ @{user}, there's no **{letter}** in the word.\n\n{view}\n\n"
                  f"{MAX_WRONG - state['wrong']} lives left. Come back for another letter or invite a friend.")

    g.save(STATE, state)
    g.replace_section(START, END, render(state))
    return 0


def rerender():
    state = g.load(STATE, default)
    g.save(STATE, state)
    g.replace_section(START, END, render(state))
