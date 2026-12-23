# Registry frontend

The Next.js frontend displays the workspace catalog and provides a form for
previewing and downloading workspace metadata.

## Local development

Install the dependencies listed in the [project README](../README.md#run-locally).
From the repository root, start Next.js with the following commands.

```sh
export REGISTRY_URL=http://127.0.0.1:3000/
npm run dev --prefix site
```

Open [the catalog](http://127.0.0.1:3000/1.1/) or
[the workspace form](http://127.0.0.1:3000/1.1/new/).
The frontend reloads when you edit files in `site/pages/` or `site/components/`.
After changing workspace metadata or icons, rerun `npm run predev --prefix site` with the
same `REGISTRY_URL` and refresh the page.

## Static build

Stop the development server and run `unset REGISTRY_URL` to restore the default
Docker preview address. Run `./build.sh` from the repository root to generate
the complete registry in `public/`. See the [deployment guide](../README.md#deploy)
for other hosting options.
