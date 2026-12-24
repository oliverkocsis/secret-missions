"""Conservative local checks for repeated wording and common party-game mechanics."""
from difflib import SequenceMatcher
import re

from validation import LEVELS, mission_key, normalized, require

# Each pattern represents a common objective regardless of its topic or object.
# A sentence or word alone isn't a mechanic. Require the companion action too.
MECHANICS = (
    (r"sentence|satz|phrase|zin\b|mondat",
     r"finish|complet|beend|zu ende|ergänz|termin|finiss|finir|fini[tse]|afma|af te maken|"
     r"voltooi|befejez|folytas|letzten wort|dernier mot|last word|laatste woord|utolsó sz"),
    (r"word|wort|mot\b|woord|szav|szó", r"invent|made.up|erfind|erfund|verzin|bedacht|kitalál|találj ki"),
    (r"rhythm|rythm|ritm|tapp?ing|kopog|tikken|klopf",),
    (r"mistake|error|fehler|erreur|fout|hiba|téved|rosszul", r"correct|fix|bericht|verbesser|korrig|corrig|verbeter|javít|helyesb"),
    (r"riddle|rätsel|devinette|raadsel|találós",),
    (r"rhyme|reim|rime|rijm|rím",),
    (r"laugh|lach|\brire|rigol|nevet(t|és|ne|ni|het)|elnev",),
    (r"\bnod|nick(en|t|e)|hoche|knik|bólint",),
    (r"animal|tier|dier|állat", r"sound|noise|laut|geräusch|bruit|cri|geluid|hang"),
    (r"countdown|count down|rückwärts|compte à rebours|aftel|visszaszám",),
    (r"whisper|flüster|chuchot|fluister|suttog",),
    (r"clap|applaud|klatsch|applaus|klap(pen|t)|taps",),
    (r"wink|zwinker|clin d.œil|knipoog|kacsint",),
    (r"yawn|gähn|bâill|gaap|geeuw|ásít",),
)


def mechanics(text):
    text = normalized(text)
    return {i for i, patterns in enumerate(MECHANICS)
            if all(re.search(pattern, text) for pattern in patterns)}


def distinct_replacements(pool, changes, excluded):
    """Keep good replacements so only missing slots need another request."""
    require(type(pool) is dict and pool.keys() == set(LEVELS), "incorrect keys")
    seen = {mission_key(text) for text in excluded}
    blocked = set().union(*(mechanics(text) for text in excluded))
    distinct = {}
    for level in LEVELS:
        items = pool[level]
        expected = 1 if level in changes else 0
        require(type(items) is list and len(items) == expected, "incorrect counts")
        if not expected:
            continue
        text = items[0]
        key = mission_key(text)
        tags = mechanics(text)
        if key in seen or tags & blocked:
            continue
        if any(SequenceMatcher(None, key, old, autojunk=False).ratio() >= 0.8 for old in seen):
            continue
        distinct[level] = text
        seen.add(key)
        blocked.update(tags)
    return distinct
