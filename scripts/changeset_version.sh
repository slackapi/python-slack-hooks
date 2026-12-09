#!/bin/bash
set -euo pipefail

npx changeset version
npm install --package-lock-only
version=$(jq -r .version package.json)
sed -i.bak "s/^__version__ = .*/__version__ = \"${version}\"/" slack_cli_hooks/version.py
rm slack_cli_hooks/version.py.bak
