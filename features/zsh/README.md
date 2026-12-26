# Zsh

Zsh as the shell of new terminals, with the recommended defaults of Ubuntu and Debian for new users.

## Use it

Choose **Zsh** under **Shell** in the launch form. In an image that has Zsh, it is already the default, and **Bash** is the other choice.
If the image does not have it, the session installs it once the desktop is open. That is a download of 10 to 15 MB from the package
servers of Ubuntu or Debian.

- **A terminal that opens too early** says that Zsh is on its way and continues with it. Press Ctrl+C to use Bash instead.
- **If the installation fails**, terminals open with Bash and a notification says so.

For a prompt with themes and Git information, choose [Oh My Zsh](../oh-my-zsh/README.md) instead.

## Your settings

Your own settings go in `~/.zshrc`. A persistent profile keeps that file. If it still holds the unchanged defaults, it moves on to those of
Oh My Zsh in a session that has it. Any other file stays as it is.

## For administrators

**Everyone** on the **New** page installs Zsh in every session and makes it the default, unless **Shell** names another one. A server
without internet access needs an image that has Zsh built in.
