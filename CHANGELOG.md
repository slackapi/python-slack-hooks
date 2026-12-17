# python-slack-hooks

## 0.4.1

### Patch Changes

- d7f9424: `slack_cli_hooks` hooks now run when the path to the project's Python has an apostrophe, like `/home/o'brien/app/.venv/bin/python`.
- 3640dcb: `slack_cli_hooks` hooks now run on Windows, where the Slack CLI runs hook commands with PowerShell.

## 0.4.0

### Minor Changes

- 6f25f03: `slack_cli_hooks` now requires `slack_bolt` 1.29.0 or later.

### Patch Changes

- 1d1135a: `slack_cli_hooks` now supports Python 3.15.
