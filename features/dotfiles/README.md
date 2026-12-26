# Dotfiles

Sets up your own dotfiles repository in the home folder, so a new session has your shell, editor and Git settings.

## Use it

Enter the address of a public repository in **Dotfiles repository**, such as `https://github.com/you/dotfiles`. After the desktop starts,
the session downloads it to `~/.dotfiles` and sets it up in the background. A notification says when it is ready. Then open a new terminal.

It works as in [GitHub Codespaces](https://docs.github.com/en/codespaces/setting-your-user-preferences/personalizing-github-codespaces-for-your-account#dotfiles):

1. The first of these scripts that exists runs: `install.sh`, `install`, `bootstrap.sh`, `bootstrap`, `script/bootstrap`, `setup.sh`,
   `setup`, `script/setup`.
2. Without a script, every file and folder whose name starts with a dot is linked into the home folder.

If something goes wrong, `~/.dotfiles.log` has the details.

## Good to know

- **Only public `https://` addresses work**, without a username, password or token. Kasm stores the answers of the form, so never put a
  secret in one.
- **Your files are kept.** A file that a link replaces moves to `~/.dotfiles-backup/<time>`. Before a script runs, the session also
  copies the dotfiles directly in the home folder, up to 1 MB each, and keeps those that the script changes.
- **The script runs as you**, not as root, and cannot ask questions. It can use `sudo` only in a session with [sudo](../sudo/README.md).
- **Tools come first.** If you add Zsh, Helm or another tool in the form, your script can use it.
- **With a persistent profile**, later sessions update the repository and run the setup again only after a new commit or a failed setup.
  Your local changes stay.
- **Limits:** 5 minutes and 1 GB per file for the download, and 10 minutes for the script.

## For administrators

- **Personal Dotfiles** on the **New** page decides whether users can enter their own repository. Its code runs with their rights and can
  read everything in their profile.
- **Dotfiles Repository** sets up one repository for every user who does not enter one.
