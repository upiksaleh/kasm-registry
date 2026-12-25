#!/bin/bash
profile <<<'if git config --system --get-regexp "^user"; then exit 1; fi'
profile -e CODEUP_GIT_NAME="Dev User" -e CODEUP_GIT_EMAIL=dev@example.com <<'CHECK'
[[ $(git config user.name) == "Dev User" && $(git config user.email) == dev@example.com ]]
git config --global user.name Mine
[[ $(git config user.name) == Mine ]]
CHECK

# An answer is text. It never becomes an option or a command.
form '{"CODEUP_GIT_NAME": "Dév \"$(id)\" User", "CODEUP_GIT_EMAIL": "--unset-all"}' -e CODEUP_GIT_NAME=Admin <<'CHECK'
[[ $(git config --system user.name) == 'Dév "$(id)" User' && $(git config --system user.email) == --unset-all ]]
CHECK
