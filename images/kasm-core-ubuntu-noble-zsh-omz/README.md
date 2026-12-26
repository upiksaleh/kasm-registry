# Ubuntu Noble with Oh My Zsh

`codeupid/kasm-core-ubuntu-noble-zsh-omz` is the [Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/kasm-core-ubuntu-noble) for Kasm Workspaces
1.19 with Zsh, Oh My Zsh and the Git plugin.

It inherits XFCE Terminal, Git, SSH and curl. In the registry it appears as **Ubuntu 24 OMZ** and as
**Ubuntu 24 Tools**. Both have the same launch form.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace `:1.19.0-rolling-weekly` with `:local`. See the
[release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels) for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-core-ubuntu-noble-zsh-omz:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/), sign in as `kasm_user` with that password and press **Ctrl+Alt+T** in a new
profile to open a terminal.

## Configure Kasm

[Kasm needs `"user": "root"`](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#configure-a-session) in **Docker Run Config Override**. The CodeUP registry entries include it.
The settings, the [launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#launch-form), [dotfiles](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#dotfiles) and
[tools for a session](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) work as in the core image.

Set the theme for everyone with `CODEUP_OMZ_THEME`. Users can choose their own in the launch form. It also applies when you
start Zsh from Bash.

```json
{
  "user": "root",
  "environment": {
    "CODEUP_OMZ_THEME": "agnoster"
  }
}
```

`CODEUP_SHELL` defaults to `auto`, which starts Zsh here. Set it to `bash` for Bash.

## Zsh profile

On the first interactive launch, the session user gets a writable copy of `/opt/codeup-kasm/share/zsh/zshrc` if
`~/.zshrc` is missing. Existing files and symlinks are preserved. It is the bundled `templates/zshrc.zsh-template` with
the Git plugin. It loads the shared installation from `/opt/oh-my-zsh`, defaults to `robbyrussell`, honors
`CODEUP_OMZ_THEME` and disables in-session updates.

A profile with the unchanged defaults of plain Zsh moves to these on its own. To move one with your own changes, review and merge `/opt/codeup-kasm/share/zsh/zshrc` into `~/.zshrc`.
Do the same for older profiles whose first line contains an early `return` when the framework is missing. Keep your
personal settings below the new `fi`.

## Oh My Zsh version

For development and daily builds, CI resolves `master` once per workflow and passes the commit and checksum to the build.
Weekly reuses the tested daily image. The checksum shows that the two downloads match. CI trusts the current upstream commit.

Stable builds and sessions of [other images that install Oh My Zsh](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/kasm-core-ubuntu-noble/README.md#zsh-and-oh-my-zsh) use the [checked-in commit and digest](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/oh-my-zsh/feature.json)
of the released revision. Local builds use the copy in the checkout. To match a daily build, copy the revision and checksum
from the job summary, with one space between them.

```sh
FEATURE_VERSIONS='{"oh-my-zsh":"<commit> <sha256>"}' \
  python3 -B common/bake.py | docker buildx bake -f - --load kasm-core-ubuntu-noble-zsh-omz
```
