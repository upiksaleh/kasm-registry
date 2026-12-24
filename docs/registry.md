# Registry setup and deployment

The [CodeUP](https://codeup.id/about) registry uses schema 1.1 of the
[official Kasm template](https://github.com/kasmtech/workspaces_registry_template/tree/96062db444d1443a54638fdccbc8d2eaf74be49f).
The site serves a static catalog. Kasm agents pull images from Docker Hub.

Start with the [local setup](../README.md#run-locally). Run commands from the
repository root. Use Python 3 for `check.py`.

## Network settings

Copy [`.env.example`](../.env.example) to `.env` to change the defaults.
Both the site build and Docker Compose read this file. Shell variables take precedence.

| Variable | Default | Purpose |
| --- | --- | --- |
| `REGISTRY_BIND` | `127.0.0.1` | Host IP for the published Docker port |
| `REGISTRY_PORT` | `8088` | Port on the host |
| `REGISTRY_URL` | Derived from the IP and port | Base URL for Kasm, the copy button and icons |

For LAN access, replace the example IP with your server's address.

```dotenv
REGISTRY_BIND=0.0.0.0
REGISTRY_PORT=9090
REGISTRY_URL=http://192.168.1.50:9090/
```

`0.0.0.0` exposes the port on all IPv4 interfaces. With a wildcard bind, generated
links default to loopback unless you set `REGISTRY_URL`. Choose a URL reachable
from both the Kasm server and your browser. Omit the schema suffix `1.1/`.

After changing the address or port, regenerate the links and apply the port mapping.

```sh
./build.sh
docker compose up -d
python3 check.py
```

`docker compose restart` keeps the previous mapping. To stop the server, run
`docker compose down`.

## Catalog entries

Edit [`site/next.config.js`](../site/next.config.js) to set the registry name and
description. See [frontend development](../site/README.md) for live reload.

1. Copy [`workspaces/firefox/`](../workspaces/firefox/) to a lowercase, hyphenated
   folder under [`workspaces/`](../workspaces/). Give it a unique `friendly_name`.
2. Set the description, categories, architectures and Docker registry in
   `workspace.json`. For each supported Kasm series, supply a pullable image
   tag and its uncompressed size in decimal MB. Verify the image on a Kasm agent.
3. Choose a [shared icon](../assets/icons/README.md). Set `image_src` to the folder
   name plus the source extension. For a local icon, omit `icon` and put the file
   named by `image_src` beside `workspace.json`.

The [Zsh desktop](../workspaces/ubuntu-noble-desktop-zsh/workspace.json) shares
its Ubuntu icon with the other desktop variants.

```json
{
  "image_src": "ubuntu-noble-desktop-zsh.png",
  "icon": { "source": "distros/ubuntu.png" }
}
```

For a CodeUP image, set `"codeup_settings": true` to add the shared
[session settings](#session-settings).

The [generator](../processing/processjson.js) copies the original icon and removes
`icon` and `codeup_settings` from the exported entry. Shared icon changes update each affected workspace
hash. Everything in `public/` is downloadable. Keep credentials out of metadata and URLs.

### Session settings

Open a CodeUP image on the site's **New** page to set its `CODEUP_*` defaults. The
page writes them to `run_config.environment` in the downloaded `workspace.json` and
keeps other `run_config` values. It offers only the shells and themes in the image,
and sets `"user": "root"` because [the account setup needs it](../images/core/ubuntu-noble/README.md#configure-a-session).
Values in a published catalog are public.

The Ubuntu entries also carry a `launch_config` with the
[form users see](../images/core/ubuntu-noble/README.md#launch-form) when they start a
session. Their `workspace.json` sets `"codeup_settings": true`, and the generator replaces
it with the shared `run_config` and `launch_config` from
[`codeup-settings.json`](../workspaces/codeup-settings.json), limited to the settings in
each image. For an entry with its own values, remove that line and add both objects.

Kasm fills **Docker Run Config Override** and **Launch Config** when the
workspace is installed. Later catalog changes do not reach installed workspaces.
Reinstall the workspace or paste `run_config` and `launch_config` from the JSON on its **New** page.

The form appears for every channel, but an image built before a form setting was added
ignores that answer. New settings reach `develop` when the change is merged, daily with
the next scheduled build and weekly on Sunday. To update these channels at once, run
[**Build Kasm images**](images.md#manual-runs) with mode `weekly`. Changed stable images
need mode `release`.

#### Add a session setting

1. Teach the image to use it. In [`images/common/`](../images/common/), add the key to
   `KEYS` in `launch-form.py`, and to `SELECTS` for a dropdown. Then check and apply the
   value in `entrypoint.sh`. This rebuilds every image, so cover it in the
   [core tests](../images/core/ubuntu-noble/test.sh).
2. Add one entry to [`codeup-settings.json`](../workspaces/codeup-settings.json). The
   launch form of every desktop and the **New** page pick it up.
3. Describe the variable in the [image README](../images/core/ubuntu-noble/README.md#configure-a-session)
   and run `npm test --prefix processing`. It fails when the image and the form
   accept different settings.

| Entry field | Purpose |
| --- | --- |
| `key` | The `CODEUP_*` variable |
| `requires` | Parts of the image name that offer the setting, such as `omz`. Any match is enough. Omit it for all images. It also works on a single option |
| `switch` | The administrator's `CODEUP_FORM_*` variable that must be `true` for the image to accept the answer. The **New** page removes the field when it is off |
| `form` | Field in Kasm's [launch form format](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/workspace-launch-form). Omitted properties get Kasm's empty values. A dropdown needs a `value` that keeps the image default. Omit `form` for a setting that only administrators see |
| `page` | Label, help and other differences on the **New** page. Use backticks for code |

### Channel selection

In **Workspaces → Workspace Registry**, refresh the registry. Choose a default
channel for the registry or select one on a workspace before installation.
For [installed workspaces](https://docs.kasm.com/docs/1.19.0/how-to/workspaces-sessions/container-workspace/workspaces#containers),
edit **Docker Image** to change the tag. Refreshing the registry preserves existing installations.

For each Kasm version, set [`available_tags`](https://docs.kasm.com/docs/1.19.0/how-to/workspaces-sessions/container-workspace/workspace-registry#schema)
in `workspace.json`. The registry defaults to weekly. Stable, weekly and daily
use versioned tags. Only the [default Kasm version](../images/versions.json)
offers `develop`. The `latest` and `-previous` aliases stay on Docker Hub.

The [channel filter](../processing/channels.js) checks Docker Hub at build time.
The tag in `image` determines whether a version appears and which Linux architectures
it supports. Ubuntu desktops use weekly and Firefox uses stable. Kasm shares one
architecture list across all versions of a workspace. Each offered channel must
support that entire list. A missing tag is omitted. Other lookup errors stop the build.

Run `npm test --prefix processing` to check channel and icon handling offline.
Run `./build.sh` again when entries, icons, channels or sizes change.

### Image sizes

Kasm uses one `uncompressed_size_mb` estimate per compatibility entry. For
`codeupid` images the generator reads the published OCI indexes and takes the
largest measurement across the offered channels and architectures. Tags without
measurements and third-party images use the estimate in `workspace.json`.

To measure an image already on the Docker host, run the following command.

```sh
node processing/get_image_sizes.js codeupid/kasm-core-ubuntu-noble:local
```

The [helper](../processing/get_image_sizes.js) sums the bytes in
[Docker image history](https://docs.docker.com/reference/cli/docker/image/history/)
and rounds up once to decimal MB. This excludes the compressed copy kept by
[containerd](https://docs.docker.com/engine/storage/containerd/#disk-space-usage).
With multiple image references it prints the largest result. With no arguments
it fills only zero estimates in workspace files using locally available images.
It never pulls or removes Docker data.

## Deploy

### Self-hosted server

Point an HTTPS reverse proxy at the published Docker port, which defaults to
`127.0.0.1:8088`. Use the public base URL for the build and verification.

```sh
REGISTRY_URL=https://registry.example.org/ ./build.sh
docker compose up -d
python3 check.py https://registry.example.org/
```

### GitHub Pages

1. Choose **Settings → Pages → GitHub Actions** as the source.
2. Set a schema branch such as `1.1` as the default. Each remote branch named
   `<major>.<minor>` must contain a complete registry for its schema.
3. Push a catalog change to the default branch or run **Actions → Deploy registry
   to GitHub Pages → Run workflow** on that branch.

The [workflow](../.github/workflows/build-and-deploy.yml) sets the Pages URL,
builds each schema and redirects the root to the default schema. Other branches
run a local build check. It ignores `gh-pages` and image-only changes, except
[`images/versions.json`](../images/versions.json).

**Use `./build.sh` locally.** The [multi-branch script](../build_all_branches.sh)
runs `git checkout --force` and can discard local edits. Run it only in a disposable checkout.
