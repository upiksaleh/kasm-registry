#!/bin/bash
# Runs inside a container without network access. Root replaces the installers, then a session picks Oh My Zsh.
# A terminal that opens before the shell is ready must wait for it, and a program must not.
set -eu
session=/opt/codeup-kasm/session
state=/var/lib/codeup-features

if [[ $EUID == 0 ]]; then
    export CODEUP_INSTALL_OH_MY_ZSH=true
    cat > "$session/on_demand/zsh.sh" <<'INSTALL'
set -eu
sleep 2
printf '%s\n' '#!/bin/bash' 'echo "ready $SHELL $(ls /opt/theme)"' > zsh
install -m 0755 zsh /usr/bin/zsh
sleep 2
INSTALL
    echo 'sleep 1; touch /opt/theme' > "$session/on_demand/oh-my-zsh.sh"
    exec /opt/codeup-kasm/bin/codeup-init bash "$0"
fi

terminal() { TERM=xterm timeout 20 script -qec "$SHELL $*" /dev/null; }
[[ $SHELL == /opt/codeup-kasm/shell/zsh && ! -w $SHELL && ! -w $state/shell ]]
/opt/codeup-kasm/bin/session.sh &
[[ $("$SHELL" -c 'echo $SHELL') == /bin/bash ]]
# Zsh is there before Oh My Zsh, but the terminal needs both.
output=$(terminal -i < /dev/null)
[[ $output == *"Installing Zsh for this session"*"ready /usr/bin/zsh /opt/theme"* ]]
wait "$!"
[[ $(cat "$state/message") == "Ready to use: Zsh, Oh My Zsh." && ! -e $state/shell ]]
[[ $(getent passwd 1000) == *:/usr/bin/zsh ]]
[[ $(terminal) == "ready /usr/bin/zsh /opt/theme"* ]]
