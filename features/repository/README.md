# Git repository

Clones a public repository, so the session starts with your project.

## Use it

Enter the address in **Git repository** in the launch form, such as `https://github.com/you/my-app`. After the desktop starts, the session
clones it into `~/projects/my-app`. A notification says when it is ready.

```sh
cd ~/projects/my-app
```

If something goes wrong, `~/projects/clone.log` has the details.

## Good to know

- **Only public `https://` addresses work**, without a username, password or token. Kasm stores the answers of the form, so never put a
  secret in one. For a private repository, pick [GitHub CLI](../github-cli/README.md) and run `gh auth login`, then `gh repo clone`.
- **Nothing in it runs by itself.** To set up your shell and editor with a script, use [Dotfiles](../dotfiles/README.md).
- **With a persistent profile**, a folder that exists already stays as it is. Run `git pull` yourself.
- **Submodules** are not included. Get them with `git submodule update --init --recursive`.
- **Limits:** 10 minutes, and 2 GB for each file.

## For administrators

- **Personal Git Repository** on the **New** page decides whether users can enter their own repository.
- **Git Repository** clones one repository for every user who does not enter one.
