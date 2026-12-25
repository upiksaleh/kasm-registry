# Ubuntu Noble Desktop

These XFCE desktops run on Ubuntu Noble for Kasm Workspaces 1.19.
They inherit XFCE Terminal, Git, SSH and curl from the
[Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/core/ubuntu-noble).

| Docker Hub repository | Shell configuration |
| --- | --- |
| `codeupid/kasm-ubuntu-noble-desktop-zsh` | Zsh with Ubuntu defaults |
| `codeupid/kasm-ubuntu-noble-desktop-zsh-omz` | Zsh and Oh My Zsh with the Git plugin |
| `codeupid/kasm-ubuntu-noble-desktop-docker` | The same, with rootless Docker, Compose and Buildx |

## Try a published image

Set a unique `VNC_PW` in your shell. The example uses Oh My Zsh. For plain
Zsh, use the first repository in the table. Replace `:1.19.0-rolling-weekly`
with `:local` for a local build. See the [release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels)
for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-ubuntu-noble-desktop-zsh-omz:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/), sign in as `kasm_user` with that
password and press **Ctrl+Alt+T** in a new profile to open a terminal.

## Docker

`codeupid/kasm-ubuntu-noble-desktop-docker` runs containers inside the session, without root and without `sudo`. It needs
`SYS_ADMIN`, `apparmor=unconfined`, `/dev/fuse` and `/dev/net/tun`, which weaken the isolation from the server. Read
[the Docker guide](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/docker/README.md) before you offer it to users.
Without these permissions, the desktop still opens and a notification says why Docker is not running.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  --cap-add SYS_ADMIN --security-opt apparmor=unconfined --device /dev/fuse --device /dev/net/tun \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-ubuntu-noble-desktop-docker:1.19.0-rolling-weekly
```

## Build from source

Use the [build and test commands](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#build-docker-images).
Bake uses the local core by default. Publishing jobs use a tested core pinned by digest. To build directly against
an existing parent, run this from the repository root.

```sh
docker build -f images/workspaces/desktop/Dockerfile \
  --build-arg BASE_IMAGE=codeupid/kasm-core-ubuntu-noble:local \
  --build-context features=features \
  --build-arg VARIANT=zsh-omz \
  -t codeupid/kasm-ubuntu-noble-desktop-zsh-omz:local images
```

## Oh My Zsh builds

For development and daily builds, CI resolves `master` once per workflow when
an image with the `oh-my-zsh` feature is selected. Weekly reuses the tested daily image.
The install script verifies its download against the CI checksum. This checks
that the two downloads match. CI trusts the current upstream commit.

Stable builds use the [checked-in commit and digest](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/oh-my-zsh/feature.json)
from the released recipe revision. Local builds use the copy in the checkout.
To match a daily build, copy the revision and checksum from the job summary
into the generic `FEATURE_VERSIONS` JSON argument. Use a single space
between the two hex values.

```sh
FEATURE_VERSIONS='{"oh-my-zsh":"<commit> <sha256>"}' \
  VARIANT=zsh-omz docker buildx bake -f images/docker-bake.hcl --load workspace
```

For direct Docker builds, pass the same JSON as `--build-arg FEATURE_VERSIONS`.
The old feature-specific build arguments have been retired. Runtime
`CODEUP_OMZ_THEME` is unchanged.

## Configure Kasm

The variants start with the Linux account `kasm-user`. Desktop
uses `CODEUP_SHELL=auto`. At startup the initializer selects the first shell in the
variant's feature list, or Bash without one. Set `CODEUP_SHELL` to
`bash`, `zsh` or `fish` to request a specific installed shell. An unavailable
explicit choice stops startup.
The following Docker Run Config Override selects a bundled Oh My Zsh theme
on the `zsh-omz` and `docker` images. The initializer [needs root](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/core/ubuntu-noble/README.md#configure-a-session). The theme also applies when you start Zsh manually
from Bash. The plain variant ignores `CODEUP_OMZ_THEME`.

```json
{
  "user": "root",
  "environment": {
    "CODEUP_OMZ_THEME": "agnoster"
  }
}
```

Registry installations can also ask users for the shell and theme in a
[launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/core/ubuntu-noble/README.md#launch-form),
or offer [tools such as kubectl, Terraform and Tailscale](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/core/ubuntu-noble/README.md#tools-for-a-session) for a session.
To bring your own shell configuration, enter a [dotfiles repository](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/core/ubuntu-noble/README.md#dotfiles) there.

On the first interactive Zsh launch, the session user gets a writable copy
of `/opt/codeup-kasm/share/zsh/zshrc` if `~/.zshrc` is missing. Existing files and
symlinks are preserved.

- `zsh` uses Ubuntu's `/etc/zsh/newuser.zshrc.recommended` (wizard option 2).
- `zsh-omz` uses the bundled `templates/zshrc.zsh-template` with the Git plugin.
  It loads the shared installation from `/opt/oh-my-zsh`, defaults to
  `robbyrussell`, honors `CODEUP_OMZ_THEME` and disables in-session updates.
  If the same profile is opened on the plain variant, it falls back to the
  Ubuntu defaults and continues running your custom settings below the
  framework initialization block.

When moving an existing plain profile to OMZ, review and merge
`/opt/codeup-kasm/share/zsh/zshrc` into `~/.zshrc` to enable the framework.
Do the same for older OMZ profiles whose first line contains an early
`return` when the framework is missing. Keep your personal settings below
the new `fi`.

## Add a variant

In the [Desktop recipe](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/workspaces/desktop),
create `variants/<core>/<variant>.txt` for a core under `images/core/`.
Keep features shared by every variant in `features.txt`, which starts empty.
Both lists take one name from [`features/`](https://github.com/upiksaleh/kasm-registry/tree/1.1/features) per line.
Blank lines and `#` comments are allowed. A variant with only `fish`
starts Fish. The core already provides a Bash desktop.

For example, a new `variants/ubuntu-noble/zsh-fish.txt` could contain

```text
zsh
fish
```

Build with `VARIANT=zsh-fish`. This example starts Zsh by default, because it comes first.
Set `CODEUP_SHELL=fish` in Kasm to launch Fish instead.
Keep credentials and cluster configuration out of the image.

To install something new, [add a feature](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/README.md#add-a-feature).
