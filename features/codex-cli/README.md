# Codex CLI

OpenAI's [coding agent](https://learn.chatgpt.com/docs/codex/cli) for the terminal. This registry has no connection with OpenAI. For the
app with windows, see [Codex Desktop](../codex-desktop/README.md).

## Use it

1. Choose **AI coding tools** in the launch form, then **Yes** for **Install Codex CLI** and wait for the notification.
2. Open a terminal in your project and run `codex`.
3. Choose **Sign in with Device Code**. It shows a link and a code for any browser, such as the one on your own computer. OpenAI may ask
   you to allow device codes in the security settings of ChatGPT first.

```sh
cd ~/my-project
codex
```

**Sign in with ChatGPT** works only with a browser inside the session, because the page returns to `127.0.0.1:1455` there.
**Sign in another way** takes an API key.

## If every command fails

Codex runs commands in a sandbox of its own. Docker blocks it by default, and Codex shows
`bwrap: No permissions to create new namespace`. There are two ways out.

- **Without the sandbox**, commands can change everything in the session, and the container is the only border.

  ```sh
  codex --sandbox danger-full-access
  ```

- **With the sandbox**, an administrator sets [**Sandbox of desktop apps**](../../docs/registry.md) to **Allowed** on the **New** page.
  This turns Docker's own filter off. It does not help on a server with AppArmor, such as Ubuntu.

Run `codex sandbox -- true` to test it. It prints nothing when the sandbox works.

## Good to know

- **With a persistent profile**, you stay signed in and keep your settings and history. They are in `~/.codex`, which Codex Desktop uses
  too. Treat it like a password. The program itself is installed again each time.
- **The download** is about 165 MB and takes 420 MB in the session.
- **The version is fixed.** Codex may say that a newer one exists. You can ignore that.

## For administrators

The server downloads OpenAI's own package from `registry.npmjs.org`. Sessions need access to `chatgpt.com`, `auth.openai.com` and, with an
API key, `api.openai.com`. Leave API keys out of the workspace settings, because every user of the session can read them.
