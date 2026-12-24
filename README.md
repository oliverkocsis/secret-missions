# Secret Missions

A pass-and-play party game for 2–20 people ages seven and up. Each player gets three secret missions to complete during a gathering. Play on one terminal in English, German, French, Dutch or Hungarian.

## Quick start

Use Python 3.11 or later and the authenticated Codex CLI. No Python packages are required. If you downloaded a release, open the extracted folder in a terminal. To work from Git, clone the repository first.

```sh
git clone https://github.com/oliverkocsis/secret-missions.git
cd secret-missions
```

Sign in with `codex login` if needed. Start the game from the project directory.

```sh
python3 main.py
```

Choose a language and start or resume a game. Players enter their names one at a time. Type mission numbers to request changes, or press Enter to accept the set permanently and hide it before passing the device. Accepted missions can be viewed again by entering the same name.

New games and replacements use the organizer’s Codex account. Existing assignments can be viewed offline. The menu shows player names and anyone who knows a name can view that player’s missions. Saves in `games/` are plain text. Use a private terminal and check that it clears scrollback.

## Documentation

- [Playing instructions and troubleshooting](docs/PLAY.md)
- [Product specification](docs/PRODUCT.md)
- [Development, testing and releases](docs/DEVELOPMENT.md)
- [Mission generation benchmark](docs/BENCHMARK.md)
- [Backlog](docs/backlog/)
- [Changelog](docs/changelog/)
- [Agent instructions](AGENTS.md)
- [Product Development Template](https://github.com/oliverkocsis/product-building-toolkit/blob/main/handbooks/product-development-template.md)
