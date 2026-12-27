# Registry setup and deployment

The [CodeUP](https://codeup.id/about) registry uses schema 1.1 of the
[official Kasm template](https://github.com/kasmtech/workspaces_registry_template/tree/96062db444d1443a54638fdccbc8d2eaf74be49f).
The site serves a static catalog. Kasm agents pull images from Docker Hub.

Start with the [local setup](../README.md#run-locally). Run commands from the
repository root. The build and `check.py` use Python 3.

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
   folder under [`workspaces/`](../workspaces/). Give it a unique `friendly_name`. For a CodeUP image, use the name
   of the image as the folder, such as `kasm-core-ubuntu-noble-zsh`. A second entry for the same image adds its purpose
   to the name of the image it is based on, as in `kasm-core-ubuntu-noble-pick-tools`.
2. Set the description, categories, architectures and Docker registry in
   `workspace.json`. For each supported Kasm series, supply a pullable image
   tag and its uncompressed size in decimal MB. Verify the image on a Kasm agent.
3. Choose a [shared icon](../assets/icons/README.md). Set `image_src` to the folder
   name plus the source extension. For a local icon, omit `icon` and put the file
   named by `image_src` beside `workspace.json`.
4. Add the workspace to [`site/built-on.json`](../site/built-on.json) with a few words on what it is built on. The catalog
   shows them on its card. They are not part of the published `list.json`.

The [Zsh desktop](../workspaces/kasm-core-ubuntu-noble-zsh/workspace.json) shares
its Ubuntu icon with the other desktops.

```json
{
  "image_src": "kasm-core-ubuntu-noble-zsh.png",
  "icon": { "source": "distros/ubuntu.png" }
}
```

For a CodeUP image, set `"codeup_settings": true` to add its
[session settings](#session-settings).

The [generator](../processing/processjson.js) copies the original icon and removes
`icon` and `codeup_settings` from the exported entry. Shared icon changes update each affected workspace
hash. Everything in `public/` is downloadable. Keep credentials out of metadata and URLs.

### Session settings

Open a CodeUP image on the site's **New** page to set its `CODEUP_*` defaults. The
page writes them to `run_config.environment` in the downloaded `workspace.json` and
keeps other `run_config` values. It offers only the settings of the features in the image,
and sets `"user": "root"` because [the account setup needs it](../images/kasm-core-ubuntu-noble/README.md#configure-a-session).
Values in a published catalog are public.

The Ubuntu and KasmOS entries also carry a `launch_config` with the
[form users see](../images/kasm-core-ubuntu-noble/README.md#launch-form) when they start a
session. Their `workspace.json` sets `"codeup_settings": true`, and the generator replaces
it with the `run_config` and `launch_config` of the image. It builds them from the
[features](../features/README.md) in the image's recipe, so both always match.
For an entry with its own values, remove that line and add both objects.

The form offers [every feature that a session can install](../features/README.md#let-users-pick-a-feature) and that the image
does not have already. Zsh is a choice in its **Shell** field. Oh My Zsh and its theme have fields of their own.
To offer fewer in the published catalog, list the ones to keep. An empty list offers none.

```json
"codeup_settings": { "features": ["kubectl", "tailscale", "terraform"] }
```

An entry can also ask for more container permissions than Kasm gives by default. The generator adds `cap_add`, `devices`,
`security_opt` and `tmpfs` to `run_config`. Only two entries do this:
[Ubuntu 24 Docker](../workspaces/kasm-core-ubuntu-noble-docker/workspace.json), whose permissions
[weaken the isolation from the server](../features/docker/README.md#what-the-permissions-mean), and
[Ubuntu 26 GNOME](../workspaces/ubuntu-resolute-gnome/workspace.json), which
[lets systemd run](../features/gnome/README.md#what-the-permissions-mean).

```json
"codeup_settings": { "container": { "cap_add": ["SYS_ADMIN"], "devices": ["/dev/net/tun"] } }
```

Every CodeUP entry with session settings gets `"shm_size": "1g"`, because Electron apps crash when Docker's 64 MB of shared memory are full.

Docker's filter for system calls also blocks the sandbox that Chromium and Electron apps start for themselves. The apps in Kasm's
images run with `--no-sandbox`, but one that a user installs closes at once. The **Container** tab of the **New** page
changes that for any image, and the catalog entries leave it off.

| Sandbox of desktop apps | In `security_opt` | Effect |
| --- | --- | --- |
| **Blocked** | Nothing | Docker's default |
| **Allowed** | [Docker's filter](../site/lib/app-sandbox-seccomp.json) as text, with `clone` and `unshare` allowed | Apps start with their sandbox. The rest of the filter stays on |
| **Allowed, without any filter** | `seccomp=unconfined` | Every system call is open, so a flaw in the kernel of the server is easier to use |

Docker reads the filter from the workspace, not from its own version. Copy
[the current one](https://github.com/moby/profiles/blob/main/seccomp/default.json) now and then and add the first rule again.
Neither choice lets Codex run its commands in its own sandbox on a server with AppArmor, which still blocks mounts.

On the **New** page, administrators set each of these features to **Off**, **Users choose** or **Everyone**,
for any CodeUP entry with a launch form. The catalog entries start with **Users choose**. The page changes the form to match.
**Image default** shows what the image does on its own, and choosing the same leaves the variable out of `run_config`.
The **Features** pages explain each one with the `README.md` of its [feature](../features/README.md).

Kasm fills **Docker Run Config Override** and **Launch Config** when the
workspace is installed. Later catalog changes do not reach installed workspaces.
Reinstall the workspace, or press **Configure** on its card, then **Copy Run Config** and **Copy Launch Config**. Paste them into
**Docker Run Config Override** and **Launch Config** of the installed one. An older form keeps working, but offers only what it did before.

The form appears for every channel, but an image built before a form setting was added
ignores that answer. New settings reach `develop` when the change is merged, daily with
the next scheduled build and weekly on Sunday. To update these channels at once, run
[**Build Kasm images**](images.md#manual-runs) with mode `weekly`. Changed stable images
need mode `release`. Ubuntu 24 Minimal and Tools leave out `1.19.0` until then, because those images would ignore every pick.

To add or change a setting, edit its feature. See [adding a setting](../features/README.md#add-a-setting).
A change to the text in `form.json` only rebuilds the site.

### Channel selection

In **Workspaces → Workspace Registry**, refresh the registry. Choose a default
channel for the registry or select one on a workspace before installation.
For [installed workspaces](https://docs.kasm.com/docs/1.19.0/how-to/workspaces-sessions/container-workspace/workspaces#containers),
edit **Docker Image** to change the tag. Refreshing the registry preserves existing installations.

For each Kasm version, set [`available_tags`](https://docs.kasm.com/docs/1.19.0/how-to/workspaces-sessions/container-workspace/workspace-registry#schema)
in `workspace.json`. The registry defaults to weekly. Stable, weekly and daily
use versioned tags. Only the [default Kasm version](../common/versions.json)
offers `develop`. The `latest` and `-previous` aliases stay on Docker Hub.

The [channel filter](../processing/channels.js) checks Docker Hub at build time.
The tag in `image` determines whether a version appears and which Linux architectures
it supports. The CodeUP desktops use weekly and Firefox uses stable. The Ubuntu 26 ones have no stable
channel, because [Kasm has none for their base](images.md#choose-the-base). Kasm shares one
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
[`common/versions.json`](../common/versions.json).

**Use `./build.sh` locally.** The [multi-branch script](../build_all_branches.sh)
runs `git checkout --force` and can discard local edits. Run it only in a disposable checkout.
