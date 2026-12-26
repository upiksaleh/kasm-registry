# Oh My Zsh

[Oh My Zsh](https://ohmyz.sh/) with the Git plugin and a theme of your choice. It includes [Zsh](../zsh/README.md).

## Use it

Set **Install Oh My Zsh** to **Yes** in the launch form and choose a theme below it. The session installs it once the desktop is open. It
adds 4 MB to the download of Zsh. Terminals wait for it as they do for Zsh. An image that has it built in asks only for the theme.

New terminals then use Zsh. If you choose **Bash** under **Shell**, they stay with Bash, and `zsh` starts Zsh with Oh My Zsh.

The form lists some of the bundled themes, and `robbyrussell` is the default. Administrators can enter
[any bundled theme](https://github.com/ohmyzsh/ohmyzsh/wiki/Themes) on the **New** page.

## Your settings

- **Plugins and the theme** are in `~/.zshrc`, which a persistent profile keeps. The theme of the form counts as long as that file uses
  the line that came with it.
- **Your dotfiles** can load `~/.oh-my-zsh` as usual. It becomes a link to the copy in the session, unless your script installs its own.
  Your `.zshrc` then sets the theme.
- **Without Oh My Zsh**, a session with the same profile falls back to the defaults of plain Zsh.

Updates come with the image, so Oh My Zsh does not update itself.
