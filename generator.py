"""One private Codex session per attempt. Only the benchmark retains responses."""
import json
from pathlib import Path
import subprocess
import tempfile
import time

import config
import novelty
import prompts
import validation


class GenerationError(Exception):
    pass


def preflight():
    try:
        for args in (["exec", "--help"], ["login", "status"]):
            result = subprocess.run(["codex", *args], shell=False, capture_output=True,
                                    stdin=subprocess.DEVNULL, encoding="utf-8", timeout=15)
            if args[0] == "exec":
                flags = ("--ephemeral", "--skip-git-repo-check", "--sandbox", "--color",
                         "--model", "--output-schema", "--output-last-message", "--json")
                if result.returncode or not all(flag in result.stdout for flag in flags):
                    raise GenerationError("Update Codex CLI and try again.")
            elif result.returncode:
                raise GenerationError("Run codex login before starting a new game.")
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        raise GenerationError("Check that Codex CLI is installed and available.") from None


def usage(events):
    for line in reversed(events.splitlines()):
        try:
            event = json.loads(line)
            if event.get("type") == "turn.completed":
                return event.get("usage")
        except (ValueError, AttributeError, RecursionError):
            continue


def attempt(prompt, model, timeout, record=None):
    with tempfile.TemporaryDirectory() as work:
        output = Path(work) / "result.json"
        args = [
            "codex", "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
            "--color", "never", "--json", "-m", model, "-c",
            f'model_reasoning_effort="{config.EFFORT}"',
            "--output-schema", str(config.ROOT / "mission-schema.json"),
            "--output-last-message", str(output), "-",
        ]
        run = subprocess.run(args, input=prompt, shell=False, capture_output=True,
                             cwd=work, encoding="utf-8", timeout=timeout)
        if record is not None:
            record.update(exit_code=run.returncode, usage=usage(run.stdout))
        if run.returncode:
            raise GenerationError("CLI failed")
        response = output.read_text(encoding="utf-8")
        if record is not None:
            record["output"] = response
        try:
            return validation.parse(response)
        except (ValueError, RecursionError):
            raise GenerationError("invalid JSON") from None


def generate(players, language, model, version, *, timeout=None, trace=None):
    validation.count(players)
    language = validation.language(language)
    if timeout is None:
        timeout = config.generation_timeout(players)
    return _request(model, timeout,
                    lambda failure: prompts.render(version, players, language, failure),
                    lambda pool: validation.validate_pool(pool, players), trace)


def _request(model, timeout, render, validate, trace=None):
    failure = None
    for _ in range(3):
        prompt = render(failure)
        start = time.monotonic()
        record = {"exit_code": None, "usage": None}
        try:
            pool = attempt(prompt, model, timeout, record if trace is not None else None)
            result = validate(pool)
        except subprocess.TimeoutExpired:
            failure = "timeout"
        except (OSError, UnicodeError):
            failure = "unreadable result"
        except (ValueError, GenerationError) as error:
            failure = str(error)
        else:
            return result
        finally:
            record["seconds"] = round(time.monotonic() - start, 3)
            if trace is not None:
                trace.append(record)
        record["error"] = failure
        if failure == "unrecognized language":
            break
    raise GenerationError(failure)


def replacements(state, changes):
    validation.require(changes and changes.keys() <= set(validation.LEVELS))
    validation.require(all(mode in ("easier", "standard", "harder") for mode in changes.values()))
    excluded = {m["text"]
                for items in state["missions"].values() for m in items}
    excluded.update(m["text"] for m in state["rejected"])
    pending = dict(changes)
    accepted = {}

    def validate(pool):
        fresh = novelty.distinct_replacements(pool, pending, excluded)
        accepted.update(fresh)
        excluded.update(fresh.values())
        for level in fresh:
            del pending[level]
        validation.require(not pending, "too similar to previous missions")
        return accepted

    return _request(
        state["generation"]["model"], config.TIMEOUT,
        lambda failure: prompts.replacement(state["player_count"], state["language"], pending, failure),
        validate,
    )
