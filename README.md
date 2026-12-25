# CodeUP Kasm Workspace Registry

[Browse the catalog](https://upiksaleh.github.io/kasm-registry/1.1/) · [Self-host](docs/registry.md#deploy) · [Build images](#build-docker-images)

In the Kasm admin console, open **Workspaces → Workspace Registry → Add New**
and paste this registry URL.

```text
https://upiksaleh.github.io/kasm-registry/
```

## Workspaces

| Workspace | Kasm | Target platforms |
| --- | --- | --- |
| Firefox | 1.16.x, 1.17.0, 1.18.x, 1.19.x | amd64, arm64 |
| Ubuntu Noble (Minimal) | 1.19.x | amd64, arm64 |
| Ubuntu Noble (Full Desktop) | 1.19.x | amd64, arm64 |
| Ubuntu Noble (Zsh) | 1.19.x | amd64, arm64 |
| Ubuntu Noble (Oh My Zsh) | 1.19.x | amd64, arm64 |
| Ubuntu Noble (Pick Your Tools) | 1.19.x | amd64, arm64 |
| Ubuntu Noble (Docker) | 1.19.x | amd64, arm64 |
| Ubuntu Resolute (XFCE) | 1.19.x | amd64, arm64 |
| Ubuntu Resolute (KDE Plasma) | 1.19.x | amd64, arm64 |
| Ubuntu Resolute (GNOME) | 1.19.x | amd64, arm64 |

The Ubuntu Noble desktops use XFCE, with Bash as the default shell on [Minimal](images/kasm-core-ubuntu-noble/README.md#configure-a-session).
**Full Desktop** is [Kasm's complete desktop](images/kasm-ubuntu-noble-desktop/README.md) with browsers, office and developer apps. The others
are built on Kasm's small core.
**Pick Your Tools** is the Oh My Zsh desktop with a form that adds
[tools](images/kasm-core-ubuntu-noble/README.md#tools-for-a-session) to a session: kubectl, Helm, Terraform, cloudflared,
[NetBird or Tailscale](images/kasm-core-ubuntu-noble/README.md#private-networks-and-tunnels).
**Docker** is the Oh My Zsh desktop with [rootless Docker](features/docker/README.md). Its container needs more permissions on the
server, so offer it only to people you trust.
**Ubuntu Resolute** is Ubuntu 26.04 with a choice of three desktops. These entries are experimental. The
[GNOME](features/gnome/README.md) one needs Docker 28 or later on the Kasm server.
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
| [`images/<name>/`](images/) | What the image is built on, its update schedule and its features |
| [`features/<name>/`](features/README.md) | One thing that images can have, such as Zsh or a launch form setting |
| [`common/`](common/) | The Dockerfile, startup scripts and tests that all images share |

See the [image guide](docs/images.md) to add an image [from Kasm](docs/images.md#add-an-image) or [of your own](docs/images.md#add-a-custom-image) and set up Docker Hub.

### Release channels

In **Workspace Registry**, refresh the registry and select a
[channel](docs/registry.md#channel-selection) before installing a workspace.
The default is `1.19.0-rolling-weekly`.
[Compare tags and rollback options](docs/images.md#release-channels).
