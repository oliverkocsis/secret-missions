"""Generate private trials, with separate anonymous files for blind scoring."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
import random
import time
import uuid

import config
import generator
import prompts
import validation

MODELS = ("gpt-6.2-sol", "gpt-6.3-astra")
WEIGHTS = dict(playability=25, difficulty=25, variety=20, stealth=15, clarity=10, language=5)
FLAGS = ("unsafe", "infeasible", "duplicate", "ambiguous", "misclassified")


def write(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def run(directory, case):
    model, version, players, language = case
    language = validation.language(language)
    name = uuid.uuid4().hex[:12] + ".json"
    trace = []
    pool = None
    try:
        pool = generator.generate(players, language, model, version, trace=trace)
    except generator.GenerationError:
        pass
    write(directory / "runs" / name, dict(
        model=model, prompt=version, players=players, language=language, effort=config.EFFORT,
        missions_per_level=players,
        timeout=config.generation_timeout(players), attempts=trace, valid=pool is not None,
        seconds=sum(a["seconds"] for a in trace)
    ))
    if pool:
        write(directory / "blind" / name, dict(
            players=players, language=language, missions=pool,
            scores=dict.fromkeys(WEIGHTS), flags={key: [] for key in FLAGS}, notes=""
        ))
    print(name, "valid" if pool else trace[-1]["error"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=MODELS)
    parser.add_argument("--prompts", nargs="+", choices=prompts.TEMPLATES, default=list(prompts.TEMPLATES))
    parser.add_argument("--replicates", type=int, default=2)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.replicates < 1 or args.workers < 1:
        parser.error("Choose positive worker and replicate counts.")
    try:
        generator.preflight()
    except generator.GenerationError as error:
        parser.error(str(error))
    directory = config.ROOT / "benchmarks" / str(time.time_ns())
    directory.mkdir(mode=0o700, parents=True)
    for sub in ("runs", "blind"):
        (directory / sub).mkdir()
    print(directory, flush=True)
    sizes = [(2, "English"), (4, "Dutch"), (config.MAX_PLAYERS, "Hungarian")] if args.smoke else [
        (n, "") for n in (2, 4, 8)
    ] * args.replicates
    cases = [(m, v, n, lang) for m, v, (n, lang) in product(args.models, args.prompts, sizes)]
    random.SystemRandom().shuffle(cases)
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        list(executor.map(lambda case: run(directory, case), cases))


if __name__ == "__main__":
    main()
