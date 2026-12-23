# CodeUP Ubuntu Noble Desktop

Both desktops run XFCE and Zsh on Ubuntu Noble for Kasm Workspaces 1.19.
They inherit XFCE Terminal, Git, SSH and curl from the
[CodeUP core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/core/ubuntu-noble).

| Docker Hub repository | Shell configuration |
| --- | --- |
| `codeupid/kasm-ubuntu-noble-desktop-zsh` | Zsh with Ubuntu defaults |
| `codeupid/kasm-ubuntu-noble-desktop-zsh-omz` | Zsh and Oh My Zsh with the Git plugin |

## Try a published image

Set a unique `VNC_PW` in your shell. The example uses Oh My Zsh. For plain
Zsh, use the first repository in the table. Replace `:latest` with `:local`
for a local build. Pin a tested image digest for repeatable deployments.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-ubuntu-noble-desktop-zsh-omz:latest
```

Open [KasmVNC](https://127.0.0.1:6901/), sign in as `kasm_user` with that
password and press **Ctrl+Alt+T** in a new profile to open a terminal.

## Build from source

Use the [build and test commands](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#build-docker-images).
Bake builds both recipes from the local checkout. To build directly against
an existing parent, run this from the repository root.

```sh
docker build -f images/workspaces/desktop/Dockerfile \
  --build-arg BASE_IMAGE=codeupid/kasm-core-ubuntu-noble:local \
  --build-arg VARIANT=zsh-omz \
  -t codeupid/kasm-ubuntu-noble-desktop-zsh-omz:local images
```

## Oh My Zsh builds

CI resolves `master` to a full commit ID for selected images that include
`prompts/oh-my-zsh`, including indirect dependencies. It hashes the archive
and updates [version.txt](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/features/prompts/oh-my-zsh/version.txt)
in the job's checkout. The setup script verifies its download against that
digest. This checks that the two downloads match. CI trusts the current
upstream commit.

Local builds use the checked-in commit and digest by default.
To reproduce the OMZ selection from a CI run, set both `OMZ_REVISION` and
`OMZ_SHA256` from the build log in the Bake environment, or pass them as
`--build-arg` values to `docker build`.

## Configure Kasm

Both variants keep the Linux account `kasm-user` and start Zsh. Desktop
uses `CODEUP_SHELL=auto`. At startup the initializer selects Zsh if installed,
then Fish, then Bash. Set `CODEUP_SHELL` to
`bash`, `zsh` or `fish` to request a specific installed shell. An unavailable
explicit choice stops startup.
The following Docker Run Config Override selects a bundled Oh My Zsh theme
on the `zsh-omz` image. The theme also applies when you start Zsh manually
from Bash. The plain variant ignores `CODEUP_OMZ_THEME`.

```json
{
  "environment": {
    "CODEUP_OMZ_THEME": "agnoster"
  }
}
```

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
Both lists accept any feature category, one `category/name` per line.
Blank lines and `#` comments are allowed. A variant with only `shells/fish`
starts Fish. The core already provides a Bash desktop.

For example, a new `variants/ubuntu-noble/zsh-fish.txt` could contain

```text
shells/zsh
shells/fish
```

Build with `VARIANT=zsh-fish`. This example starts Zsh by default.
Set `CODEUP_SHELL=fish` in Kasm to launch Fish instead.
Keep credentials and cluster configuration out of the image.

## Add a feature

Create `images/features/<category>/<name>/setup.sh`. The build runs each
script in a separate Bash process as root. A feature can install software,
configure existing software or copy assets from a sibling `files/` folder.
Read assets relative to the script directory. Use APT only on compatible
distributions. Leave session-specific configuration to the runtime.

Declare prerequisites in a leading comment before any shell commands.
The [Oh My Zsh script](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/features/prompts/oh-my-zsh/setup.sh) starts with

```bash
#!/bin/bash
# deps: shells/zsh
set -eu
```

Separate multiple dependencies with spaces. The [resolver](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/resolve_features.py)
reads the header without executing the script. It visits the shared list
first, then the variant, running each prerequisite before its dependents.
Repeated dependencies run once. Explicit duplicate entries, missing scripts,
invalid names and dependency cycles fail validation.

Docker mounts only the selected feature directories for each setup layer.
The scripts and build inputs stay out of the final image. Preview the order
from the repository root with `python3 images/resolve_features.py desktop ubuntu-noble zsh-omz`.
