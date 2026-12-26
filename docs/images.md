# Building and publishing images

Each folder in [`images/`](../images/) is one image. The folder has the name of the image on Docker Hub, `codeupid/<folder>`.
All images target Kasm 1.19 on Linux amd64 and arm64. There are two kinds:

- **`kasm-*`** images are built on Kasm's, directly or through another one here. They follow Kasm's versions and updates.
- **All other names** are [custom images](#add-a-custom-image). Each has its own version and update schedule.

| Image | Built on | Default shell |
| --- | --- | --- |
| [`kasm-core-ubuntu-noble`](../images/kasm-core-ubuntu-noble/README.md) | `kasmweb/core-ubuntu-noble` | Bash |
| [`kasm-ubuntu-noble-desktop`](../images/kasm-ubuntu-noble-desktop/README.md) | `kasmweb/ubuntu-noble-desktop` | Bash |
| [`kasm-core-ubuntu-noble-zsh`](../images/kasm-core-ubuntu-noble-zsh/README.md) | `kasm-core-ubuntu-noble` | Zsh |
| [`kasm-core-ubuntu-noble-zsh-omz`](../images/kasm-core-ubuntu-noble-zsh-omz/README.md) | `kasm-core-ubuntu-noble` | Zsh with Oh My Zsh |
| [`kasm-core-ubuntu-noble-docker`](../images/kasm-core-ubuntu-noble-docker/README.md) | `kasm-core-ubuntu-noble` | Zsh with Oh My Zsh |
| [`kasm-core-kasmos`](../images/kasm-core-kasmos/README.md) | `kasmweb/core-kasmos` | Bash |
| [`kasm-kasmos-desktop`](../images/kasm-kasmos-desktop/README.md) | `kasmweb/kasmos-desktop` | Bash |
| [`ubuntu-resolute-xfce`](../images/ubuntu-resolute-xfce/README.md) | `kasmweb/core-ubuntu-resolute:develop-rolling` | Bash |
| [`ubuntu-resolute-kde`](../images/ubuntu-resolute-kde/README.md) | `kasmweb/core-ubuntu-resolute:develop-rolling` | Bash |
| [`ubuntu-resolute-gnome`](../images/ubuntu-resolute-gnome/README.md) | `kasmweb/core-ubuntu-resolute:develop-rolling` | Bash |

The `ubuntu-resolute-*` images are custom ones, because Kasm has only a development image for Ubuntu 26.04 and no release channels.

## Files of an image

| File | Required | Purpose |
| --- | --- | --- |
| `image.json` | Yes | Title, description, base and update schedule |
| `features.txt` | Yes, unless it has a `Dockerfile` | One [feature](../features/README.md) per line. Blank lines and `#` comments are allowed |
| `Dockerfile` | No | Only for a [custom image](#add-a-custom-image) that does not use the shared one |
| `README.md` | No | Overview on [Docker Hub](#docker-hub-descriptions) |
| `test.sh` | With a `Dockerfile` | Checks for the programs of this image. It gets the image as `$1` |

This is [`kasm-core-ubuntu-noble/image.json`](../images/kasm-core-ubuntu-noble/image.json).

```json
{
  "title": "Ubuntu Noble Core",
  "description": "Ubuntu Noble XFCE desktop and base image with Bash and configurable user settings.",
  "from": "kasmweb/core-ubuntu-noble",
  "update": "kasm"
}
```

| Field | Purpose |
| --- | --- |
| `title`, `description` | Image labels. The description is also the short description on Docker Hub, with at most 100 bytes |
| `from` | An image from Kasm without a tag, or the folder name of an image here that is built directly on Kasm's. A custom image names any image with its tag |
| `version` | Only for a custom image, such as `1.0.0` |
| `update` | `kasm` follows Kasm's [release channels](#release-channels). Leave it out for an image built on another one here, because it is updated together with that image. A custom image has `weekly`, `monthly` or `manual` |

The folder of an image on Kasm's has the name of that image with `kasm-` in front. An image built on another one here adds to
that name, as in `kasm-core-ubuntu-noble-zsh`. So the name tells whether Kasm's small core or its full desktop is inside.

The build uses the shared [`Dockerfile`](../common/Dockerfile). It adds the account setup and startup scripts, installs the
features and changes nothing else in the base.

## Add an image

This adds an image that follows Kasm.

1. Create `images/<name>/` with `image.json` and `features.txt`. This image adds Fish to the core.

   ```json
   {
     "title": "Ubuntu Noble with Fish",
     "description": "Ubuntu Noble XFCE desktop with Fish.",
     "from": "kasm-core-ubuntu-noble"
   }
   ```

   `features.txt` contains `fish`. The features of the core are included. Check the result without Docker.

   ```sh
   python3 -B common/resolve_features.py <name>
   ```

2. [Build and test](#build-and-test) it.
3. To offer it in the registry, copy the closest folder in `workspaces/` to `workspaces/<name>/` and change its friendly name,
   description, `image_src`, image and size. The [session form](registry.md#session-settings) follows from the feature list.
4. Merge it. The first push [creates `codeupid/<name>`](#new-repositories) on Docker Hub, and the same run publishes `develop`,
   the daily and weekly tags and the README. The registry then offers the image. The stable tag waits for a [`release`](#stable-builds).

For another image from Kasm, set `from` to its name, such as `kasmweb/debian-bookworm-desktop`, and `update` to `kasm`. Name
the folder `kasm-debian-bookworm-desktop`. The build expects XFCE, except in [KasmOS](../features/kasmos/). On Debian 12
and Ubuntu 26.04, `git`, `dotfiles`, `sudo` and the features that a session can install are tested, with `zsh` and `oh-my-zsh` among
them. `fish` and `docker` were only tested on Ubuntu 24.04. Test all features well on another distribution.

CI finds the folder by itself. See [adding a feature](../features/README.md#add-a-feature) to install something new.

## Add a custom image

A custom image has its own version and is updated when you say so, not when Kasm publishes something.

1. Create `images/<name>/` with a name that does not start with `kasm-`, and add `image.json`.

   ```json
   {
     "title": "My tools",
     "description": "Ubuntu Noble XFCE desktop with the tools of my team.",
     "from": "kasmweb/core-ubuntu-noble:1.19.0-rolling-weekly",
     "version": "1.0.0",
     "update": "monthly"
   }
   ```

2. Choose how to build it.
   - **With features:** add `features.txt` and list every feature it should have. This needs a base from Kasm or one built on it.
   - **With your own `Dockerfile`:** start it with `FROM base`, which is the image in `from`. `COPY --from=common` reads files
     from [`common/`](../common/), and `ARG VERSION` holds the version. Add an executable `test.sh`, because the shared tests do
     not know the image. It can run those that fit, such as `common/tests/desktop.sh`.
3. [Build and test](#build-and-test) it. The first push to Docker Hub [creates its repository](#new-repositories).
4. For the registry, add a [catalog entry](registry.md#catalog-entries). Its image is `codeupid/<name>:1.0.0`, without
   `available_tags`, because the channels belong to Kasm's versions. The entry appears once that version is published. Set
   `codeup_settings` only for an image with features. After raising `version`, change the tag here too.

| `update` | When CI rebuilds the version tag |
| --- | --- |
| `weekly` | Every Sunday at 03:15 Asia/Makassar |
| `monthly` | On the first day of the month at 03:15 |
| `manual` | Only when you run [**Build Kasm images**](#manual-runs) with mode `release` and the name of the image |

A rebuild uses what the tag in `from` holds at that time, and moves the version tag and `latest`. Fixes for the programs in the
base come only with a newer base, so choose a tag that its owner keeps updating. If a rebuild fails, the old image stays and
CI tries again the next night. A merge updates `develop`. For a `weekly` or `monthly` image it also publishes a version that
Docker Hub does not have yet, such as the first one. To publish another change before the next rebuild, raise `version` or use
mode `release`.

**A `manual` image gets no security updates by itself.** Problems that Ubuntu has fixed stay in the published image until
someone runs `release`. Use it only for an image that you check regularly, and `weekly` for one that people work in every day.

A custom image that fails does not hold up the images that follow Kasm.

## Build and test

Run these commands from the repository root with Docker Buildx, Python 3.9+ and OpenSSL.
[`bake.py`](../common/bake.py) describes the builds of the local checkout and tags each image `:local` for the Docker
host's architecture. Bake builds the parent first if it is one of ours.

```sh
python3 -B common/bake.py | docker buildx bake -f - --load kasm-core-ubuntu-noble-zsh
./common/test.sh kasm-core-ubuntu-noble-zsh
```

[`common/test.sh`](../common/test.sh) checks the account setup, every feature and the desktop. The
[desktop test](../common/tests/desktop.sh) verifies the user's identity and capabilities, XFCE startup and authenticated
KasmVNC access. It uses a random password, publishes no host ports and removes its container.

Set `KASM_TAG=1.19.0-rolling-daily` for another tag of Kasm's images. To build on a published image, pass
`--base docker-image://docker.io/codeupid/kasm-core-ubuntu-noble@sha256:<digest>` to `bake.py`.

## Docker Hub access

Set these values in GitHub under **Settings → Secrets and variables → Actions**.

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

### New repositories

You do not have to create a repository. Docker Hub does that at the first push of an image, with the default visibility of
the `codeupid` organization. The Docker ID in `DOCKERHUB_USERNAME` needs the Editor or Owner role there. After publishing, CI
checks without signing in that everyone can read the repository. If it is private, the run fails with its name, and the other
images are still published. Make it public in its settings on Docker Hub.

### Old names

`kasm-core-ubuntu-noble-zsh` and `kasm-core-ubuntu-noble-zsh-omz` were called `kasm-ubuntu-noble-desktop-zsh` and
`kasm-ubuntu-noble-desktop-zsh-omz` until December 2026. The old repositories stay on Docker Hub for installed workspaces, but
get no more updates. CI refuses these two names for a new image, so it can never replace them. To get updates again, install
the workspace from the registry again or change its **Docker Image** to the new name.

## Selective builds

[Build Kasm images](../.github/workflows/build-images.yml) checks the files
changed by a push. New branches use the fork point from the default branch.

| Changed input | Affected builds |
| --- | --- |
| Folder of an image | That image and the ones built on it |
| Feature under [`features/`](../features/) | All images that have it. An unused feature selects none |
| Feature with `on_demand` | All images. The next nightly check applies its removal |
| `common/` | All images, except custom ones with their own `Dockerfile` |
| `form.json`, `README.md` | None. They do not reach an image |

The [selector](../.github/scripts/changed_images.py) skips `README.md` and `form.json` only directly in `common/`, an image folder
or a feature folder. Files further down count as build inputs.

At **03:15 Asia/Makassar** daily, the [planner](../.github/scripts/release_images.py)
checks the source, version, recipe and parent digest separately for each platform.
An ARM64 parent change rebuilds only the ARM64 image and the ones built on it. Missing
platforms are built independently. Package updates alone do not trigger builds.
Development and daily builds resolve each selected GitHub archive once per run.
Stable and local builds use
[checked-in versions](../images/kasm-core-ubuntu-noble-zsh-omz/README.md#oh-my-zsh-version).

## Multi-platform publishing

1. [Native runners](../.github/workflows/build-image-batch.yml) build Linux amd64
   on `ubuntu-24.04` and arm64 on `ubuntu-24.04-arm`, with separate caches.
2. On the default branch, Buildx uploads each manifest **by digest** without
   assigning a tag. The runner pulls that digest for runtime and smoke tests.
   An image built on another one uses the tested parent of the same architecture. Other branches
   build and test locally on the runner.
3. After testing, each runner records the digest and [uncompressed size](registry.md#image-sizes).
   CI verifies all platforms and publishes one OCI index per tag. Each platform
   descriptor carries `io.codeup.kasm.uncompressed-size-mb`. A reused platform
   keeps its measurement. CI pulls a legacy digest once if its size is missing.
   Failed tests leave existing tags in place.

Check the platforms on a published tag with
`docker buildx imagetools inspect codeupid/kasm-core-ubuntu-noble:1.19.0-rolling-weekly`.

## Release channels

These are the channels of the `kasm-*` images. A [custom image](#add-a-custom-image) has `develop`, its version and `latest`.

| Tag | Source |
| --- | --- |
| `develop` | Selected development builds using Kasm's weekly parent |
| `1.19.0-rolling-daily` | Tested builds using Kasm's daily parent |
| `1.19.0-rolling-weekly` | Sunday's promotion of the complete tested daily set |
| `latest` | Weekly digest for the default Kasm version |
| `1.19.0-previous` | The preceding weekly digest for each changed repository |
| `1.19.0` | Independent stable build from Kasm's `1.19.0` |

A new image does not wait for Sunday. Its first tested daily build also becomes its weekly one. The weekly tags of the other
images do not move.

Weekly promotion reuses the tested daily index. The `previous` tag tracks weekly
rollbacks only. Pin a digest from the job summary for a fixed deployment.

### Stable builds

The first scheduled or manual `check` builds each supported version from the
matching official Kasm tag and the current default-branch recipes. For later
checks, CI reads each released Git revision from its image labels. It rebuilds
only missing platforms or those whose parent changed, using the same recipes,
tests and feature pins. A change to the official ARM64 parent leaves AMD64 intact.

Use `release` to publish changed recipes or add new images to an existing
version. Review the changes first. Both automatic and manual builds must pass
the same tests before the tag moves. A legacy tag promoted from weekly needs
one manual `release` to switch to the official parent.

Stable desktops use the recipe commit's UTC timestamp for the
[Ubuntu package snapshot](https://snapshot.ubuntu.com/) and read archive
revisions and checksums from each feature's `feature.json`. If an old revision
or dependency is unavailable, the build fails. Use weekly for regular updates.

Releases made before every image had its own folder keep their old folder structure
until the next `release`. The [legacy reader](../.github/scripts/legacy_images.py) handles them.

### Manual runs

Choose **Actions → Build Kasm images → Run workflow** on the default branch.

| Mode | When to use it |
| --- | --- |
| `check` | Check development, daily and stable inputs. Keep existing stable recipes |
| `daily` | Check daily builds for one supported version or all versions |
| `weekly` | Check daily builds and promote the verified set. No need to wait for Sunday |
| `release` | Approve current recipes for one exact stable version, such as `1.19.0`. With the name of a custom image and no version, publish that image |
| `rebuild` | Force a development build. Specify an image such as `kasm-core-ubuntu-noble` or leave blank for all. Images built on it are included |

CI refreshes [GitHub Pages](registry.md#github-pages) when a channel, platform
or measured size changes. A digest change alone keeps the existing catalog.
For a self-hosted registry, rerun `./build.sh` after catalog changes. To support
a new Kasm release, test the upstream tags and runtime before updating
[`common/versions.json`](../common/versions.json) and the catalog entries.

## Docker Hub descriptions

[Sync Docker Hub READMEs](../.github/workflows/sync-dockerhub-readmes.yml)
publishes the `README.md` of each image and the `description` of its `image.json`. Images without a README skip sync.

Pushes to the default branch update the repositories whose files changed.
Changing the sync workflow or running it manually refreshes all overviews.
This overwrites edits made directly on Docker Hub.

When there are updates, missing credentials or insufficient permissions fail
the workflow on both push and manual runs. A rejected override fails the sync
without retrying with the publishing token.

The repository limits overviews to 25,000 bytes and short descriptions to 100 bytes.

## Test the workflows locally

These checks need no registry credentials. They read earlier releases from the Git history,
so use a full clone and commit changes to `common/`, `images/` and `features/` first.

```sh
python3 -B .github/scripts/test_changed_images.py
python3 -B .github/scripts/test_release_images.py
python3 -B .github/scripts/test_dockerhub_readmes.py
```
