# Codex Desktop

The **Codex Desktop** workspace shows only OpenAI's Codex app, like Kasm's images with one app. OpenAI calls the package
[ChatGPT desktop app](https://learn.chatgpt.com/docs/linux/linux-app), and its Linux version is a preview.

**This workspace is experimental** and has no connection with OpenAI.

## Start a session

1. The session downloads the newest version from OpenAI, about 540 MB. A window shows that it is busy, then the app opens.
2. Choose **Continue to sign in**. Firefox opens with OpenAI's sign-in page. **Sign in another way** takes an API key instead.
3. After signing in, the app comes back to the front by itself.

Sign in with the Firefox of the session. OpenAI's page returns to an address inside the session (`127.0.0.1:1455`), which the browser on
your own computer cannot reach.

If you close or minimize the app, it opens again. Close Firefox with **Ctrl+Q**. **Ctrl+Alt+T** opens a terminal.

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
| Firefox | OpenAI's sign-in needs a browser in the same session |
| `xdg-utils` | The app uses it to open the browser |
| Keyring without a password | The app can store secrets without asking for one more password |
| Git, SSH, file manager and terminal | Already in the base, for projects |

The app brings its own editor view and terminal, so there is no other editor.

## Download at the start

The app takes about 1.7 GB in each session. It is not in the image, because
[OpenAI's terms](https://openai.com/policies/service-terms/) do not allow redistributing its software. The session needs access to
`persistent.oaistatic.com`, OpenAI's sign-in and API, and Ubuntu's package servers. If the download fails, a window offers another try.
The log is in `/run/codeup-codex/install.log`.

To start faster, build an image for your own server and keep it private.

```dockerfile
FROM codeupid/codex-desktop:1.19.0-rolling-weekly
USER root
RUN /opt/codeup-kasm/bin/install-codex
```

This image keeps its version until you build it again.

## Isolation

- **The app** isolates web content with user namespaces, which Docker blocks by default. Then it starts with `--no-sandbox`, as Kasm's own
  images do, and the container is the only border. With [**Sandbox of desktop apps**](../../docs/registry.md) set to **Allowed** on the
  **New** page, the app uses its isolation by itself, but Docker's own filter is off.
- **Commands that Codex runs** have a sandbox of their own, which needs the same permission. It does not start with Docker's default
  filter and works with **Allowed**, unless the server itself refuses user namespaces, as Ubuntu's AppArmor can. To test it, open a
  terminal and run `/usr/lib/chatgpt/resources/codex sandbox -- true`, which prints nothing when it works.
