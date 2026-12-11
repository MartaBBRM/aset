# Contributing

Thank you for helping. Bug reports, questions and pull requests are all welcome.

## Before you start

- **Bugs:** open an issue with the smallest code that shows the problem, what you
  expected and what happened.
- **New features or API changes:** open an issue first, so we can agree on the shape
  before you spend time on code. The public API is deliberately small.

## Making a change

```sh
uv sync
make install-hooks  # checks on commit, the full gate on push
make gate           # must pass before you open a pull request
```

GitHub Actions runs the same gate on every pull request, and the tests on every supported
Python.

- Read [`AGENTS.md`](AGENTS.md) for the conventions and
  [`CODE_REVIEW.md`](CODE_REVIEW.md) for what a review looks at.
- Write the test first and watch it fail for the right reason; say that reason in the
  pull request.
- One logical change per commit, with a message like `fix: refuse ...` or
  `docs: explain ...`: a type, then what the change does, in the imperative.
- Add a line to [`CHANGELOG.md`](CHANGELOG.md) under `Unreleased` for anything a user
  would notice.

## Releasing (maintainers)

1. In a pull request: set `__version__` in `src/aset/__init__.py`, move the
   `Unreleased` entries in `CHANGELOG.md` under the new version and date, and update
   `version` and `date-released` in `CITATION.cff`.
2. After the merge, tag that commit on `main` and push the tag:
   `git tag -a vX.Y.Z -m "aset X.Y.Z"` and `git push origin vX.Y.Z`.
3. The Release workflow runs the gate, builds and checks that the tag matches the version.
   Publishing then waits for a maintainer to approve it in the `pypi` environment, and
   goes to PyPI through Trusted Publishing with signed attestations: no token is stored
   anywhere.
4. Create the GitHub release for the tag.
5. Start the next version: in a pull request, set `__version__` to the next minor
   version with `.dev0`, e.g. `0.2.0.dev0`, so a build from `main` never passes for the
   published release.

## License

By contributing, you agree that your contribution is licensed under the
[MIT License](LICENSE), like the rest of the project.
