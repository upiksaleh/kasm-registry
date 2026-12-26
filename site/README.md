# Registry frontend

The Next.js site displays the catalog and lets users download a workspace
definition and its icon as a ZIP file.

## Local development

Install the [project dependencies](../README.md#run-locally), then start Next.js from the repository root.

```sh
export REGISTRY_URL=http://127.0.0.1:3000/
npm run dev --prefix site
```

Open the [catalog](http://127.0.0.1:3000/1.1/), the [features](http://127.0.0.1:3000/1.1/features/) or the [workspace form](http://127.0.0.1:3000/1.1/new/).
Next.js reloads changes to `site/pages/` and `site/components/`. After changing
metadata, icons or the guide of a feature, run `npm run predev --prefix site` with the same URL and refresh.

## Static build

Stop Next.js, run `unset REGISTRY_URL` and rebuild with `./build.sh`.
See [registry setup and deployment](../docs/registry.md) for network settings,
catalog entries and hosting options.
