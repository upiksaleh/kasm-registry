# KasmOS Core

`codeupid/kasm-core-kasmos` is [Kasm's KasmOS core](https://hub.docker.com/r/kasmweb/core-kasmos) for Kasm Workspaces 1.19 with
the CodeUP account settings and launch form. KasmOS is Debian 12 with the KDE Plasma desktop in Kasm's own theme. In the registry
it appears as **KasmOS Minimal**.

It has a terminal, a file manager, a text editor, a document viewer and a media player. **It has no browser and no office
programs.** Their icons in the panel only say that the program is not installed. The
[KasmOS Desktop](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-kasmos-desktop) has them.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.19.0-rolling-weekly` with `:local`. See the
[release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels) for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-core-kasmos:1.19.0-rolling-weekly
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

- It is Plasma 5.27 in its X11 session, because KasmVNC is an X11 server. [Ubuntu 26 KDE](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/ubuntu-resolute-kde) has a newer Plasma.
- Notifications appear in the top left corner. Two at the same moment cover each other.
- Zsh, Fish and Docker are not prepared for Debian 12 yet.
