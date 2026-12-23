# CodeUP Kasm Workspace Registry

[CodeUP](https://codeup.id/about) is an independent software studio.
This catalog for Kasm Workspaces is based on the
[official registry template](https://github.com/kasmtech/workspaces_registry_template/tree/96062db444d1443a54638fdccbc8d2eaf74be49f).
The catalog uses registry schema 1.1. It includes Firefox and offers
Ubuntu Noble desktops when their weekly images are public.
The build produces a static site you can serve with Nginx or GitHub Pages.
Kasm agents pull the container images separately.

## Run locally

Install Node.js 24, npm, Docker with Compose, and Python 3. Run these commands
from the repository root.

```sh
npm ci --prefix processing
npm ci --prefix site
./build.sh
docker compose up -d
```

With the default settings, open [the local registry](http://127.0.0.1:8088/) once Nginx is ready.
Run `python3 check.py` to verify the catalog, version files, and icons.
The local script `./build.sh` builds schema 1.1 from your working tree without
a Git remote. Run it again after editing the catalog. Stop the server with
`docker compose down`.

### Configure the address and port

To customize the defaults, copy [`.env.example`](.env.example) to `.env` in
the repository root. Both Docker Compose and the local build read this file.
Exported shell variables take precedence. Git ignores `.env`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `REGISTRY_BIND` | `127.0.0.1` | Host IP where Docker publishes the registry |
| `REGISTRY_PORT` | `8088` | Host port mapped to Nginx port 80 |
| `REGISTRY_URL` | Derived from the bind IP and port | Base URL embedded in the catalog and the **Workspace Registry Link** button |

For a different local port, change only `REGISTRY_PORT`. For LAN access,
replace the example IP below with your server's address.

```dotenv
REGISTRY_BIND=0.0.0.0
REGISTRY_PORT=9090
REGISTRY_URL=http://192.168.1.50:9090/
```

`0.0.0.0` publishes the registry on all IPv4 interfaces. Anyone who can
reach the port can read the catalog. Set `REGISTRY_URL` to an address that
Kasm and the admin browser can reach. Wildcard binds default to loopback
links when the URL is omitted.

After editing `.env`, rebuild the static links and apply the port mapping.

```sh
./build.sh
docker compose up -d
python3 check.py
```

`docker compose restart` reuses the existing container configuration.
If the copy button or icons still point to `127.0.0.1`, check `REGISTRY_URL`
in `.env`, rebuild, and reload the page.

## Customize the catalog

1. Copy [workspaces/firefox/](workspaces/firefox/) to a lowercase, hyphenated
   folder under `workspaces/`. Each folder represents one public catalog entry.
2. Give it a unique friendly name, description, categories and architecture.
   Set the Docker registry, image, supported Kasm versions and uncompressed
   size in decimal MB in `workspace.json`.
3. Choose a shared [icon](assets/icons/README.md) and set `image_src` to
   the folder name with its output extension. Verify that the agent can pull
   the image before publishing the entry.

For example, [Ubuntu Noble (Zsh)](workspaces/ubuntu-noble-desktop-zsh/workspace.json)
uses this icon configuration.

```json
{
  "image_src": "ubuntu-noble-desktop-zsh.png",
  "icon": {
    "source": "workspaces/terminal.svg",
    "feature": "zsh"
  }
}
```

The [generator](processing/icons.js) renders role artwork as a transparent
256 × 256 PNG with a studio badge. For tool collections, use `desktop.svg`
or `devops.svg` and describe the tools in the details. The optional
`feature` selects one small PNG from `assets/icons/features/` for the website.
Source artwork under `applications/` or `distros/` stays unchanged, with a
separate studio mark on the web card. A workspace can also omit `icon` and
supply a local file named by `image_src`. Only the final icon filename goes
into Kasm metadata. Changes to shared artwork update the workspace hash.

Edit [site/next.config.js](site/next.config.js) to change the registry name
and description. See the [frontend guide](site/README.md) for live development.

The `processing/` scripts generate metadata from the workspace folders.
The [Ubuntu Noble core](images/core/ubuntu-noble/) handles account setup,
optional sudo, Git identity and time zone. [Desktop workspaces](images/workspaces/desktop/)
add Zsh with an optional Oh My Zsh profile.
Keep credentials out of the metadata and URLs. Visitors can download everything
in the generated `public/` directory.

### Catalog channels

Each desktop entry under [workspaces/](workspaces/) declares its supported
Kasm series, recommended image and eligible tags. During generation,
[the channel filter](processing/channels.js) checks public Docker Hub metadata
for Linux amd64. A missing weekly tag hides that entry. Missing daily or
stable tags stay out of the dropdown. Registry errors other than a missing
repository fail the build so a transient error cannot replace the catalog.
The existing Firefox entry needs no lookup.

The recommended channel follows the default in [images/versions.json](images/versions.json).
Only list a tested Kasm series and architecture. Run `npm test --prefix processing`
to test channel selection without network access.

## Build Docker images

The Ubuntu Noble core uses Kasm 1.19 with XFCE and Bash. Both Desktop
variants inherit that core directly. They add Zsh with an optional Oh My Zsh
profile. The [tool recipes](images/features/tools/) remain available for
workspaces that need them.

The `CODEUP_*` variables configure these images. Kasm supplies its own
session variables, including `KASM_USER`. By default, the Linux account
inside the container is `kasm-user`, regardless of the Kasm login.

| Docker Hub repository | Default shell | Oh My Zsh |
| --- | --- | --- |
| `codeupid/kasm-core-ubuntu-noble` | Bash | No |
| `codeupid/kasm-ubuntu-noble-desktop-zsh` | Zsh | No |
| `codeupid/kasm-ubuntu-noble-desktop-zsh-omz` | Zsh | Yes |

Run the following commands from the repository root with Docker Buildx,
Python 3.9 or later and OpenSSL.
Each build produces a local image tagged `local`.

```sh
docker buildx bake -f images/docker-bake.hcl --load core
./images/core/ubuntu-noble/test.sh
./images/common/smoke-test.sh codeupid/kasm-core-ubuntu-noble:local

for variant in zsh zsh-omz; do
  VARIANT="$variant" docker buildx bake -f images/docker-bake.hcl --load workspace
  ./images/workspaces/desktop/test.sh ubuntu-noble "$variant"
  ./images/test-features.sh desktop ubuntu-noble "$variant"
  ./images/common/smoke-test.sh "codeupid/kasm-ubuntu-noble-desktop-$variant:local"
done
```

The [smoke test](images/common/smoke-test.sh) starts the image with its
default entrypoint and a random VNC password. It checks PID 1's identity and
capabilities, XFCE and an authenticated KasmVNC response. It publishes no
host ports and removes the test container on exit.

By default [Docker Bake](images/docker-bake.hcl) builds the workspace against the core
from the same checkout. It can build a variant before the core is published.
The defaults are `CORE=ubuntu-noble`, `WORKSPACE=desktop` and `VARIANT=zsh`.
Run `docker buildx bake -f images/docker-bake.hcl --load` to build just
the default Desktop image. To try a rolling parent locally, set
`KASM_TAG=1.19.0-rolling-daily` before the Bake command. To use a published
core, set `CORE_IMAGE=docker-image://docker.io/codeupid/kasm-core-ubuntu-noble@sha256:<digest>`.

| Path | Purpose |
| --- | --- |
| [images/core/ubuntu-noble/](images/core/ubuntu-noble/) | Base Dockerfile, tests and Kasm settings |
| [images/common/](images/common/) | Shared account initialization and XFCE profile setup |
| [images/features/](images/features/) | Build-time setup scripts and optional assets |
| [images/resolve_features.py](images/resolve_features.py) | Dependency order for Docker, CI and tests |
| [images/workspaces/desktop/](images/workspaces/desktop/) | One Dockerfile, shared features and one text file per variant |
| `workspaces/` | Kasm registry entries, maintained separately from image builds |

The [OMZ variant](images/workspaces/desktop/variants/ubuntu-noble/zsh-omz.txt)
only lists `prompts/oh-my-zsh`. Its [setup script](images/features/prompts/oh-my-zsh/setup.sh)
declares `# deps: shells/zsh`, so the build runs Zsh setup first. Preview the
complete order without Docker using the following command.

```sh
python3 images/resolve_features.py desktop ubuntu-noble zsh-omz
```

### Add a variant

A variant needs one file under `images/workspaces/<workspace>/variants/<core>/`.
For example, a `fish.txt` containing just `shells/fish` selects the Fish
installer, tests and shared workspace README. Its image name follows
`codeupid/kasm-<core>-<workspace>-<variant>`. Create the Docker Hub repository
and grant the publishing account access. Add a catalog entry separately if
the image should appear in Kasm.

Optional `# title:` and `# description:` lines in a variant manifest override
the generated OCI title and short description. Put these lines in the
Dockerfile for core or standalone images. See the
[Oh My Zsh variant](images/workspaces/desktop/variants/ubuntu-noble/zsh-omz.txt)
and the [feature guide](images/workspaces/desktop/README.md#add-a-feature).

### Selective builds

On push, [Build Kasm images](.github/workflows/build-images.yml)
compares the current revision with the previous one. A new branch uses its
fork point from the default branch. Each affected image gets one job.

- Core code or test changes select that core and its workspace variants.
  Shared startup or smoke test changes select all cores and their variants.
- A `README.md` directly inside a core, workspace, feature or the common
  directory is documentation. [Docker](images/.dockerignore) and the image
  selector exclude these files. Nested feature assets remain build inputs.
- A feature change selects every variant that uses it directly or through
  dependencies. Zsh selects both variants. Oh My Zsh selects only `zsh-omz`.
  A change to the resolver selects all workspace variants.
- A variant manifest change selects that variant. Shared files under a
  workspace, including `files/`, select all its variants. Changes to unused features,
  such as Fish, kubectl, Helm and Terraform, select no images.
- Standalone images at `images/<name>/Dockerfile` retain their own context.
  Changes to the shared Bake file select all build targets.

The default branch logs in before building. The [planner](.github/scripts/release_images.py)
checks the upstream Linux amd64 manifest and compares the published image's
parent digest, version and recipe fingerprint. That fingerprint covers the
Git file contents, paths and modes selected by the same dependency rules
as push detection. A missing or outdated core builds once per channel, passes
runtime and smoke tests, and is pushed first. Its workspaces then build in
parallel using the verified digest. A workspace-only change reuses the core.
Other branches use the checkout as their parent and never publish.

A scheduled check runs at **03:15 Asia/Makassar**. It inspects Kasm's weekly
parent for `develop` and its daily parent for each supported daily channel.
Unchanged inputs skip the Docker build jobs. A missing or stale child is
retried independently. Authentication and registry errors fail the check.
A change to an external package alone does not trigger it.

CI resolves each selected GitHub archive once per repository and branch.
Each build receives only its own pins. Daily builds refresh installation
layers. Local builds use [checked-in versions](images/workspaces/desktop/#oh-my-zsh-builds).
The build and README workflows split large selections into sequential
batches of up to 256 jobs with at most four jobs running per batch.
Runs for each branch are serialized. CI checks for newer relevant commits
before publishing. A failed core blocks dependent jobs, and a failed image
blocks promotion.

### Release channels

| Tag | Update policy |
| --- | --- |
| `develop` | Selective development builds for the default Kasm version |
| `1.19.0-rolling-daily` | Tested builds when the daily Kasm parent or relevant source changes |
| `1.19.0-rolling-weekly` | Sunday's promotion of the complete tested daily set |
| `latest` | Alias of the default version's weekly release |
| `1.19.0-previous` | The preceding weekly digest for each image that changed |
| `1.19.0` | Manual release from the tested weekly set. CI refuses to replace a different digest. |

Weekly and stable promotion reuse the exact manifests. The weekly tag
follows the tested daily set. The upstream Kasm weekly image feeds
`develop`. CI records the source commit, creation time, version and parent
in OCI labels and reports digests in job summaries. It creates no per-run
SHA tags. Previously published tags remain in Docker Hub. Pin a digest for
repeatable deployments or switch a workspace to its versioned `previous`
tag for rollback after verifying that tag exists.

Under **Actions → Build Kasm images → Run workflow**, choose the
default branch and one of the following operations.

| Mode | Effect |
| --- | --- |
| `check` | Check development and daily inputs, building only changed or missing images |
| `daily` | Check daily inputs for the selected version or all supported versions |
| `weekly` | Check daily inputs, then promote the verified set. Use this for the first weekly publication. |
| `release` | Promote weekly to the exact required version, such as `1.19.0` |
| `rebuild` | Force a development build. Enter an image such as `ubuntu-noble-desktop-zsh`, or leave it empty for all. A core rebuild includes its descendants. |

The first weekly or stable publication calls the [Pages workflow](#github-pages)
to refresh the available channels. For a self-hosted registry, run `./build.sh`
after adding a channel. Updating an existing rolling tag needs no metadata edit.
To support a new Kasm release, verify the upstream tags and runtime first,
then update [images/versions.json](images/versions.json), the default core
Dockerfile argument if applicable, and the relevant catalog entries.

Run the selection and release tests locally without registry credentials.

```sh
python3 -B .github/scripts/test_changed_images.py
python3 -B .github/scripts/test_release_images.py
```

### Docker Hub authentication

Before the first push, create the three Docker Hub repositories listed above
and grant the publishing token pull and push access to each one.
In GitHub, open **Settings → Secrets and variables → Actions**.

1. Add a repository secret named `DOCKERHUB_TOKEN`.
2. For an organization access token, the workflow uses `codeupid` as the
   login. For a personal access token, set the repository **variable**
   `DOCKERHUB_USERNAME` to the token owner's Docker ID. The destination
   remains under `codeupid`.

For private images, configure Docker Hub pull credentials in Kasm.

### Docker Hub descriptions

[Sync Docker Hub READMEs](.github/workflows/sync-dockerhub-readmes.yml) updates
the [repository overview](https://docs.docker.com/docker-hub/repos/manage/information/)
and short description on the default branch. A push that only edits a recipe
README skips the image build and GitHub Pages workflows.

| Overview source | Repositories under `codeupid/` |
| --- | --- |
| [Core README](images/core/ubuntu-noble/README.md) | `kasm-core-ubuntu-noble` |
| [Desktop README](images/workspaces/desktop/README.md) | `kasm-ubuntu-noble-desktop-zsh`, `kasm-ubuntu-noble-desktop-zsh-omz` |

Create the Docker Hub repositories first. In GitHub, open **Settings →
Secrets and variables → Actions**.

1. Set the repository variable `DOCKERHUB_README_USERNAME` to a Docker ID
   with **Admin** access to the target repositories. If the same account
   publishes images, the existing `DOCKERHUB_USERNAME` variable also works.
2. Set the repository secret `DOCKERHUB_README_TOKEN` to a separate personal
   access token for that account. The [description action](https://github.com/peter-evans/dockerhub-description/tree/v5.0.0)
   requires **Read, Write, Delete**. Keep the image publishing token separate.
3. For the initial sync, choose **Actions → Sync Docker Hub READMEs →
   Run workflow** on the default branch. A manual run refreshes all mapped
   repositories. Missing credentials cause a warning and skip on push, or
   a failure on a manual run.

[README discovery](.github/scripts/dockerhub_readmes.py) uses the same
recipes as the build workflow. A workspace README covers all of its variants.
A new variant or a change to its manifest selects only that repository.
Core and standalone images use the README next to their Dockerfile.
Recipes without a README skip sync. The short description defaults to the
image title followed by `for Kasm Workspaces.` unless the recipe defines it.
Changes to discovery or sync workflows refresh all targets. Each job reads the current default branch,
including on retries. Edits made directly in Docker Hub will be overwritten.
Keep overviews within 25,000 bytes and short descriptions within 100 bytes.
Run `python3 -B .github/scripts/test_dockerhub_readmes.py` to check discovery
and selection locally without Docker Hub credentials.

## Deploy

### Self-hosted server

Configure an HTTPS reverse proxy on the Docker host to forward requests to
the published address (default `127.0.0.1:8088`). Replace the example URL with the address your Kasm server
can reach.

```sh
REGISTRY_URL=https://registry.example.org/ ./build.sh
docker compose up -d
python3 check.py https://registry.example.org/
```

### GitHub Pages

The Pages workflow runs the [official multi-branch script](https://github.com/kasmtech/workspaces_registry_template/blob/96062db444d1443a54638fdccbc8d2eaf74be49f/build_all_branches.sh).
Use a schema branch such as `1.1` as the default branch. Each remote branch
named `<major>.<minor>` must contain a complete registry for that schema.
The workflow uses the Pages URL for asset paths and builds each schema into
its own directory. The root page redirects to the default schema.

In **Settings → Pages**, select **GitHub Actions** as the source.
Pushes that only change image recipes or their CI files skip Pages.
The shared Kasm version file also affects the catalog and triggers Pages.
Other pushes to the default branch (`1.1`) automatically build all registry
schemas and deploy them to Pages. Pushes to other branches run `./build.sh`
to check the changes without publishing. The workflow ignores `gh-pages`.

To redeploy without a new commit, open **Actions → Deploy registry to GitHub Pages
→ Run workflow** and select the default branch.

Use `./build.sh` for local development. The Pages script runs
`git checkout --force` between builds and can discard uncommitted changes.
Only run it in a disposable checkout.

## Add the registry to Kasm

In the Kasm admin console, open **Workspaces → Workspace Registry → Add New**.
Enter the deployed registry's base URL, such as `https://registry.example.org/`.
Omit the `1.1/` suffix. Inside a Kasm container, `127.0.0.1` points to the
container itself.
