"""Private pass-and-play console for Secret Missions."""
import argparse
import os
import sys

import config
import game
import generator
import storage
import validation
from ui import messages


def terminal_ready():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        console = ctypes.WinDLL("kernel32")
        console.GetStdHandle.restype = wintypes.HANDLE
        handle = wintypes.HANDLE(console.GetStdHandle(-11))
        mode = wintypes.DWORD()
        return (console.GetConsoleMode(handle, ctypes.byref(mode))
                and console.SetConsoleMode(handle, mode.value | 4))
    return os.environ.get("TERM", "").lower() not in ("", "dumb", "unknown")


def clear():
    print("\033[2J\033[3J\033[H", end="", flush=True)


def ask_language(value=None):
    if value is not None:
        try:
            return validation.selection(value)
        except ValueError:
            pass
    while True:
        print("\n".join(f"{i}  {label}" for i, label in enumerate(config.LANGUAGES.values(), 1)))
        try:
            return validation.selection(input("Language / Sprache / Langue / Taal / Nyelv [Magyar]: "))
        except ValueError:
            print("1 – 5")


def ask_count(ui):
    while True:
        try:
            return validation.count(int(input(f"{ui['count']} (2–{config.MAX_PLAYERS}) ")))
        except ValueError:
            print(ui["invalid"])


def ask_changes(ui):
    while True:
        answer = input(ui["review"] + ": ").strip()
        if not answer:
            return None
        numbers = answer.replace(",", " ").split()
        if numbers and set(numbers) <= {"1", "2", "3"} and len(numbers) == len(set(numbers)):
            break
        print(ui["invalid"])
    changes = {}
    modes = {"1": "easier", "2": "standard", "3": "harder"}
    for number in numbers:
        while True:
            choice = input(ui["difficulty"].format(i=number) + ": ").strip()
            if choice == "0":
                return {}
            if choice in modes:
                changes[validation.LEVELS[int(number) - 1]] = modes[choice]
                break
            print(ui["invalid"])
    return changes


def reveal(path, state, name, ui):
    message = ""
    while True:
        player = game.lookup(state, name)
        clear()
        print(ui["title"].format(name=player["name"]))
        for number, level in enumerate(validation.LEVELS, 1):
            mid = player["missions"][level]
            text = next(m["text"] for m in state["missions"][level] if m["id"] == mid)
            print(f"\n{number}. {ui[level]}\n{text}")
        print("\n" + ui["secret"], ui["pass"])
        if player["accepted"]:
            input(ui["hide"] + ".")
            clear()
            return state
        if message:
            print(message)
            message = ""
        changes = ask_changes(ui)
        clear()
        if changes == {}:
            continue
        if changes is None:
            updated = game.review(state, name)
            storage.save(path, updated)
            return updated
        print(ui["preparing"], flush=True)
        try:
            generator.preflight()
            replacements = generator.replacements(state, changes)
        except generator.GenerationError as error:
            reason = "similar" if str(error) == "too similar to previous missions" else "failed"
            message = ui[reason] + " " + ui["unchanged"]
            continue
        updated = game.review(state, name, replacements)
        storage.save(path, updated)
        state = updated


def play(path, state, ui):
    clear()
    message = ""
    while True:
        registered = len(state["players"])
        registering = registered < state["player_count"]
        if registered:
            print(ui["roster"] + " · " + " · ".join(p["name"] for p in state["players"]))
        if registering:
            print(ui["player"].format(i=registered + 1, n=state["player_count"]))
        else:
            print(ui["lookup"])
        print("\n" + ui["private"])
        print(ui["quit"])
        if message:
            print(message)
            message = ""
        name = input(ui["name"] + ": ")
        clear()
        if validation.normalized(name.strip()) == "/quit":
            return
        try:
            player = game.lookup(state, name)
        except ValueError:
            message = ui["bad_name"]
            continue
        if registering and player:
            choice = input(ui["duplicate"] + ": ")
            clear()
            if choice.strip():
                continue
        elif registering:
            state = game.register(state, name)
            storage.save(path, state)
        elif not player:
            message = ui["unknown"]
            continue
        state = reveal(path, state, name, ui)


def choose_game(ui):
    ids = storage.saved_ids()
    if not ids:
        return None
    print(ui["saved"])
    for timestamp in ids:
        print(timestamp)
    while True:
        answer = input(ui["resume"] + ": ").strip()
        if storage.valid_id(answer) and int(answer) in ids:
            return int(answer)
        if not answer:
            return None
        print(ui["bad_id"])


def start(args, ui):
    timestamp = args.resume
    if timestamp is None:
        target = ask_language(args.language)
        ui.update(messages(target))
        if not args.new:
            timestamp = choose_game(ui)
    if timestamp is not None:
        if not storage.valid_id(str(timestamp)):
            raise ValueError
        with storage.resume(int(timestamp)) as (path, state):
            ui.update(messages(state["language"]))
            play(path, state, ui)
        return
    players = ask_count(ui)
    while True:
        try:
            generator.preflight()
            print(ui["preparing"], flush=True)
            pool = generator.generate(players, target, args.model, config.PROMPT_VERSION)
            break
        except generator.GenerationError:
            print(ui["failed"])
            if input(ui["retry"] + ": ").strip() != "1":
                return
    with storage.new(players, target, args.model, config.PROMPT_VERSION, pool) as saved:
        play(*saved, ui)


def main():
    parser = argparse.ArgumentParser(description="Secret Missions 1.0.0")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--new", action="store_true", help="skip the saved game menu")
    mode.add_argument("--resume", metavar="GAME_ID")
    parser.add_argument("--language", help=", ".join(config.LANGUAGES))
    parser.add_argument("--model", default=config.MODEL, help="override the Codex model for new games")
    args = parser.parse_args()
    ui = messages(args.language or "English")
    if not terminal_ready():
        print(ui["terminal"], file=sys.stderr)
        return 1
    try:
        try:
            start(args, ui)
        finally:
            clear()
    except (KeyboardInterrupt, EOFError):
        return 130
    except storage.InUse:
        print(ui["locked"])
        return 1
    except (ValueError, OSError):
        print(ui["storage"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
