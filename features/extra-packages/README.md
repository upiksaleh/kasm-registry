# Extra packages

Installs any package of Ubuntu or Debian for one session, without sudo and without a new image.

**It is off in the catalog.** An administrator [turns it on](#for-administrators) for the users they trust.

## Use it

1. Choose **Yes** for **Install Extra packages** in the launch form.
2. Enter the names in **Extra packages**, such as `gimp sqlitebrowser`. Spaces or commas separate them.

A notification says when they are ready. If a name is wrong, none of them is installed, and `/var/lib/codeup-features/extra-packages.log`
says which one.

- **Find names** on [packages.ubuntu.com](https://packages.ubuntu.com/), or on [packages.debian.org](https://packages.debian.org/) for KasmOS.
  `apt-cache policy <name>` in a session works too.
- **On Ubuntu**, packages from `main` and `universe` work. Some there, such as `chromium`, only load a snap, which does not run in a session.
- **Each session installs them again**, so a long list takes a while. All of them together have 10 minutes.
- **A package that would remove another one** is not installed.

## For administrators

Turn it on in the **Features** tab of the **New** page. **Users choose** adds both fields to the launch form. With **Everyone**, each session installs the
names that you enter under **Extra Packages** in the **Defaults** tab, and users cannot change them.

**Whoever chooses packages can become root in the session.** Root installs them, and some packages bring programs that run as root. Give the choice only
to users who may also have [sudo](../sudo/README.md). They get no more access to the server than sudo gives them, because the container stays the same.
The [Docker](../docker/README.md) desktop never offers it, because root in that container could take over the server.

APT checks the signature of each package. The session needs access to the package servers of Ubuntu or Debian.

To offer it in your own catalog, name it in the [list of features](../../docs/registry.md#session-settings) of an entry.
