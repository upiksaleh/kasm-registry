# Claude Desktop

The **Claude Desktop** workspace shows only Anthropic's Claude app, like Kasm's images with one app. Its
[Linux version](https://code.claude.com/docs/en/desktop-linux) is a beta for Ubuntu and Debian on amd64 and arm64.

**This workspace is experimental** and has no connection with Anthropic.

## Start a session

1. The session downloads the newest version from Anthropic, about 230 MB with what it needs. A window shows that it is busy, then the app opens.
2. Choose **Get started** and sign in with your email or with Google. **Use your Claude API (Console) account** is for the API.

Links open in the Firefox of the session. If a sign-in page or a link in an email has to return to the app, open it there. It returns
with a `claude://` link, which the browser on your own computer cannot pass on to the session.

[Single App](../single-app/README.md) explains how the app fills the screen and comes back when it is closed.

## What works

| Part of the app | In this workspace |
| --- | --- |
| Chat | Yes, by Anthropic's guide. Not tested with an account yet |
| Claude Code | The same. It works on files in the session, with Git from the image |
| Cowork | Not by default. It runs a virtual machine, which [needs `/dev/kvm`](https://code.claude.com/docs/en/desktop-linux#cowork-requirements), `/dev/vhost-vsock` and QEMU. Kasm gives a session none of these |
| Computer use | No. Anthropic does not offer it on Linux yet |

## Keep the sign-in

Turn on a [persistent profile](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/persistent_data/persistent_profiles)
in Kasm. The sign-in, settings and projects are in the home folder, so without one every session starts empty. The app keeps the
sign-in with the keyring of the session, which has no password. Treat the home folder like a password.

## Download at the start

The app is not in the image, because [Anthropic's terms](https://www.anthropic.com/legal/consumer-terms) give no right to distribute it.
The session needs access to `downloads.claude.ai`, Anthropic's sign-in and API, and Ubuntu's package servers. APT checks the app against
Anthropic's signing key.

To start faster, build an image for your own server and keep it private.

```dockerfile
FROM codeupid/claude-desktop:1.19.0-rolling-weekly
USER root
RUN /opt/codeup-kasm/bin/install-claude
```

This image keeps its version until you build it again.

## Isolation

- **The app** starts with `--no-sandbox` when Docker blocks its isolation of web content, as Kasm's own images do, and the container is the
  only border. With [**Sandbox of desktop apps**](../../docs/registry.md) set to **Allowed** on the **New** page, the app uses its
  isolation by itself, but Docker's own filter is off.
- **Commands that Claude Code runs** can have a [sandbox of their own](https://code.claude.com/docs/en/sandboxing), which uses `bwrap`. That
  program does not start with Docker's default filter and works with **Allowed**, unless the server itself refuses user namespaces, as
  Ubuntu's AppArmor can.
