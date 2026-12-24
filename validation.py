import json
import unicodedata

import config

LEVELS = ("easy", "medium", "hard")


def require(condition, reason="invalid data"):
    if not condition:
        raise ValueError(reason)


def parse(text):
    def unique_keys(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate keys")
        return obj

    return json.loads(text, object_pairs_hook=unique_keys)


def clean(value):
    require(isinstance(value, str) and not any(
        unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value
    ), "invalid text")
    return value.strip()


def language(value):
    value = clean(value)
    require(len(value) <= 100, "invalid language")
    return value or config.LANGUAGE


def selection(value):
    value = normalized(language(value))
    for index, (key, label) in enumerate(config.LANGUAGES.items(), 1):
        if value in (str(index), normalized(key), normalized(label)):
            return key
    raise ValueError("unsupported language")


def count(n):
    require(type(n) is int and 2 <= n <= config.MAX_PLAYERS, "invalid player count")
    return n


def normalized(value):
    return unicodedata.normalize("NFKC", value).casefold()


def mission_key(item):
    require(clean(item) and len(item) <= 500, "empty or excessive mission")
    key = "".join(c for c in normalized(item)
                  if not c.isspace() and not unicodedata.category(c).startswith("P"))
    require(key, "blank mission")
    return key


def validate_pool(pool, players, *, legacy=False):
    count(players)
    require(type(pool) is dict and pool.keys() == set(LEVELS), "expected three difficulty keys")
    if all(items == [] for items in pool.values()):
        raise ValueError("unrecognized language")
    seen = set()
    expected = players * 2 if legacy else players
    for items in pool.values():
        require(type(items) is list and len(items) == expected, "incorrect mission count")
        for item in items:
            key = mission_key(item)
            require(key not in seen, "blank or duplicate mission")
            seen.add(key)
    return pool
