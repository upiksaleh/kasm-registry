# Building and publishing images

Ubuntu Noble desktops inherit XFCE from the core and target Kasm 1.19 on Linux amd64 and arm64.
See [account settings](../images/core/ubuntu-noble/README.md#configure-a-session) and
[shell configuration](../images/workspaces/desktop/README.md#configure-kasm) for runtime options.

| Image | Docker Hub repository | Default shell |
| --- | --- | --- |
| Core | `codeupid/kasm-core-ubuntu-noble` | Bash |
| Desktop | `codeupid/kasm-ubuntu-noble-desktop-zsh` | Zsh |
| Desktop with Oh My Zsh | `codeupid/kasm-ubuntu-noble-desktop-zsh-omz` | Zsh |
| Desktop with Docker | `codeupid/kasm-ubuntu-noble-desktop-docker` | Zsh |

## Build and test

Run these commands from the repository root with Docker Buildx, Python 3.9+
and OpenSSL. [Bake](../images/docker-bake.hcl) builds from the local checkout
and tags each image `:local` for the Docker host's architecture.

```sh
docker buildx bake -f images/docker-bake.hcl --load core
./images/core/ubuntu-noble/test.sh
./images/common/smoke-test.sh codeupid/kasm-core-ubuntu-noble:local

for variant in zsh zsh-omz docker; do
  VARIANT="$variant" docker buildx bake -f images/docker-bake.hcl --load workspace
  ./images/workspaces/desktop/test.sh ubuntu-noble "$variant"
  ./images/test-features.sh desktop ubuntu-noble "$variant"
  ./images/common/smoke-test.sh "codeupid/kasm-ubuntu-noble-desktop-$variant:local"
done
```

The [smoke test](../images/common/smoke-test.sh) verifies the desktop user's
identity and capabilities, XFCE startup and authenticated KasmVNC access.
It uses a random password, publishes no host ports and removes its container.

| Bake variable | Default | Purpose |
| --- | --- | --- |
| `CORE` | `ubuntu-noble` | Name under [`images/core/`](../images/core/) |
| `WORKSPACE` | `desktop` | Name under [`images/workspaces/`](../images/workspaces/) |
| `VARIANT` | `zsh` | Variant name, such as `zsh-omz` |
| `KASM_TAG` | `1.19.0` for Noble | Upstream tag, such as `1.19.0-rolling-daily` |
| `CORE_IMAGE` | `target:core` | Local or published parent for a workspace |

To pin a published parent, set
`CORE_IMAGE=docker-image://docker.io/codeupid/kasm-core-ubuntu-noble@sha256:<digest>`.

## Add a variant

Create `images/workspaces/<workspace>/variants/<core>/<variant>.txt` with one
[feature](../features/README.md) per line. A `fish.txt` containing `fish` installs and
tests Fish. Shared features belong in the workspace's `features.txt`.

The [Oh My Zsh variant](../images/workspaces/desktop/variants/ubuntu-noble/zsh-omz.txt)
lists only `oh-my-zsh`. Its [`feature.json`](../features/oh-my-zsh/feature.json)
depends on `zsh`, so Zsh is installed first. Check the order without Docker.

```sh
python3 images/resolve_features.py desktop ubuntu-noble zsh-omz
```

See [adding a feature](../features/README.md#add-a-feature) for install scripts,
versions, session settings and tests. CI discovers variants automatically.
Features for every desktop of a core belong in the core's
[`features.txt`](../images/core/ubuntu-noble/features.txt).
Create `codeupid/kasm-<core>-<workspace>-<variant>` on Docker Hub before publishing.
To list the variant in the registry, copy the closest `workspaces/ubuntu-noble-*` folder and
change its name, description, `image_src`, image and size. The [session form](registry.md#session-settings)
follows from the variant's feature list.

## Docker Hub access

Create the target repositories under `codeupid`. Set these values in GitHub
under **Settings → Secrets and variables → Actions**.

| Setting | Type | Value |
| --- | --- | --- |
| `DOCKERHUB_TOKEN` | Secret | Image publishing token and default token for README sync |
| `DOCKERHUB_USERNAME` | Variable | Token owner's Docker ID. Image builds default to `codeupid` for an organization token |
| `DOCKERHUB_README_TOKEN` | Secret | Optional token override for README sync |
| `DOCKERHUB_README_USERNAME` | Variable | Optional Docker ID override for README sync |

Image publishing needs pull and push access. For [README sync](#docker-hub-descriptions),
the [description action](https://github.com/peter-evans/dockerhub-description/tree/1b9a80c056b620d92cedb9d9b5a223409c68ddfa)
requires a personal token with Read, Write and Delete permissions and a Docker ID
with Admin access to the target repositories. Set the README overrides to use
a separate account or keep the publishing token limited to pull and push.

For private images, configure pull credentials in Kasm.

## Selective builds

[Build Kasm images](../.github/workflows/build-images.yml) checks the files
changed by a push. New branches use the fork point from the default branch.

| Changed input | Affected builds |
| --- | --- |
| Core or its tests | That core and its variants |
| Shared startup or smoke tests | All cores and their variants |
| Workspace files outside `variants/` | Every variant of that workspace |
| Variant manifest | That variant |
| Feature under [`features/`](../features/) | All direct and indirect users. An unused feature selects none |
| Feature with `on_demand` | All cores and their variants. The next nightly check applies its removal |
| `form.json` | None. It only changes the site |
| Feature resolver or test runner | All cores and their variants |
| Standalone image directory | That standalone image |
| Bake file or `images/versions.json` | All images |

The [selector](../.github/scripts/changed_images.py) excludes top-level README and `form.json`
files in core, workspace, common and feature directories. Nested assets count
as build inputs. Standalone images use `images/<name>/Dockerfile`.

At **03:15 Asia/Makassar** daily, the [planner](../.github/scripts/release_images.py)
checks the source, version, recipe and parent digest separately for each platform.
An ARM64 parent change rebuilds only the ARM64 core and its descendants. Missing
platforms are built independently. Package updates alone do not trigger builds.
Development and daily builds resolve each selected GitHub archive once per run.
Stable and local builds use
[checked-in versions](../images/workspaces/desktop/README.md#oh-my-zsh-builds).

## Multi-platform publishing

1. [Native runners](../.github/workflows/build-image-batch.yml) build Linux amd64
   on `ubuntu-24.04` and arm64 on `ubuntu-24.04-arm`, with separate caches.
2. On the default branch, Buildx uploads each manifest **by digest** without
   assigning a tag. The runner pulls that digest for runtime and smoke tests.
   Each workspace uses its tested core for the same architecture. Other branches
   build and test locally on the runner.
3. After testing, each runner records the digest and [uncompressed size](registry.md#image-sizes).
   CI verifies all platforms and publishes one OCI index per tag. Each platform
   descriptor carries `io.codeup.kasm.uncompressed-size-mb`. A reused platform
   keeps its measurement. CI pulls a legacy digest once if its size is missing.
   Failed tests leave existing tags in place.

Check the platforms on a published tag with
`docker buildx imagetools inspect codeupid/kasm-core-ubuntu-noble:1.19.0-rolling-weekly`.

## Release channels

| Tag | Source |
| --- | --- |
| `develop` | Selected development builds using Kasm's weekly parent |
| `1.19.0-rolling-daily` | Tested builds using Kasm's daily parent |
| `1.19.0-rolling-weekly` | Sunday's promotion of the complete tested daily set |
| `latest` | Weekly digest for the default Kasm version |
| `1.19.0-previous` | The preceding weekly digest for each changed repository |
| `1.19.0` | Independent stable build from `kasmweb/core-ubuntu-noble:1.19.0` |

Weekly promotion reuses the tested daily index. The `previous` tag tracks weekly
rollbacks only. Pin a digest from the job summary for a fixed deployment.

### Stable builds

The first scheduled or manual `check` builds each supported version from the
matching official Kasm tag and the current default-branch recipes. For later
checks, CI reads each released Git revision from its image labels. It rebuilds
only missing platforms or those whose parent changed, using the same recipes,
tests and feature pins. A change to the official ARM64 parent leaves AMD64 intact.

Use `release` to publish changed recipes or add new variants to an existing
version. Review the changes first. Both automatic and manual builds must pass
the same tests before the tag moves. A legacy tag promoted from weekly needs
one manual `release` to switch to the official parent.

Stable desktops use the recipe commit's UTC timestamp for the
[Ubuntu package snapshot](https://snapshot.ubuntu.com/) and read archive
revisions and checksums from each feature's `feature.json`. If an old revision
or dependency is unavailable, the build fails. Use weekly for regular updates.

Releases made before features moved to `features/` keep their old folder structure
until the next `release`. The [legacy reader](../.github/scripts/legacy_images.py) handles them.

### Manual runs

Choose **Actions → Build Kasm images → Run workflow** on the default branch.

| Mode | When to use it |
| --- | --- |
| `check` | Check development, daily and stable inputs. Keep existing stable recipes |
| `daily` | Check daily builds for one supported version or all versions |
| `weekly` | Check daily builds and promote the verified set. Use for the first publication |
| `release` | Approve current recipes for one exact stable version, such as `1.19.0` |
| `rebuild` | Force a development build. Specify an image such as `ubuntu-noble-desktop-zsh` or leave blank for all. Rebuilding a core includes its variants |

CI refreshes [GitHub Pages](registry.md#github-pages) when a channel, platform
or measured size changes. A digest change alone keeps the existing catalog.
For a self-hosted registry, rerun `./build.sh` after catalog changes. To support
a new Kasm release, test the upstream tags and runtime before updating
[`images/versions.json`](../images/versions.json), the core's default tag and catalog entries.

## Docker Hub descriptions

[Sync Docker Hub READMEs](../.github/workflows/sync-dockerhub-readmes.yml)
publishes the README next to each core or standalone Dockerfile. A workspace
README covers all its variants. Recipes without a README skip sync.

Pushes to the default branch update affected repositories. A manifest edit
selects its own variant. A shared README edit selects every variant that uses it.
Changing the sync workflow or running it manually refreshes all overviews.
This overwrites edits made directly on Docker Hub.

When there are updates, missing credentials or insufficient permissions fail
the workflow on both push and manual runs. A rejected override fails the sync
without retrying with the publishing token.

Override the generated title and description with `# title:` and `# description:`
in a variant manifest. For core and standalone images, put these comments in
the Dockerfile. The repository limits overviews to 25,000 bytes and short
descriptions to 100 bytes.

## Test the workflows locally

These checks need no registry credentials. They read earlier releases from the Git history,
so use a full clone and commit changes to `images/` and `features/` first.

```sh
python3 -B .github/scripts/test_changed_images.py
python3 -B .github/scripts/test_release_images.py
python3 -B .github/scripts/test_dockerhub_readmes.py
```
