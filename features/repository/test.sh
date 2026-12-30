#!/bin/bash
profile <<<'[[ ! -v CODEUP_REPOSITORY && ! -w /opt/codeup-kasm/session/repository/session.sh ]]'

# Startup only checks the address and passes it on.
team=https://example.com/team/app
address=https://git.example.com:8443/~dev/my.app_1.git
form "{\"CODEUP_REPOSITORY\": \"$address\"}" -e CODEUP_FORM_REPOSITORY=true -e EXPECT="$address" <<<'[[ $CODEUP_REPOSITORY == "$EXPECT" ]]'
form "{\"CODEUP_REPOSITORY\": \"$address\"}" -e CODEUP_REPOSITORY="$team" -e EXPECT="$team" <<<'[[ $CODEUP_REPOSITORY == "$EXPECT" ]]'
for address in http://example.com/a file:///etc ext::sh --upload-pack=id https://token@example.com/a 'https://example.com/a b'; do
    form "{\"CODEUP_REPOSITORY\": \"$address\"}" -e CODEUP_FORM_REPOSITORY=true <<<'[[ ! -v CODEUP_REPOSITORY ]]'
done

# Real repositories, from the Git server of the dotfiles tests, inside a container without network access.
profile -v "$folder/tests:/tests:ro" -v "$folder/../dotfiles/tests/git-server.py:/git-server.py:ro" <<<'exec bash /tests/clone.sh'
