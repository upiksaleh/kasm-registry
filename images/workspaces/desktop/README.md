# Ubuntu Noble Desktop

These XFCE desktops run on Ubuntu Noble for Kasm Workspaces 1.19.
They inherit XFCE Terminal, Git, SSH and curl from the
[Ubuntu Noble Core](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/core/ubuntu-noble).

| Docker Hub repository | Shell configuration |
| --- | --- |
| `codeupid/kasm-ubuntu-noble-desktop-zsh` | Zsh with Ubuntu defaults |
| `codeupid/kasm-ubuntu-noble-desktop-zsh-omz` | Zsh and Oh My Zsh with the Git plugin |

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

## Build from source

Use the [build and test commands](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#build-docker-images).
Bake uses the local core by default. Publishing jobs use a tested core pinned by digest. To build directly against
an existing parent, run this from the repository root.

```sh
docker build -f images/workspaces/desktop/Dockerfile \
  --build-arg BASE_IMAGE=codeupid/kasm-core-ubuntu-noble:local \
  --build-arg VARIANT=zsh-omz \
  -t codeupid/kasm-ubuntu-noble-desktop-zsh-omz:local images
```

## Oh My Zsh builds

For development and daily builds, CI resolves `master` once per workflow when
an image with `prompts/oh-my-zsh` is selected. Weekly reuses the tested daily image.
The setup script verifies its download against the CI checksum. This checks
that the two downloads match. CI trusts the current upstream commit.

Stable builds use the [checked-in commit and digest](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/features/prompts/oh-my-zsh/version.txt)
from the released recipe revision. Local builds use the copy in the checkout.
To match a daily build, copy the revision and checksum from the job summary
into the generic `FEATURE_VERSIONS` JSON argument. Use a single space
between the two hex values.

```sh
FEATURE_VERSIONS='{"prompts/oh-my-zsh":"<commit> <sha256>"}' \
  VARIANT=zsh-omz docker buildx bake -f images/docker-bake.hcl --load workspace
```

For direct Docker builds, pass the same JSON as `--build-arg FEATURE_VERSIONS`.
The old feature-specific build arguments have been retired. Runtime
`CODEUP_OMZ_THEME` is unchanged.

## Configure Kasm

The two Zsh variants start with the Linux account `kasm-user`. Desktop
uses `CODEUP_SHELL=auto`. At startup the initializer selects Zsh if installed,
then Fish, then Bash. Set `CODEUP_SHELL` to
`bash`, `zsh` or `fish` to request a specific installed shell. An unavailable
explicit choice stops startup.
The following Docker Run Config Override selects a bundled Oh My Zsh theme
on the `zsh-omz` image. The initializer [needs root](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/core/ubuntu-noble/README.md#configure-a-session). The theme also applies when you start Zsh manually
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
[launch form](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/core/ubuntu-noble/README.md#launch-form).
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

### Optional source and test files

Place a `source.json` beside `setup.sh` for a feature that tracks a GitHub
branch. For example, the [Oh My Zsh source](https://github.com/upiksaleh/kasm-registry/blob/1.1/images/features/prompts/oh-my-zsh/source.json)
uses this format.

```json
{
  "type": "github-archive",
  "repository": "ohmyzsh/ohmyzsh",
  "ref": "master"
}
```

The planner resolves the branch and computes the archive checksum once.
The resolver writes `<commit> <sha256>` to a temporary `version.txt` in the
selected feature directory during the build. Commit a fallback file for
local builds. The installer must check the archive against that checksum.
Simple package installers only need `setup.sh`.

Add a Bash `test.sh` beside the installer to check a feature. The runner
sources each selected test in a subshell in dependency order. Its `profile`
helper runs the supplied checks in a fresh, network-isolated container as
the desktop user after account and profile setup. Use the `image` variable
for additional container scenarios. For example, a tool test can run

```bash
profile <<'CHECK'
helm version --short
CHECK
```

Run `./images/test-features.sh desktop ubuntu-noble zsh-omz` from the
repository root. An optional fourth argument selects an existing image tag.
