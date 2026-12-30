# Claude Code

Anthropic's [coding agent](https://code.claude.com/docs/en/overview) for the terminal. This registry has no connection with Anthropic.

## Use it

1. Choose **AI coding tools** in the launch form, then **Yes** for **Install Claude Code** and wait for the notification.
2. Open a terminal in your project and run `claude`.
3. Choose how to sign in. You need your own paid Claude plan or a Claude Console account. The free plan does not include Claude Code.
4. If no browser opens, press `c` to copy the link and open it in any browser, such as the one on your own computer. Paste the code
   that the page shows into the terminal.

```sh
cd ~/my-project
claude
```

## Good to know

- **With a persistent profile**, you stay signed in and keep your settings and history. They are in `~/.claude` and `~/.claude.json`.
  Treat them like a password. The program itself is installed again each time.
- **The download** is about 170 MB and takes 350 MB in the session. Anthropic recommends at least 4 GB of memory.
- **The version is fixed**, so updates in the background are off. To use the newest one, run Anthropic's own installer from
  [its guide](https://code.claude.com/docs/en/setup) and start `~/.local/bin/claude`. A persistent profile keeps it.
- **It works as your user**, so it can read and change everything in your home folder. It asks before it runs commands, unless you
  change that.

## For administrators

- The server downloads Anthropic's own package from `registry.npmjs.org`. Sessions need access to `api.anthropic.com`,
  `claude.ai` and `platform.claude.com`.
- **Leave API keys out of the workspace settings**, because every user of the session can read them.
- The images here do not contain Claude Code. Before you build it into one for others, read
  [Anthropic's conditions](https://code.claude.com/docs/en/legal-and-compliance).
- The updates are turned off in `/etc/claude-code/managed-settings.d/codeup.json`. Put your own rules in another file there.
