# Ubuntu Noble Desktop

`codeupid/kasm-ubuntu-noble-desktop` is [Kasm's full Ubuntu desktop](https://hub.docker.com/r/kasmweb/ubuntu-noble-desktop)
for Kasm Workspaces 1.19 with the CodeUP account settings and launch form. In the registry it appears as
**Ubuntu 24 Desktop**.

Kasm chooses the programs and their versions. They include Firefox, Google Chrome or Chromium, Thunderbird, ONLYOFFICE, GIMP,
Visual Studio Code, Sublime Text, Slack, Telegram, Signal, Zoom, Remmina, Nextcloud and Ansible. Some of them exist only for amd64.

**It is large**, about 11 GB on the server against 3.4 GB for the
[Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-core-ubuntu-noble). Pull it on each Kasm agent before users
start their first session.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.19.0-rolling-weekly` with `:local`. See the
[release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels) for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=1g -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-ubuntu-noble-desktop:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/) and sign in as `kasm_user` with that password.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entry includes it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form), [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) and
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) work as in the core image. The shell is Bash, unless
the user picks Zsh or Oh My Zsh.

To have a feature in the image from the start, [build an image on this one](https://github.com/upiksaleh/kasm-registry/blob/1.1/docs/images.md#add-an-image).
