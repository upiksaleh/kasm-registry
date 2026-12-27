#!/bin/bash
# The app itself comes from OpenAI when a session starts, so these checks use a stand-in for its command.
printf '#!/bin/bash\necho "app $*"\n' > "$work/chatgpt"
chmod 755 "$work/chatgpt"
profile -v "$work/chatgpt:/usr/bin/chatgpt:ro" <<'CHECK'
firefox --version
[[ $(xdg-mime query default x-scheme-handler/https) == firefox.desktop ]]
[[ -x /dockerstartup/custom_startup.sh ]]
if command -v xfce4-panel; then exit 1; fi
# Docker's default filter does not allow the app's own sandbox.
[[ $(chatgpt codex://test) == "app --no-sandbox codex://test" ]]
# An image that has the app downloads nothing.
[[ ! -e /run/codeup-codex ]]
CHECK
profile --security-opt seccomp=unconfined -v "$work/chatgpt:/usr/bin/chatgpt:ro" <<'CHECK'
# A server can still refuse user namespaces with AppArmor.
if unshare --map-root-user --pid --fork true; then [[ $(chatgpt) == "app " ]]; fi
CHECK
# These containers have no network. A download that fails must not stop the desktop.
profile <<'CHECK'
timeout 100 bash -c 'until [[ -e /run/codeup-codex/failed ]]; do sleep 1; done'
CHECK
profile -e DISABLE_CUSTOM_STARTUP=1 <<'CHECK'
[[ ! -e /run/codeup-codex ]]
CHECK
