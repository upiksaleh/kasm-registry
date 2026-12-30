#!/bin/bash
# "go install" puts programs where the PATH of the desktop has them. A choice of the user stays.
[[ -n ${GOBIN:-} ]] || grep -qs '^GOBIN=' "$(go env GOENV)" || go env -w "GOBIN=$HOME/.local/bin"
