# Node.js

[Node.js](https://nodejs.org/docs/latest-v26.x/api/) with npm and npx, in the version with long-term support.

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install Node.js**. A notification says when it is ready.

```sh
node --version
npm create vite@latest my-app
npm install -g pnpm
```

`npm install -g` needs no sudo. It puts programs in `~/.local/bin`, which is in the `PATH` of the desktop. A persistent profile keeps them, but
they only run in sessions with Node.js, because the tool itself is installed again each time.

## Other versions

This is one version for everything. For a project that needs another one, install a version manager such as
[fnm](https://github.com/Schniz/fnm) or [nvm](https://github.com/nvm-sh/nvm) in your home folder.

## For maintainers

`major` in `feature.json` keeps the automatic updates on Node.js 26, because the next version is not supported for long at first. Node.js 26
gets fixes until April 2029. To move on, change `major`, `version` and `sha256`.

The server downloads it from `nodejs.org`, and on ARM64 one library from the package servers of the distribution. Packages come from
`registry.npmjs.org`.
