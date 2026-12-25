#!/bin/bash
profile <<<'[[ ! -v CODEUP_DOTFILES && ! -w /opt/codeup-kasm/session/dotfiles/session.sh ]]'

# Startup only checks the address and passes it on.
team=https://example.com/team/dotfiles
address=https://git.example.com:8443/~dev/dot.files_1.git
form "{\"CODEUP_DOTFILES\": \"$address\"}" -e CODEUP_FORM_DOTFILES=true -e EXPECT="$address" <<<'[[ $CODEUP_DOTFILES == "$EXPECT" ]]'
form "{\"CODEUP_DOTFILES\": \"$address\", \"CODEUP_FORM_DOTFILES\": \"true\"}" <<<'[[ ! -v CODEUP_DOTFILES ]]'
form "{\"CODEUP_DOTFILES\": \"$address\"}" -e CODEUP_DOTFILES="$team" -e EXPECT="$team" <<<'[[ $CODEUP_DOTFILES == "$EXPECT" ]]'
for address in http://example.com/a git://example.com/a ssh://git@example.com/a git@example.com:a/b file:///etc /etc \
    ext::sh --upload-pack=id https://token@example.com/a https://me:token@example.com/a https://example.com \
    'https://example.com/a?token=b' 'https://example.com/a#b' 'https://example.com/$(id)' 'https://example.com/a b'; do
    form "{\"CODEUP_DOTFILES\": \"$address\"}" -e CODEUP_FORM_DOTFILES=true -e CODEUP_DOTFILES="$team" -e EXPECT="$team" \
        <<<'[[ $CODEUP_DOTFILES == "$EXPECT" ]]'
done
# A wrong address in the workspace is left out. The session still starts.
profile -e CODEUP_DOTFILES=http://example.com/a <<<'[[ ! -v CODEUP_DOTFILES ]]'
refuses -e CODEUP_FORM_DOTFILES=yes

# Real repositories, served inside a container without network access.
profile -v "$folder/tests:/tests:ro" -e CODEUP_USERNAME=dev <<<'exec bash /tests/repositories.sh'
