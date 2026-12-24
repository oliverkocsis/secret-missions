from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAMES = ROOT / "games"
MAX_PLAYERS = 20
TIMEOUT = 180
EFFORT = "medium"
LANGUAGE = "Hungarian"
MODEL = "gpt-6.3-astra"
PROMPT_VERSION = "C1"


def generation_timeout(players):
    # Eight-player trials already approached the full 180 seconds.
    return TIMEOUT if players <= 8 else TIMEOUT * players / 6


LANGUAGES = {
    "English": "English",
    "German": "Deutsch",
    "French": "Français",
    "Dutch": "Nederlands",
    "Hungarian": "Magyar",
}
