# CodeUP Kasm Workspace Registry

[Browse the catalog](https://upiksaleh.github.io/kasm-registry/1.1/) · [Self-host](docs/registry.md#deploy) · [Build images](#build-docker-images)

In the Kasm admin console, open **Workspaces → Workspace Registry → Add New**
and paste this registry URL.

```text
https://upiksaleh.github.io/kasm-registry/
```

## Workspaces

| Workspace | Built on | What you get |
| --- | --- | --- |
| [Ubuntu 24 Minimal](images/kasm-core-ubuntu-noble/README.md) | Kasm's 24.04 core | Small XFCE desktop with Bash and Git |
| [Ubuntu 24 Zsh](images/kasm-core-ubuntu-noble-zsh/README.md) | Ubuntu 24 Minimal | + Zsh |
| [Ubuntu 24 OMZ](images/kasm-core-ubuntu-noble-zsh-omz/README.md) | Ubuntu 24 Minimal | + Zsh, Oh My Zsh and themes |
| [Ubuntu 24 Tools](images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) | Ubuntu 24 Minimal | The same as Ubuntu 24 OMZ |
| [Ubuntu 24 Docker](images/kasm-core-ubuntu-noble-docker/README.md) | Ubuntu 24 Minimal | + Zsh, Oh My Zsh and [rootless Docker](features/docker/README.md) ⚠️ |
| [Ubuntu 24 Desktop](images/kasm-ubuntu-noble-desktop/README.md) | Kasm's full 24.04 desktop | Browsers, office, chat and developer apps |
| [Ubuntu 24 Plain](images/ubuntu-noble-plain/README.md) | Plain Ubuntu 24.04, no Kasm image | Small XFCE desktop without sound, file transfer and form 🧪 |
| [Ubuntu 26 XFCE](images/ubuntu-resolute-xfce/README.md) | Kasm's 26.04 core | Light XFCE desktop 🧪 |
| [Ubuntu 26 KDE](images/ubuntu-resolute-kde/README.md) | Kasm's 26.04 core | KDE Plasma desktop 🧪 |
| [Ubuntu 26 GNOME](images/ubuntu-resolute-gnome/README.md) | Kasm's 26.04 core | [Ubuntu's own GNOME desktop](features/gnome/README.md), needs Docker 28 or later 🧪 |
| [KasmOS Minimal](images/kasm-core-kasmos/README.md) | Kasm's KasmOS core | KDE Plasma desktop with a terminal, files and text editor |
| [KasmOS Desktop](images/kasm-kasmos-desktop/README.md) | Kasm's full KasmOS desktop | KDE Plasma with browser, office, mail, chat and developer apps |
| Firefox | Kasm's Firefox | Only the Firefox browser |
| [Codex Desktop](images/codex-desktop/README.md) | Kasm's 24.04 core | Only OpenAI's [Codex app](features/codex-desktop/README.md), downloaded by each session 🧪 |
| [Claude Desktop](images/claude-desktop/README.md) | Kasm's 24.04 core | Only Anthropic's [Claude app](features/claude-desktop/README.md), downloaded by each session 🧪 |

**The table says what is already in the image.** Every workspace except Firefox and Ubuntu 24 Plain also has a
[form](images/kasm-core-ubuntu-noble/README.md#launch-form) to choose Zsh, Oh My Zsh, sudo, dotfiles, [SSH login](features/ssh/README.md) and
[tools](images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) such as kubectl, Terraform or
[Tailscale](images/kasm-core-ubuntu-noble/README.md#private-networks-and-tunnels) for a session. Administrators
[decide what it offers](docs/registry.md#session-settings). Ubuntu 24 Docker has no sudo.

- ⚠️ Needs more container permissions on the server. Offer it only to people you trust.
- 🧪 Experimental. The Ubuntu 26 desktops are built on a development image from Kasm.
- All workspaces run on amd64 and arm64 with Kasm 1.19.x. Firefox also supports 1.16.x, 1.17.0 and 1.18.x.

The number in a name is the Ubuntu release, 24.04 (Noble) or 26.04 (Resolute). KasmOS is Kasm's own KDE Plasma desktop on
Debian 12.
The [live catalog](https://upiksaleh.github.io/kasm-registry/1.1/list.json) lists
only the platforms available in each desktop's published image.

## Run locally

Install Node.js 24, npm, Python 3 and Docker Compose. Run these commands from the repository root.

```sh
npm ci --prefix processing
npm ci --prefix site
./build.sh
docker compose up -d
```

Open [the local registry](http://127.0.0.1:8088/) and verify it with `python3 check.py`.
For a remote Kasm server, [configure a reachable URL](docs/registry.md#network-settings).

### Customize the catalog

Copy [the Firefox entry](workspaces/firefox/) into a new folder under `workspaces/`.
Update `workspace.json` using the [catalog guide](docs/registry.md#catalog-entries)
and rerun `./build.sh`.

## Build Docker images

Every image has a folder in [`images/`](images/) with the name of its Docker Hub repository. Build and test one with
Docker Buildx and Python 3.9+.

```sh
python3 -B common/bake.py | docker buildx bake -f - --load kasm-core-ubuntu-noble
./common/test.sh kasm-core-ubuntu-noble
```

| Folder | Content |
| --- | --- |
| [`images/<name>/`](images/) | What the image is built on and its features |
| [`features/<name>/`](features/README.md) | One thing that images can have, such as Zsh or a launch form setting |
| [`common/`](common/) | The Dockerfile, startup scripts and tests that all images share |

See the [image guide](docs/images.md) to [add an image](docs/images.md#add-an-image), [choose its base](docs/images.md#choose-the-base) and set up Docker Hub.

### Release channels

In **Workspace Registry**, refresh the registry and select a
[channel](docs/registry.md#channel-selection) before installing a workspace.
The default is `1.19.0-rolling-weekly`.
[Compare tags and rollback options](docs/images.md#release-channels).
