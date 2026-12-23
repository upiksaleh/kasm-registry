# CodeUP Kasm Workspace Registry

The [CodeUP](https://codeup.id/) catalog for Kasm Workspaces is based on the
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
The `images/dev-desktop/` directory is reserved for a future desktop image.
Keep credentials out of the metadata and URLs. Visitors can download everything
in the generated `public/` directory.

## Build Docker images

Add a Dockerfile at `images/<name>/Dockerfile`. Use lowercase letters and digits
with single hyphens, underscores, or dots between words. Each folder is its own
Docker build context. For example, test a new desktop locally with
`docker build images/dev-desktop` after adding its Dockerfile.

On push, [Build changed Docker images](.github/workflows/build-images.yml)
compares the previous and current Git revisions. A new branch is compared
with its fork point from the default branch. Each changed folder with a
Dockerfile gets one parallel build, including changes to scripts and dotfiles.
Deleted folders and placeholders are skipped. Changes outside an image's
folder, including updates to a parent image, do not trigger a rebuild.

The default branch publishes successful builds to
`ghcr.io/upiksaleh/kasm-<name>` with the tags `latest` and `sha-<full-commit-sha>`.
Other branches only build. Each image has its own build cache. The workflow
uses `GITHUB_TOKEN` with package write access. Make the package public or
configure pull credentials in Kasm before adding it to the catalog.
Deleting a Dockerfile leaves existing GHCR packages intact.

Run `python3 -B .github/scripts/test_changed_images.py` to test image selection.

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
