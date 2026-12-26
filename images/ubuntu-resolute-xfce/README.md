# Ubuntu Resolute with XFCE

`codeupid/ubuntu-resolute-xfce` is Ubuntu 26.04 with the light XFCE desktop for Kasm Workspaces 1.19. It is the smallest of the
three Ubuntu 26.04 desktops here and looks like the Ubuntu Noble ones.

**This image is experimental.** It is built on Kasm's development image for Ubuntu 26.04, because Kasm has no released one yet.
So it has no stable tag. In the registry it appears as **Ubuntu 26 XFCE**.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace the tag with `:local`.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/ubuntu-resolute-xfce:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/) and sign in as `kasm_user` with that password.

| Tag | Content |
| --- | --- |
| `1.19.0-rolling-weekly`, `latest` | The default in the registry, updated on Sunday |
| `1.19.0-rolling-daily` | The newest tested build |
| `develop` | The last change in the repository |

The tag `1.0.0` from December 2026 gets no more updates. A workspace that uses it needs a new **Docker Image** in Kasm.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entry includes it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form), [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) and
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) work as in the
[Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md). The shell is Bash, unless the user picks Zsh or Oh My Zsh.

## Limits

- There is no browser. Ubuntu offers Firefox and Chromium only as snap packages, and those do not run in a container.
- Fish and Docker are not prepared for Ubuntu 26.04 yet.
