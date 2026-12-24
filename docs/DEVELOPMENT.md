# Development

## Repository Setup

Use Git to clone the repository. Project documentation uses Markdown. Choose the application stack and define build and test commands after the first version is specified.

## Development Standards

Use the workflow in [AGENTS.md](../AGENTS.md) to move approved backlog items into active development. Record scope changes, technical decisions, and validation in the active change request. Keep credentials and secrets out of the public repository.

## Testing and Validation

Run `git diff --check` and `git diff --cached --check` to check unstaged and staged changes for whitespace errors. Check that new or changed documentation links resolve.

## Deployment and Release

`main` is the default branch. For product changes, develop on a branch and integrate via a pull request after release acceptance under [AGENTS.md](../AGENTS.md). Record the applicable checks and their results before integration.

Define the versioning, build, deployment, verification, and rollback procedures when the application stack and release target are known. After a product release is verified, record its tag or commit in the released change request and integrate the closeout changes through a pull request.
