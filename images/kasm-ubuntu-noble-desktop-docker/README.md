# Ubuntu Noble with Docker

`codeupid/kasm-ubuntu-noble-desktop-docker` is an Ubuntu Noble desktop for Kasm Workspaces 1.19 that runs containers inside the
session, without root and without `sudo`. It has Docker, Compose, Buildx, Zsh and Oh My Zsh.

It needs `SYS_ADMIN`, `apparmor=unconfined`, `/dev/fuse` and `/dev/net/tun`, which weaken the isolation from the server.
**Read [the Docker guide](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/docker/README.md) before you offer it to users.** In the registry it appears as
**Ubuntu Noble (Docker)**, which sets these permissions.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.19.0-rolling-weekly` with `:local`. See the
[release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels) for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  --cap-add SYS_ADMIN --security-opt apparmor=unconfined --device /dev/fuse --device /dev/net/tun \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-ubuntu-noble-desktop-docker:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/), sign in as `kasm_user` with that password and press **Ctrl+Alt+T** in a new
profile to open a terminal.

Without the permissions, the desktop still opens and a notification says why Docker is not running.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entries include it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form), [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) and
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) work as in the core image.

Sudo is the exception. This image leaves it out, whatever `CODEUP_SUDO` says. The shell and theme settings are those of the
[Oh My Zsh image](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-ubuntu-noble-desktop-zsh-omz).
