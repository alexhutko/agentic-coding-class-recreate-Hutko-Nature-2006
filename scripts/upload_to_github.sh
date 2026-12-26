#!/bin/bash
# Send the files of this repository to GitHub.
#
#   bash scripts/upload_to_github.sh "what changed"
#
# Uses the git settings of this folder. For another account: make an empty repository on GitHub, then
#   git remote set-url origin git@github.com:NAME/REPOSITORY.git
# Stops before sending when a file looks like a password, a key or a login, and in any folder that is not on the
# branch "main": working branches hold drafts and panels copied from the paper, which must not become public.
set -eu
cd "$(dirname "$0")/.."
if [ "$(git branch --show-current)" != main ]; then
    echo "This folder is on the branch \"$(git branch --show-current)\", not on \"main\". Nothing was sent."; exit 1
fi
git add -A
if git diff --cached --name-only | grep -i -E '(\.env|credentials|\.pem|id_rsa|id_ed25519|\.key)$'; then
    echo "These files look private. Nothing was sent."; exit 1
fi
if git diff --cached -U0 | grep -E '^\+.*(BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|password *= *[^. ]{6,})'; then
    echo "The lines above look like a key or a password. Nothing was sent."; exit 1
fi
git diff --cached --quiet || git commit -q -m "${1:-Update}"
git pull -q --rebase origin main
git push origin HEAD:main
echo "Sent to $(git remote get-url origin)"
