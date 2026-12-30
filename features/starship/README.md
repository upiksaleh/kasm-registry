# Starship

[Starship](https://starship.rs/) is a prompt that shows what matters in the current folder, such as the Git branch, the version of
Node.js or the Terraform workspace.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install Starship**. A notification says when it is ready.

Open a new terminal. Bash and Zsh use it right away, without a line in `~/.bashrc` or `~/.zshrc`. It also replaces the theme of
[Oh My Zsh](../oh-my-zsh/README.md).

Settings go in `~/.config/starship.toml`, which a persistent profile and your [dotfiles](../dotfiles/README.md) keep.

```sh
mkdir -p ~/.config
starship preset plain-text-symbols -o ~/.config/starship.toml
```

- **The plain preset** above fits the fonts of the desktop. Presets with icons need a Nerd Font, or their icons show as boxes.
- **To show the Kubernetes cluster**, add `[kubernetes]` with `disabled = false` below it.

The server downloads Starship from `github.com`. It is installed again each time.
