# Ubuntu Resolute with KDE Plasma

`codeupid/ubuntu-resolute-kde` is Ubuntu 26.04 with the KDE Plasma desktop of Kubuntu for Kasm Workspaces 1.19. It has Dolphin,
Konsole, Kate, Okular, Gwenview, Ark, Spectacle and System Settings. It needs no additional container permissions.

**This image is experimental.** It is built on Kasm's development image for Ubuntu 26.04, because Kasm has no released one yet.
It has its own version and is rebuilt every Sunday. In the registry it appears as **Ubuntu 26 KDE**.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.0.0` with `:local`.

```sh
docker run --rm --shm-size=1g -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/ubuntu-resolute-kde:1.0.0
```

Open [KasmVNC](https://127.0.0.1:6901/) and sign in as `kasm_user` with that password.

| Tag | Content |
| --- | --- |
| `1.0.0` | The version in the registry, rebuilt every Sunday |
| `latest` | The same as the newest version |
| `develop` | The last change in the repository |

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entry includes it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form), [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) and
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) work as in the
[Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md). The shell is Bash, unless the user picks Zsh or Oh My Zsh.

## Limits

- It is Plasma's X11 session, because KasmVNC is an X11 server. Window effects are off, since they need a graphics card.
- There is no software center. Install packages with `apt` when sudo is on.
- There is no browser. Ubuntu offers Firefox and Chromium only as snap packages, and those do not run in a container.
- Fish and Docker are not prepared for Ubuntu 26.04 yet.
