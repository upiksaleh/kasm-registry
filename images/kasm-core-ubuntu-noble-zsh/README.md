# Ubuntu Noble with Zsh

`codeupid/kasm-core-ubuntu-noble-zsh` is the [Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-core-ubuntu-noble) for Kasm Workspaces
1.19 with Zsh and Ubuntu's recommended shell configuration.

It inherits XFCE Terminal, Git, SSH and curl. In the registry it appears as **Ubuntu 24 Zsh**.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.19.0-rolling-weekly` with `:local`. See the
[release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels) for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-core-ubuntu-noble-zsh:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/), sign in as `kasm_user` with that password and press **Ctrl+Alt+T** in a new
profile to open a terminal.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entries include it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form), [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) and
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) work as in the core image.

`CODEUP_SHELL` defaults to `auto`, which starts Zsh here. Set it to `bash` for Bash. A shell that is not installed stops startup.

## Zsh profile

On the first interactive launch, the session user gets a writable copy of `/opt/codeup-kasm/share/zsh/zshrc` if
`~/.zshrc` is missing. Existing files and symlinks are preserved. It holds Ubuntu's
`/etc/zsh/newuser.zshrc.recommended` (wizard option 2).

In a session where the user picks Oh My Zsh, an unchanged copy is replaced by the one of Oh My Zsh.

A profile from the [Oh My Zsh image](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-core-ubuntu-noble-zsh-omz) also opens here. It falls back to these defaults
and keeps running your own settings below the framework's block.
