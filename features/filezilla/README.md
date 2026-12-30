# FileZilla

[FileZilla](https://filezilla-project.org/), for files on servers.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install FileZilla**. A notification says when it is ready.

It appears in the applications menu under **Internet**.

Enter a server such as `sftp://server.example.com` at the top, with your user name and password, or keep it in the **Site Manager**. For a key,
choose **Key file** there.

Saved servers are in `~/.config/filezilla`, which a persistent profile keeps. Set a master password under **Edit → Settings → Interface → Passwords**
before you save one, because FileZilla stores passwords readable otherwise.

It comes from the package servers of Ubuntu or Debian and is installed again each time.
