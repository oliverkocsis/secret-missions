# Development

## Setup and architecture

Use Python 3.11+ and the standard library on macOS, Linux or Windows. Run `python3 main.py` from the repository root. There is no build or package installation step. An authenticated Codex CLI is needed for live generation. See [playing instructions](PLAY.md).

- `main.py` handles terminal input, screen clearing, review and lookup. `ui.py` supplies the five translations.
- `game.py` assigns available IDs with SystemRandom. `storage.py` locks each game for the session and flushes a same-directory temporary file before atomic replacement. Saves are named by creation epoch in milliseconds. Schema 3 stores one mission per tier per player. Schemas 1 and 2 retain their original double-size pools. Version 1 upgrades in memory to version 2 and is written only on a change.
- `config.py` sets the model, reasoning effort, language choices, player limit and timeout. `generator.py` runs ephemeral read-only Codex sessions, passes prompts through stdin and reads the final JSON file. `prompts.py` holds the templates. Generation uses gpt-6.3-astra with C1 and medium effort by default. Replacements use the saved model and current effort.
- `validation.py` checks pool shape, counts, text and normalized uniqueness. `novelty.py` checks replacement wording and common mechanics. Retry duplicate slots while retaining valid replacements until the batch is complete.
- Keep secrets, `games/` and raw `benchmarks/` data out of Git. The [benchmark report](BENCHMARK.md) documents the model comparison and subsequent speed changes.

## Testing and validation

Run the offline suite and whitespace checks from the repository root. Substitute a versioned Python executable if necessary.

```sh
python3 -m unittest discover
python3 main.py --help
git diff --check
git diff --cached --check
```

Verify changed relative documentation links. For generation changes, test the affected prompts with the authenticated CLI and record timings, retry behavior and quality limitations. Confirm terminal clearing on the target terminal before sharing a device. Tests use synthetic data and temporary saves. The pseudo-terminal test runs on POSIX.

## Deployment and release

Follow [AGENTS.md](../AGENTS.md). Develop on a branch and retain the original backlog item and active record through release verification. After acceptance, synchronize documentation, record validation, commit and push the candidate. Integrate through a pull request to `main` after applicable checks pass.

Distribute the Python source as a GitHub release. Tag the verified merge commit as `vMAJOR.MINOR.PATCH`, push that tag and publish release notes. Confirm the remote tag resolves to the intended commit, the GitHub release is published, and the test suite and CLI help run from a clean copy of the tagged source.

After verification, finalize and archive the change request, remove only its original backlog item, and integrate both in a separate closeout pull request. Never edit archived records after closeout.

If publication or verification fails, keep the backlog and active record, document the failure and retry from the accepted commit when possible. For a defective release, use a previous compatible tag and preserve saves separately. Older applications may reject newer save formats. Correct released code through a reviewed follow-up version without moving published tags.
