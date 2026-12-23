# CodeUP Kasm Workspace Registry

[CodeUP](https://codeup.id/about) is an independent software studio.
This catalog for Kasm Workspaces is based on the
[official registry template](https://github.com/kasmtech/workspaces_registry_template/tree/96062db444d1443a54638fdccbc8d2eaf74be49f).
The catalog uses registry schema 1.1 and includes Firefox as a working example.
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

1. Copy [workspaces/Firefox/](workspaces/Firefox/) to a new folder under `workspaces/`.
2. Replace the [Firefox icon](https://registry.kasmweb.com/1.1/icons/firefox.png)
   and set `image_src` in `workspace.json` to the new filename.
3. Update the display name, description, categories, architectures, and Docker
   registry. For each supported Kasm version, set the image tag and
   uncompressed size in MB under `compatibility`.
4. Make sure your Kasm agents can pull the image. Rebuild and verify the catalog.

Edit [site/next.config.js](site/next.config.js) to change the registry name
and description. See the [frontend guide](site/README.md) for live development.

The `processing/` scripts generate metadata from the workspace folders.
The [Ubuntu Noble core](images/core/ubuntu-noble/) handles account setup,
optional sudo, Git identity and time zone. [Desktop workspaces](images/workspaces/desktop/)
add Zsh with an optional Oh My Zsh profile.
Keep credentials out of the metadata and URLs. Visitors can download everything
in the generated `public/` directory.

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
  ./images/common/smoke-test.sh "codeupid/kasm-ubuntu-noble-desktop-$variant:local"
done
```

The [smoke test](images/common/smoke-test.sh) starts the image with its
default entrypoint and a random VNC password. It checks PID 1's identity and
capabilities, XFCE and an authenticated KasmVNC response. It publishes no
host ports and removes the test container on exit.

[Docker Bake](images/docker-bake.hcl) builds the workspace against the core
from the same checkout. It can build a variant before the core is published.
The defaults are `CORE=ubuntu-noble`, `WORKSPACE=desktop` and `VARIANT=zsh`.
Run `docker buildx bake -f images/docker-bake.hcl --load` to build just
the default Desktop image.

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

### Selective builds

On push, [Build changed Docker images](.github/workflows/build-images.yml)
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
- A variant manifest change selects that variant. Changes to unused features,
  such as Fish, kubectl, Helm and Terraform, select no images.
- Standalone images at `images/<name>/Dockerfile` retain their own context.
  Changes to the shared Bake file select all build targets.

CI tests image selection on every matching push. Core and workspace images
must pass the runtime and desktop smoke tests before publication. Only the
default branch publishes to Docker Hub. Each build gets a distinct
`sha-<full-commit-sha>-<run-id>-<attempt>` tag. Use the digest from the push
log to pin the exact image.

Before updating `latest`, the job fetches the default branch again. It skips
promotion if the build commit left the branch history or a later change
affected the same image, even if that change was reverted. Documentation
edits and changes to unrelated images allow promotion. Deleting a recipe
leaves published tags intact. Upstream changes alone do not trigger a build.

For each selected variant that includes Oh My Zsh, CI resolves the latest
commit on `ohmyzsh/ohmyzsh`'s `master` branch and logs the commit and archive
SHA-256. A rerun can pick up a newer commit. Local builds use a
[pinned fallback](images/workspaces/desktop/#oh-my-zsh-builds).

Run `python3 -B .github/scripts/test_changed_images.py` to test image selection.

### Docker Hub authentication

Before the first push, create the three Docker Hub repositories listed above
and grant the publishing token push access to each one.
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

Edit the [repository mapping](.github/scripts/dockerhub_readmes.py) to set
short descriptions or opt in a new image. Changes to the mapping or sync
workflow refresh all targets. Each job reads the current default branch,
including on retries. Edits made directly in Docker Hub will be overwritten.
Keep overviews within 25,000 bytes and short descriptions within 100 bytes.
Run `python3 -B .github/scripts/test_dockerhub_readmes.py` to check the mapping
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
Pushes that only change Docker images or their CI files skip Pages.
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
