"""State transitions are immutable so a failed save never consumes a player slot."""
from random import SystemRandom

import config
from validation import LEVELS, clean, count, language, mission_key, normalized, require, selection, validate_pool


def name_key(name):
    key = normalized(clean(name)).strip()
    require(key and key != "/quit", "invalid name")
    return key


def lookup(game, name):
    key = name_key(name)
    return next((p for p in game["players"] if name_key(p["name"]) == key), None)


def create(players, target, model, version, pool, timestamp):
    validate_pool(pool, players)
    return {
        "schema_version": 3,
        "rejected": [],
        "game_id": timestamp,
        "created_at_epoch_ms": timestamp,
        "player_count": players,
        "language": selection(target),
        "generation": {"model": model, "reasoning_effort": config.EFFORT, "prompt_version": version},
        "missions": {
            level: [{"id": f"{level[0].upper()}{i:02}", "text": text}
                    for i, text in enumerate(pool[level], 1)]
            for level in LEVELS
        },
        "players": [],
    }


def register(game, name, rng=None):
    require(len(game["players"]) < game["player_count"], "registration complete")
    require(lookup(game, name) is None, "duplicate name")
    rng = rng or SystemRandom()
    used = {mid for player in game["players"] for mid in player["missions"].values()}
    assigned = {}
    for level in LEVELS:
        available = [m["id"] for m in game["missions"][level] if m["id"] not in used]
        assigned[level] = rng.choice(available)
    player = {"name": clean(name), "missions": assigned, "accepted": False}
    return {**game, "players": [*game["players"], player]}


def review(state, name, replacements=None):
    """Either apply a batch of replacements or finalize this player's set."""
    player = lookup(state, name)
    require(player and not player["accepted"])
    updated = {**player, "missions": player["missions"].copy()}
    missions = state["missions"].copy()
    rejected = state["rejected"].copy()
    if replacements is None:
        updated["accepted"] = True
    else:
        require(replacements and replacements.keys() <= set(LEVELS))
        used = {m["id"] for items in missions.values() for m in items}
        used.update(m["id"] for m in rejected)
        for level, text in replacements.items():
            items = missions[level].copy()
            index = next(i for i, m in enumerate(items) if m["id"] == player["missions"][level])
            rejected.append(items[index])
            new_id = f"R{len(rejected)}"
            while new_id in used:
                new_id += "R"
            used.add(new_id)
            items[index] = {"id": new_id, "text": text}
            missions[level] = items
            updated["missions"][level] = new_id
    return {**state, "missions": missions, "rejected": rejected,
            "players": [updated if p is player else p for p in state["players"]]}


def validate(game, timestamp):
    require(type(game) is dict)
    version = game.get("schema_version")
    require(type(version) is int and version in (1, 2, 3))
    fields = {
        "schema_version", "game_id", "created_at_epoch_ms", "player_count",
        "language", "generation", "missions", "players"
    }
    require(game.keys() == (fields if version == 1 else fields | {"rejected"}))
    for field in ("game_id", "created_at_epoch_ms"):
        require(type(game[field]) is int and game[field] == timestamp > 0)
    n = count(game["player_count"])
    require(language(game["language"]) == game["language"])
    meta = game["generation"]
    require(type(meta) is dict and meta.keys() == {"model", "reasoning_effort", "prompt_version"})
    require(all(clean(value) for value in meta.values()))
    missions = game["missions"]
    require(type(missions) is dict and missions.keys() == set(LEVELS))
    categories = {}
    for level, items in missions.items():
        require(type(items) is list)
        for item in items:
            require(type(item) is dict and item.keys() == {"id", "text"})
            mid = item["id"]
            require(clean(mid) and mid not in categories)
            categories[mid] = level
    validate_pool({k: [m["text"] for m in v] for k, v in missions.items()}, n, legacy=version < 3)

    if version >= 2:
        require(type(game["rejected"]) is list)
        ids = set(categories)
        keys = {mission_key(m["text"]) for items in missions.values() for m in items}
        for item in game["rejected"]:
            require(type(item) is dict and item.keys() == {"id", "text"})
            key = mission_key(item["text"])
            require(clean(item["id"]) and item["id"] not in ids and key not in keys)
            ids.add(item["id"])
            keys.add(key)

    players = game["players"]
    require(type(players) is list and len(players) <= n)
    names, used = set(), set()
    for player in players:
        expected = {"name", "missions"} if version == 1 else {"name", "missions", "accepted"}
        require(type(player) is dict and player.keys() == expected)
        if version >= 2:
            require(type(player["accepted"]) is bool)
        key = name_key(player["name"])
        require(key not in names and player["name"] == player["name"].strip())
        names.add(key)
        refs = player["missions"]
        require(type(refs) is dict and refs.keys() == set(LEVELS))
        for level, mid in refs.items():
            require(type(mid) is str and categories.get(mid) == level and mid not in used)
            used.add(mid)
    if version == 1:
        # Legacy players have never had the opportunity to review their tasks.
        return {**game, "schema_version": 2, "rejected": [],
                "players": [{**p, "accepted": False} for p in players]}
    return game
