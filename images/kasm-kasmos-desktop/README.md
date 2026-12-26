# KasmOS Desktop

`codeupid/kasm-kasmos-desktop` is [Kasm's full KasmOS desktop](https://hub.docker.com/r/kasmweb/kasmos-desktop) for Kasm Workspaces 1.19
with the CodeUP account settings and launch form. KasmOS is Debian 12 with the KDE Plasma desktop in Kasm's own theme. In the
registry it appears as **KasmOS Desktop**.

Kasm chooses the programs and their versions. They include Google Chrome or Chromium, Thunderbird, ONLYOFFICE, Visual Studio Code and
Remmina. Slack and Zoom exist only for amd64, and arm64 has LibreOffice instead of ONLYOFFICE.

**It is large**, about 9.1 GB on the server against 4.2 GB for the
[KasmOS Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-core-kasmos). Pull it on each Kasm agent before users start their first session.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.19.0-rolling-weekly` with `:local`. See the
[release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels) for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=1g -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-kasmos-desktop:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/), sign in as `kasm_user` with that password and press **Ctrl+Alt+T** in a new
profile to open a terminal.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entry includes it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form) and [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) work as in the
[Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-core-ubuntu-noble). The registry entry also offers
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session): cloudflared, Helm, kubectl, NetBird, Tailscale and Terraform.
The shell is Bash.

## Limits

- It is Plasma 5.27 in its X11 session, because KasmVNC is an X11 server.
- Notifications appear in the top left corner. Two at the same moment cover each other.
- Zsh, Fish and Docker are not prepared for Debian 12 yet.
