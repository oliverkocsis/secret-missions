"""Hold an OS lock through the session, including across atomic JSON replacements."""
from contextlib import ExitStack, contextmanager, suppress
import json
import os
import tempfile
import time

import config
import game
from validation import parse, require


def saved_ids():
    return sorted((int(p.stem) for p in config.GAMES.glob("*.json")
                   if valid_id(p.stem)), reverse=True)


def valid_id(value):
    return (0 < len(value) <= 19 and value.isascii() and value.isdecimal()
            and not value.startswith("0"))


class InUse(Exception):
    pass


@contextmanager
def locked(timestamp):
    config.GAMES.mkdir(mode=0o700, exist_ok=True)
    path = config.GAMES / f"{timestamp}.json"
    lock = path.with_suffix(".lock")
    with lock.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                # A previous owner may have unlinked the file just before we locked it.
                if not lock.exists() or not os.path.samestat(os.fstat(handle.fileno()), lock.stat()):
                    raise InUse
        except (BlockingIOError, PermissionError, FileNotFoundError):
            raise InUse from None
        try:
            yield path
        finally:
            # Windows prevents deletion while another handle remains open.
            if os.name == "nt":
                handle.close()
            with suppress(OSError):
                lock.unlink()


def save(path, state):
    game.validate(state, int(path.stem))
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        with suppress(FileNotFoundError):
            os.unlink(temporary)


@contextmanager
def new(players, language, model, version, pool):
    timestamp = time.time_ns() // 1_000_000
    while True:
        with ExitStack() as session:
            try:
                path = session.enter_context(locked(timestamp))
            except InUse:
                timestamp += 1
                continue
            if os.path.lexists(path):
                timestamp += 1
                continue
            state = game.create(players, language, model, version, pool, timestamp)
            save(path, state)
            yield path, state
            return


@contextmanager
def resume(timestamp):
    require(valid_id(str(timestamp)))
    with locked(timestamp) as path:
        require(path.is_file() and not path.is_symlink())
        try:
            state = game.validate(parse(path.read_text(encoding="utf-8")), timestamp)
        except (ValueError, RecursionError):
            raise ValueError("invalid saved game") from None
        yield path, state
