# Neovim

[Neovim](https://neovim.io/), the editor for the terminal, in its current release. Ubuntu and Debian have older ones, which many plugins no
longer support.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install Neovim**. A notification says when it is ready.

```sh
nvim README.md
```

Type `:Tutor` for an introduction and `:q` to leave.

- **Your settings** are in `~/.config/nvim`. A persistent profile or your [dotfiles](../dotfiles/README.md) keep them, and `~/.local/share/nvim` has the plugins.
- **Plugins often need more**: `rg` and `fd` from [Basic tools](../basic-tools/README.md), a compiler from
  [Build tools](../build-tools/README.md) and [Node.js](../node/README.md).
- **Copying** to and from the desktop needs `xclip`, which every desktop here has. Use `"+y` and `"+p`.

The server downloads Neovim from `github.com`. It is installed again each time.
