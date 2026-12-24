# Playing Secret Missions 1.0.0

## Setup

Use Python 3.11 or newer and a recent Codex CLI on macOS, Linux or Windows. The game has no Python package dependencies. Use a private, interactive UTF-8 terminal that supports ANSI screen and scrollback clearing. Enable virtual terminal processing on Windows by using a modern terminal such as Windows Terminal. Before a new game, check your installation and sign in with Codex if needed.

```sh
python3 --version
codex --version
codex login status
codex login
```

Run these commands from the repository directory. Substitute `python3.11` or `py -3.11` if needed.

```sh
python3 main.py
python3 main.py --new
python3 main.py --new --language French
python3 main.py --resume 1798110000123
```

Use your own game ID in the last command. With no arguments, choose a language, then select a saved ID or press Enter for a new game. The choices are English, Deutsch, Français, Nederlands and Magyar. Press Enter for Hungarian. The `--language` option also accepts the language’s English or local name.

A resumed game uses its saved language. The `--resume` command skips the menus. Older games keep their missions and names. Each player gets a chance to review their original set. For older mission languages outside the list, the interface uses English.

## Passing the device

1. Choose 2 to 20 players. The game uses the organizer’s Codex access to generate exactly one easy, one medium and one hard mission per player. Four players need 12 missions.
2. With everyone else looking away, enter your name. The menu shows registered names so you can check spelling. If two people share a name, use distinct nicknames.
3. Read your three numbered missions. Press **Enter** on an empty line to accept the whole set permanently and hide it. Wait until the menu returns before handing over the device.
4. To change missions before accepting, type their numbers together, for example `1 3` to replace the first and third while keeping the second. For each, choose `1` for easier, `2` for similar difficulty, `3` for harder or `0` to cancel the batch. Adjustments stay within the original tier and keep its points. Review the new set and repeat as needed before accepting.
5. Enter your name to return to an unfinished review or see accepted missions again. Accepted missions are read-only. Use `/quit` at a name prompt to close. Assignments and replacements are saved before display. Resuming and looking up existing missions work offline. Only new games and explicit replacement requests invoke Codex.

Steer conversations without revealing your objective or asking directly for the target behavior. Anyone can decline an interaction. Skip any unsuitable mission. Agree on the rules before play and score together afterward. Easy earns 1 point, medium 2 and hard 3. Optionally add 2 for correctly guessing another mission and deduct 1 for a wrong public accusation. The app keeps no score.

Codex generates one new mission per selected slot using the model saved in the game. New games and replacements use medium reasoning effort. If a replacement duplicates an existing task, only the affected slot needs another attempt. The app checks them locally against the entire pool and previously rejected missions, without sending names or existing missions. It filters normalized duplicates, similar wording and some recurring mechanics. Similar ideas can still slip through. Request another replacement if needed. If generation fails after up to three attempts, the current set stays unchanged.

## Privacy and troubleshooting

Names are an honor system. Anyone who knows a name can use it. Each `games/<id>.json` contains all names, assignments, unassigned missions and rejected missions in plain text. Keep this folder private and outside cloud sync. Avoid terminals that record sessions. Clearing cannot protect against screen recordings or terminals that retain history. Check scrollback with a test game before passing the device. If old text remains, use a different terminal.

Only one session can use a game at a time. Close it before reopening the same ID. A damaged or incompatible file is left in place. If saving fails, check disk space and permissions before resuming the last saved state.

The timeout is 180 seconds per attempt for up to eight players. Larger games allow 30 seconds per player per attempt at the default setting. The organizer can override the model with `--model` for new games. Select a model that supports medium reasoning and structured output. The game never falls back to another model. To adjust capacity or the generation timeout, edit `MAX_PLAYERS` or `TIMEOUT` in `config.py`. Keep the limit at least as high as the largest game you want to resume.
