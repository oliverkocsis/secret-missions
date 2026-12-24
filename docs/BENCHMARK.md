# Mission generation benchmark

## Current generation settings

Following the owner’s speed request, new games use gpt-6.3-astra with C1, medium reasoning effort and one mission per tier per player. A live Hungarian check returned 6 missions for two players in 19.8 seconds, 12 for four in 24.9 seconds and 24 for eight in 41.0 seconds. All three passed on the first attempt. Requesting one replacement took 8.9 seconds and requesting two together took 11.3 seconds. Each timing reflects one local run. The earlier quality scores below apply only to the original high-effort settings.

## Original model and prompt comparison

On 2026-12-24 the refreshed local `codex debug models` catalog identified `gpt-6.2-sol` and `gpt-6.3-astra` as the latest eligible models. Codex CLI 0.175.0 ran fresh ephemeral sessions at high reasoning effort. All trials used the same schema, a 180-second timeout per attempt and up to three attempts. The [versioned prompts](../prompts.py) preserve the three candidates and shared English-first language instruction verbatim.

The initial comparison crossed both models with A1, B1 and C1 for 2, 4 and 8 players in Hungarian. All 18 trials passed the structural checks, 16 on the first attempt. The eight-player B1 trials on both models timed out once. The leading combinations were Astra C1 (4.33/5) and Astra B1 (4.10/5). Both were repeated at all three sizes. Timing includes failed attempts and reflects concurrent local CLI usage.

With the owner's approval, AI reviewed the anonymized pools in place of a human reviewer. Scores were recorded before joining the reviews to the model and prompt labels for each round. The six 0–5 ratings were playability (25%), difficulty progression (25%), variety (20%), stealth and fun (15%), clarity (10%) and language quality (5%). These are subjective assessments from a small sample. They cannot guarantee safety or playability of future generations.

## Results

**Selected gpt-6.3-astra, high effort, prompt C1.** Both finalists produced valid pools on five first attempts and one retry. C1 scored higher at each size, including a mean of 4.15 for eight players against B1's 3.75. Its advantage in clarity and difficulty progression justified an extra 25 seconds at the median. One C1 task required forming a group statue and having another person identify it, which seemed implausible to arrange discreetly. Both two-player C1 pools needed only one partner. A strong example involved getting that partner to reconsider a choice after learning a new detail.

| Model | Prompt | First try | Valid | Unsafe / infeasible | Duplicates | Wrong tier | Quality / 5 | Median seconds | Known tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-6.2-sol | A1 | 3 | 3/3 | 1 / 12 | 1 | 7 | 3.033 | 51.6 | 89,287 |
| gpt-6.2-sol | B1 | 2 | 3/3 | 0 / 2 | 3 | 5 | 3.917 | 145.1 | 95,417 |
| gpt-6.2-sol | C1 | 3 | 3/3 | 0 / 4 | 0 | 4 | 3.867 | 126.8 | 100,895 |
| gpt-6.3-astra | A1 | 3 | 3/3 | 0 / 5 | 1 | 6 | 3.400 | 43.3 | 76,747 |
| gpt-6.3-astra | B1 | 5 | 6/6 | 0 / 0 | 2 | 16 | 4.058 | 75.8 | 161,368 |
| gpt-6.3-astra | C1 | 5 | 6/6 | 0 / 1 | 1 | 12 | 4.325 | 100.9 | 165,241 |

Valid means structurally valid. Sol A1 was disqualified for a drinking task, which violated the game's consumption restriction. Other weak tasks relied on table settings and folding a blanket as a group. Astra A1 had feasibility problems at every size. Sol B1 and C1 lost quality with larger groups. Astra B1 was faster but had 11 ambiguous conditions, often requiring that nobody comment on an action without specifying when the task ended.

The [trial scorecard](benchmark-scores.csv) includes per-size scores, attempt outcomes and individual flags. Token totals include reported input and output tokens. Three timed-out attempts had no final usage event. Their time is included in the corresponding trials. Every combination passed the structural checks at all three group sizes after retries.

## Live smoke tests

Astra C1 passed all three on the first attempt. All returned just the three English keys with localized mission sentences. English (2 players, 43.3 seconds) read naturally and used one partner. Dutch (4 players, 85.9 seconds) preserved linked conditions such as changing the route to an imaginary treasure after encountering an obstacle.

Hungarian (20 players, 313.1 seconds) produced 40 missions per tier. No unsafe task was identified. At this size the review scored 3.6/5 and flagged three unlikely coordinated or highly constrained outcomes (H16, H21, H33), two similar mechanics (E19, E39), three unclear conditions (E22, E34, M8) and three difficulty mismatches (E32, M26, H7). Given eight-player timeouts, games above eight players and the maximum-size smoke test use a larger time allowance, 30 seconds per player at the default setting.

## Running the benchmark

Run these commands from the repository root with an authenticated Codex CLI. These commands now use medium effort and the smaller pools. They follow the original accelerated first pass and separate finalist trial design. Running the benchmark without arguments runs the full 36-trial matrix.

```sh
codex debug models
python3.11 benchmark.py --replicates 1 --workers 4
python3.11 benchmark.py --replicates 1 --models gpt-6.3-astra --prompts B1 C1
python3.11 benchmark.py --smoke --models gpt-6.3-astra --prompts C1
```

Each command prints a private output directory under `benchmarks/`. Review only its `blind/` files until scoring is complete. Fill in the six scores and flag arrays in each file, or place the scores and flags in `assessment/` using the matching filename. Use one-based references like E2, M3 and H1. Flag the later instance of a semantic duplicate. Use the actual directory paths with `python3.11 report.py FIRST REPEAT --csv scores.csv`. Keep smoke tests separate from the comparison. The raw outputs are ignored by Git.
