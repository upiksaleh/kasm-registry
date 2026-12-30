# GitHub Copilot CLI

GitHub's [coding agent](https://docs.github.com/en/copilot) for the terminal. This registry has no connection with GitHub.

## Use it

1. Choose **AI coding tools** in the launch form, then **Yes** for **Install GitHub Copilot CLI** and wait for the notification.
2. Open a terminal in your project and run `copilot`. The first start takes a few seconds longer.
3. Type `/login`. It shows a code for a page on `github.com`, which you can open in any browser, such as the one on your own computer.

```sh
cd ~/my-project
copilot
```

You need a GitHub account with Copilot. An organization can turn the CLI off for its members.

## Good to know

- **With a persistent profile**, you stay signed in and keep your settings. They are in `~/.copilot`. Treat it like a password. The
  program itself is installed again each time.
- **It updates itself** while you use it, unless you start it with `copilot --no-auto-update`.
- **It works as your user**, so it can read and change everything in your home folder. It asks before it runs commands, unless you change that.

## For administrators

The server downloads GitHub's own package from `registry.npmjs.org`. Sessions need access to `github.com`, `api.github.com` and the servers
under `githubcopilot.com`. Leave tokens out of the workspace settings, because every user of the session can read them.
