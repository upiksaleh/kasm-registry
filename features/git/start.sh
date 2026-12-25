#!/bin/bash
set -eu
# Container-local defaults leave existing profile and repository settings intact.
if [[ -n ${CODEUP_GIT_NAME:-} ]]; then
    git config --system -- user.name "$CODEUP_GIT_NAME"
fi
if [[ -n ${CODEUP_GIT_EMAIL:-} ]]; then
    git config --system -- user.email "$CODEUP_GIT_EMAIL"
fi
