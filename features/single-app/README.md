# Single App

A desktop that shows one app, like Kasm's images with one app. [Codex Desktop](../codex-desktop/README.md) and
[Claude Desktop](../claude-desktop/README.md) use it.

- **The app fills the screen.** There is no panel, no desktop icons and no menu. If you close or minimize the app, it opens again.
- **Firefox** opens the pages of the app, such as the one for signing in. Close it with **Ctrl+Q**.
- **Ctrl+Alt+T** opens a terminal.
- **Each session downloads the app from its maker**, because the makers do not allow others to distribute it. A window shows that it is
  busy. If the download fails, it offers another try. The log is in `/run/codeup-app/install.log`.
- **The keyring has no password**, so the app can store secrets without asking for one more password.

The app starts with `--no-sandbox` when Docker blocks the isolation that it has for web content, and with that isolation when
[**Sandbox of desktop apps**](../../docs/registry.md) is **Allowed**.

## Add another app

Create a feature with `"depends": ["single-app"]` and an `install.sh` that adds these. [`codex-desktop`](../codex-desktop/) is an example.

| File in the image | Purpose |
| --- | --- |
| `/opt/codeup-kasm/app.conf` | Name and maker of the app, its installer, its program in `/usr/bin` and the name of its process |
| `/opt/codeup-kasm/bin/<installer>` | Installs the app as root. It must work a second time after it failed |
| `/usr/local/bin/<program>` | Link to `/opt/codeup-kasm/bin/open-app`, which decides about `--no-sandbox` |

If the app takes links of its own, such as `codex://`, add them to `/etc/xdg/mimeapps.list`. It works on Ubuntu 24.04 with XFCE only.
