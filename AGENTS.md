# AGENTS.md - python-slack-hooks

## Project Overview

Python Slack Hooks (`slack_cli_hooks`) -- the Slack CLI hooks for Bolt for Python apps. It implements the contract between the [Slack CLI](https://docs.slack.dev/tools/slack-cli/) and a Bolt for Python project.

- **How it runs:** The CLI spawns each hook as its own process (`python -m slack_cli_hooks.hooks.<hook>`) and reads the hook's response from `stdout`. The exit code signals success (`0`) or failure. The contract is documented in the [hooks reference](https://docs.slack.dev/tools/slack-cli/reference/hooks/).
- **Runtime dependencies:** `slack_bolt` and `packaging`, listed in `requirements.txt` and read into the package metadata through `[tool.setuptools.dynamic]` in `pyproject.toml`.
- **Python Version:** Requires Python 3.9+ as defined in `pyproject.toml`, so code uses `typing.Optional`, `List` and `Dict` rather than `X | Y` unions or `match`.

- **Repository**: <https://github.com/slackapi/python-slack-hooks>
- **PyPI**: <https://pypi.org/project/slack-cli-hooks/>
- **Current version**: defined in `slack_cli_hooks/version.py` (referenced by `pyproject.toml` via `[tool.setuptools.dynamic]`); the private `package.json` holds the same version for Changesets

## Environment Setup

A python virtual environment (`venv`) should be activated before running any commands. You can verify the venv is active by checking `echo $VIRTUAL_ENV`. If tools like `ruff`, `mypy` or `pytest` are not found, ask the user to activate the venv.

```bash
# Create a venv (first time only)
python -m venv .venv

# Activate
source .venv/bin/activate

# Install the package (editable) with the testing and dev tool dependencies
./scripts/install.sh
```

## Common Commands

### Pre-submission Checklist

Before considering any work complete, you MUST run these commands in order and confirm they all pass:

```bash
./scripts/format.sh --no-install     # 1. Format
./scripts/lint.sh --no-install       # 2. Lint
./scripts/run_tests.sh <relevant>    # 3. Run relevant tests (see Testing below)
./scripts/run_mypy.sh --no-install   # 4. Type check
```

To run everything at once (installs deps + formats + lints + tests + typechecks), as the pull request template asks:

```bash
./scripts/install_and_run_tests.sh
```

### Testing

Always use the project scripts instead of calling `pytest` directly. `run_tests.sh` runs `format.sh --no-install` first, so it can rewrite files.

```bash
# Run all tests
./scripts/run_tests.sh

# Run a single test file
./scripts/run_tests.sh tests/slack_cli_hooks/hooks/test_get_hooks.py

# Run a single test function
./scripts/run_tests.sh tests/scenario_test/test_get_hooks.py::TestGetHooks::test_start
```

### Formatting, Linting, Type Checking

```bash
# Format -- Ruff formatter (+ lint autofix), configured in pyproject.toml
./scripts/format.sh --no-install

# Lint -- Ruff linter and format check, configured in pyproject.toml
./scripts/lint.sh --no-install

# Type check -- mypy on slack_cli_hooks/, configured in pyproject.toml
./scripts/run_mypy.sh --no-install
```

Without `--no-install`, `format.sh` and `lint.sh` reinstall `requirements/dev-tools.txt`, and `run_mypy.sh` runs `install.sh`.

### Building

```bash
# Build the sdist and wheel into dist/ and check them with twine
./scripts/build_pypi_package.sh
```

## Critical Conventions

### Stdout Is the Response

The CLI reads a hook's `stdout` as its response, so hook code never calls `print()` directly. Each hook that responds builds a `Protocol` from its arguments and writes through it:

- `PROTOCOL.respond(data)` writes the response.
- `PROTOCOL.debug()`, `info()`, `warning()` and `error()` write diagnostics.

`build_protocol(argv)` in `slack_cli_hooks/protocol/__init__.py` reads the `--protocol` and `--boundary` flags the CLI passes:

- `MessageBoundaryProtocol` (`message-boundaries`) wraps the response in the boundary string and sends diagnostics to `logging`.
- `DefaultProtocol` (`default`) prints the response as is and drops diagnostics, since anything else on `stdout` would corrupt the response.

`get_hooks.py` advertises both in `config["protocol-version"]`, in order of preference. The CLI always runs `get-hooks` itself with the default protocol, so its output is bare JSON.

`start` is the exception: it runs the app with `runpy` and never responds, so the app's own output streams straight to the developer's terminal. Don't route it through the protocol.

### Hook Commands Use the Running Interpreter

Every command in `hooks_payload` starts with `EXEC`, the quoted `sys.executable`, so the CLI runs hooks with the same Python (and venv) that answered `get-hooks`. The quotes keep paths with spaces working. On Windows the CLI runs hooks with PowerShell, which needs its `&` call operator to run a quoted path, so `EXEC` starts with `& ` there. An apostrophe in the path is escaped for the shell that runs the hook: doubled inside PowerShell's single quotes (`_quote_for_powershell` doubles the curly single quotes too, which PowerShell also reads as quotes), and closed, escaped and reopened (`'\''`) for `sh`. When `sys.executable` is empty, `EXEC` falls back to `python`. New hook commands use the same prefix.

### Runtime Dependencies Ship to Every App

`requirements.txt` is the package's dependency list, so every line in it is installed into each Bolt app that uses these hooks. Comments in that file must be full-line only. Testing, dev tool and build dependencies go in `requirements/testing.txt`, `requirements/dev-tools.txt` and `requirements/build.txt`.

Before adding, bumping, pinning, or reviewing any dependency in `requirements.txt` or `requirements/*.txt` -- whether a Dependabot PR or a manual edit -- follow the `managing-dependencies` skill in `.claude/skills/`. It defines the `python_version` marker conventions that keep one set of pins working across the full Python matrix.

## Architecture

### Module Layout

```text
slack_cli_hooks/
    hooks/        # one module per hook, each runnable with python -m
    protocol/     # Protocol (abstract), DefaultProtocol, MessageBoundaryProtocol, build_protocol()
    error/        # CliError, PypiError
    version.py    # __version__
```

### Hooks

| Hook | Module | What it does |
| --- | --- | --- |
| `get-hooks` | `get_hooks.py` | Responds with `hooks_payload`: the other hooks' commands, the `config` (protocol versions, `sdk-managed-connection-enabled`, and the `watch` paths for `.py` files and `manifest.json`) and `runtime: python`. |
| `get-manifest` | `get_manifest.py` | Walks the working directory for the first `manifest.json`, skipping dot and underscore directories and `EXCLUDED_DIRECTORIES`, and responds with its contents. |
| `start` | `start.py` | Runs the app's entrypoint with `runpy`: `app.py`, or the file named by `SLACK_APP_PATH`. |
| `check-update` | `check_update.py` | Compares the installed `slack_cli_hooks`, `slack_bolt` and `slack_sdk` versions with the latest on PyPI, and marks a major version jump as `breaking`. |
| `doctor` | `doctor.py` | Responds with the Python version, implementation and compiler. |

The [hooks reference](https://docs.slack.dev/tools/slack-cli/reference/hooks/) lists which CLI commands run each hook. A project declares `get-hooks` in its `.slack/hooks.json`, and can override any other hook there: the CLI uses the project's command instead of the one from `get-hooks`.

## Key Development Patterns

### Adding a Hook

The CLI only runs the hooks it defines (`build`, `check-update`, `deploy`, `doctor`, `get-hooks`, `get-manifest`, `get-trigger`, `install-update` and `start`) and drops any other name from `get-hooks`. A new hook has to be one of these, or be added to the Slack CLI first.

1. Create `slack_cli_hooks/hooks/<name>.py`. Declare `PROTOCOL: Protocol` at module level, and in its `if __name__ == "__main__":` block set `PROTOCOL = build_protocol(argv=sys.argv)` and respond with `PROTOCOL.respond(...)`. `doctor.py` is the smallest hook to follow.
2. Register it in `hooks_payload["hooks"]` in `slack_cli_hooks/hooks/get_hooks.py` as `"<hook-name>": f"{EXEC} -m slack_cli_hooks.hooks.<name>"`. Hook names are kebab-case and module names are snake_case.
3. Add unit tests in `tests/slack_cli_hooks/hooks/test_<name>.py`, and assert the new command in `tests/slack_cli_hooks/hooks/test_get_hooks.py`.
4. If the hook reads files or the environment, add a scenario test in `tests/scenario_test/test_<name>.py`, like the ones for `get-manifest` and `start`.
5. Add the hook to the "Supported Hooks" table in `README.md`.
6. Add a changeset (see Versioning & Releases below) with `"python-slack-hooks": minor`.

### Adding a Protocol

1. Subclass `Protocol` in `slack_cli_hooks/protocol/` with a `name` and the `debug`, `info`, `warning`, `error` and `respond` methods.
2. Export it from `slack_cli_hooks/protocol/__init__.py` and return it from `build_protocol()` for its `--protocol` value.
3. List its `name` in `config["protocol-version"]` in `get_hooks.py`.

## Test Organization and CI

### Directory Structure

- `tests/slack_cli_hooks/` -- Unit tests mirroring the package (`hooks/test_<hook>.py`, `protocol/test_*.py`)
- `tests/scenario_test/` -- Tests that run hooks the way the CLI does, most with `runpy.run_path(<hook>.__file__, run_name="__main__")` under a patched `sys.argv`, reading the output with `capsys`
- `tests/scenario_test/test_app/` and `tests/scenario_test/test_app_no_manifest/` -- Fixture projects for `start` and `get-manifest`
- `tests/mock_web_api_server.py` and `tests/mock_socket_mode_server.py` -- Mock Slack servers the `start` scenario tests connect a Bolt app to
- `tests/mock_protocol.py` -- `MockProtocol` for unit tests
- `tests/utils.py` -- `build_fake_pypi_urlopen()` and `build_fake_dependency()` for `check-update`, and helpers that clear and restore `os.environ`

Tests never call PyPI or Slack: patch `urllib.request.urlopen` with `build_fake_pypi_urlopen()` and use the mock servers with dummy tokens.

`PROTOCOL` is only assigned under `__main__`, so a test that calls a hook's functions sets it first (`check_update.PROTOCOL = MockProtocol()`). The scenario tests `chdir` into repo-relative paths and the mock servers bind fixed ports (8888 and 3012), so run tests from the repository root, one run at a time.

### CI Pipeline

GitHub Actions (`.github/workflows/ci-build.yml`) runs on every push to `main`, every PR and a daily schedule:

- **Lint** -- `./scripts/lint.sh` on the latest supported Python (`LATEST_SUPPORTED_PY`)
- **Typecheck** -- `./scripts/run_mypy.sh` on the latest supported Python
- **Unit tests** -- `pytest` across Python 3.9--3.15 and PyPy 3.10
- **Code coverage** -- uploaded to Codecov, followed by the Slack Health Score check

## Versioning & Releases

- **Changesets**: A pull request with a change that affects developers adds a `.changeset/<name>.md` file with `"python-slack-hooks": patch|minor|major` frontmatter and one release-notes sentence, written with `npm ci` and then `npx changeset add`, or by hand. Docs, tests and CI changes usually don't need one. See `.github/maintainers_guide.md` "Updating changesets".
- Each push to `main` with changesets opens or updates a draft release pull request, `chore: release python-slack-hooks vX.Y.Z`, whose commit comes from `scripts/changeset_version.sh` (`changeset version`, the lockfile sync and `slack_cli_hooks/version.py`). Merging it runs the [release workflow](.github/workflows/pypi-release.yml), which publishes to PyPI once the `pypi` deployment is approved, then tags `vX.Y.Z`, creates the GitHub Release and posts the release announcement; the maintainer will take care of this, so don't bump the version in a feature PR. Running that workflow by hand on a branch publishes to TestPyPI, or to PyPI for a development release. See `.github/maintainers_guide.md` "Releasing".

## PR and Commit Guidelines

- PRs target the `main` branch
- You MUST run `./scripts/install_and_run_tests.sh` before submitting
- PR template (`.github/PULL_REQUEST_TEMPLATE.md`) requires: Summary, Testing steps, Special notes, and the Requirements checkboxes (contributing guidelines, code of conduct, Salesforce CLA, `./scripts/install_and_run_tests.sh`)
- Commits should be atomic with descriptive messages. Reference related issue numbers.
