# KeePassXC

[KeePassXC](https://keepassxc.org/docs/), for passwords in one encrypted file.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install KeePassXC**. A notification says when it is ready.

It appears in the applications menu under **Accessories**.

Open a `.kdbx` file, or create one with **Create Database**. KeePassXC works with files from KeePass too.

**Keep the file outside the session**, such as in a persistent profile or with [rclone](../rclone/README.md). A session without a persistent
profile deletes it at the end. `keepassxc-cli` does the same in the terminal.

It comes from the package servers of Ubuntu or Debian and is installed again each time.
