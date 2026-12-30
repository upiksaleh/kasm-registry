# mise

[mise](https://mise.jdx.dev/) installs languages and tools per project, in the version that the project names, without sudo.

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install mise**. A notification says when it is ready.

Open a new terminal in your project.

```sh
mise use node@24 python@3.13
mise install
mise run build
```

- **`mise use`** writes the versions to `mise.toml`, so everyone in the project gets the same ones. `mise use -g` sets them for every folder.
- **Existing files** such as `.tool-versions` of asdf work too.
- **`mise trust`** allows the settings of a folder that you downloaded. Read them first, because they can run commands.

What mise installs goes to `~/.local/share/mise`, which a persistent profile keeps. mise itself is installed again each time.

The server downloads mise from `github.com`. Each session needs access to the makers of the languages that you choose.
