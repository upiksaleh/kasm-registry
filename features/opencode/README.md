# OpenCode

[OpenCode](https://opencode.ai/) is an open source coding agent for the terminal that works with the AI provider of your choice. This
registry has no connection with its makers.

## Use it

1. Choose **AI coding tools** in the launch form, then **Yes** for **Install OpenCode** and wait for the notification.
2. Open a terminal and choose your provider with `opencode auth login`. Most ask for an API key.
3. Run `opencode` in your project.

```sh
cd ~/my-project
opencode
```

## Good to know

- **With a persistent profile**, you stay signed in and keep your history. They are in `~/.local/share/opencode`. Treat that folder like a
  password. Settings are in `~/.config/opencode`. The program itself is installed again each time.
- **It works as your user**, so it can read and change everything in your home folder.
- **What you type and the files it reads** go to the provider that you choose.

## For administrators

The server downloads OpenCode from `github.com`. Sessions need access to the chosen provider. Leave API keys out of the workspace settings,
because every user of the session can read them.
