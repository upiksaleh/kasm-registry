# GitHub CLI

[GitHub CLI](https://cli.github.com/manual/), for pull requests, issues and workflows in the terminal.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install GitHub CLI**. A notification says when it is ready.

Sign in once. `gh` shows a code and an address that you can open in any browser, such as the one on your own computer.

```sh
gh auth login --hostname github.com --git-protocol https --web
gh repo clone you/project
gh pr create --fill
gh run watch
```

The sign-in also lets Git push over HTTPS. `gh` keeps it in `~/.config/gh`, so a persistent profile stays signed in, and everyone who can open
that profile can use it. Run `gh auth logout` when you are done in a shared one. The tool itself is installed again each time.

The server downloads it from `github.com`.
