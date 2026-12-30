# lazygit

[lazygit](https://github.com/jesseduffield/lazygit) shows the changes, branches and commits of a Git repository on one screen in the terminal.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install lazygit**. A notification says when it is ready.

```sh
cd project
lazygit
```

| Key | Action |
| --- | --- |
| Arrow keys, Tab | Move between lines and panels |
| Space | Stage a file, or check out a branch |
| `c` | Commit |
| `P`, `p` | Push and pull |
| `?` | All keys of the panel |
| `q` | Quit |

Pushing uses the sign-in of Git, such as an SSH key or the one of [GitHub CLI](../github-cli/README.md). Name and email come from the
[launch form](../git/README.md) or your own Git settings. The settings of lazygit are in `~/.config/lazygit`, which a persistent profile keeps.

The server downloads it from `github.com`.
