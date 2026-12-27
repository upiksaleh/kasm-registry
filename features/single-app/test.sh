#!/bin/bash
# The app itself comes from its maker when a session starts, so these checks use a stand-in for its command.
app=$(docker run --rm --entrypoint bash "$image" -ec '. /opt/codeup-kasm/app.conf; [[ -x /opt/codeup-kasm/bin/$installer ]]; echo "$command"')
printf '#!/bin/bash\necho "app $*"\n' > "$work/app"
chmod 755 "$work/app"
profile -e app="$app" -v "$work/app:/usr/bin/$app:ro" <<'CHECK'
firefox --version
[[ $(xdg-mime query default x-scheme-handler/https) == firefox.desktop ]]
[[ -x /dockerstartup/custom_startup.sh ]]
if command -v xfce4-panel; then exit 1; fi
# Docker's default filter does not allow the app's own sandbox.
[[ $("$app" app://test) == "app --no-sandbox app://test" ]]
# An image that has the app downloads nothing.
[[ ! -e /run/codeup-app ]]
CHECK
profile --security-opt seccomp=unconfined -e app="$app" -v "$work/app:/usr/bin/$app:ro" <<'CHECK'
# A server can still refuse user namespaces with AppArmor.
if unshare --map-root-user --pid --fork true; then [[ $("$app") == "app " ]]; fi
CHECK
# These containers have no network. A download that fails must not stop the desktop.
profile <<'CHECK'
timeout 100 bash -c 'until [[ -e /run/codeup-app/failed ]]; do sleep 1; done'
CHECK
profile -e DISABLE_CUSTOM_STARTUP=1 <<'CHECK'
[[ ! -e /run/codeup-app ]]
CHECK
