# Codex Desktop

The **Codex Desktop** workspace shows only OpenAI's Codex app, like Kasm's images with one app. OpenAI calls the package
[ChatGPT desktop app](https://learn.chatgpt.com/docs/linux/linux-app), and its Linux version is a preview.

**This workspace is experimental** and has no connection with OpenAI.

## Start a session

1. The session downloads the newest version from OpenAI. A window shows that it is busy, then the app opens.
2. Choose **Continue to sign in**. Firefox opens with OpenAI's sign-in page.
3. After signing in, Firefox asks to open a `codex` link with ChatGPT. Choose **Open Link** to return to the app.

If you close the app, it opens again. Close Firefox with **Ctrl+Q**. **Ctrl+Alt+T** opens a terminal.

## Keep the sign-in

Turn on a [persistent profile](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/persistent_data/persistent_profiles)
in Kasm. The sign-in, settings and projects are in the home folder, so without one every session starts empty.

| Folder | Content |
| --- | --- |
| `~/.codex` | Sign-in and settings, shared with the Codex command line. Treat it like a password |
| `~/.config/Codex` | Data of the app window |
| `~/.cache/codex-runtimes` | Tools that the app downloads, reported to be about 1.7 GB |

## What else is in the image

| Program | Why |
| --- | --- |
| Firefox | OpenAI's sign-in needs a browser that can open `codex://` links |
| `xdg-utils` | The app uses it to open the browser |
| Keyring without a password | The app can store secrets without asking for one more password |
| Git, SSH, file manager and terminal | Already in the base, for projects |

The app brings its own editor view and terminal, so there is no other editor.

## Download at the start

The app is not in the image, because [OpenAI's terms](https://openai.com/policies/service-terms/) do not allow redistributing its
software. The session needs access to `persistent.oaistatic.com`, OpenAI's sign-in and API, and Ubuntu's package servers. If the
download fails, a window offers another try. The log is in `/run/codeup-codex/install.log`.

To start faster, build an image for your own server and keep it private.

```dockerfile
FROM codeupid/codex-desktop:1.19.0-rolling-weekly
USER root
RUN /opt/codeup-kasm/bin/install-codex
```

This image keeps its version until you build it again.

## Isolation

- **The app** isolates web content with user namespaces, which Docker blocks by default. Then it starts with `--no-sandbox`, as Kasm's own
  images do, and the container is the only border. If the workspace allows namespaces, the app uses its isolation by itself.
- **Commands that Codex runs** have a sandbox of their own, which needs the same permission and often more on an Ubuntu server.
  Where it does not work, Codex says so. You can approve its commands or give it full access to the session.
- **Shared memory:** `"shm_size": "1g"` in **Docker Run Config Override** helps with many windows.
