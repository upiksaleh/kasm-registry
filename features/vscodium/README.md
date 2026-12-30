# VSCodium

[VSCodium](https://vscodium.com/) is Visual Studio Code from the same source code, without Microsoft's tracking and license.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install VSCodium**. A notification says when it is ready.

It appears in the applications menu under **Development**. In a terminal, `codium` opens a file or folder.

```sh
codium ~/project
codium --install-extension redhat.ansible
```

- **Extensions** come from [Open VSX](https://open-vsx.org/), not from Microsoft's marketplace. Some are missing there, such as Pylance and the
  remote ones of Microsoft.
- **Settings and extensions** are in `~/.config/VSCodium` and `~/.vscode-oss`, which a persistent profile keeps.
- **Secrets** that extensions save, such as sign-ins, are in the profile without strong encryption, because the session has no keyring. Do not share
  such a profile.

Docker blocks the sandbox that the editor has for web content, so it starts without it, as Kasm's own images do. Administrators can choose
[**Allowed** under **Sandbox of desktop apps**](../../docs/registry.md#session-settings) to give it back.

The server downloads VSCodium from `github.com`, about 150 MB, and packages that it needs from Ubuntu or Debian. It is installed again each time.
