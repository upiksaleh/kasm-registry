# Ubuntu Noble Core

`codeupid/kasm-core-ubuntu-noble` provides an XFCE desktop for Kasm Workspaces
1.19. Run it with Bash, or [build another image on it](https://github.com/upiksaleh/kasm-registry/blob/1.1/docs/images.md#add-an-image).
In the registry, this Bash desktop appears as **Ubuntu 24 Minimal**.
It inherits Git, Bash, sudo and XFCE Terminal from `kasmweb/core-ubuntu-noble`.
Local builds default to Kasm 1.19.0. CI pins each rolling parent by digest.

## Try the published image

Set a unique `VNC_PW` in your shell first. For a local build, replace
`:1.19.0-rolling-weekly` with `:local`. See the [release channels](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#release-channels)
for daily updates, stable releases and rollback.

```sh
docker run --rm --shm-size=512m -p 127.0.0.1:6901:6901 \
  -e VNC_PW="${VNC_PW:?Set VNC_PW first}" \
  codeupid/kasm-core-ubuntu-noble:1.19.0-rolling-weekly
```

Open [KasmVNC](https://127.0.0.1:6901/) and log in as `kasm_user` with that
password. The Linux username applies inside the desktop.

## Configure a session

Kasm starts containers as UID 1000, but the account setup needs root. Set
`"user": "root"` in **Admin → Workspaces → Edit → Docker Run Config Override (JSON)**.
The CodeUP registry entries already include it. Without it the container stops at
startup and Kasm reports an unexpected error. The desktop itself still runs as UID 1000.

To change a default, add the relevant variables. The example shows the defaults.
For a registry entry, put the object under `run_config` in `workspace.json`.
Start a new session after changing the settings.

```json
{
  "user": "root",
  "environment": {
    "CODEUP_USERNAME": "kasm-user",
    "CODEUP_SHELL": "auto",
    "CODEUP_SUDO": "false"
  }
}
```

| Variable | Default | Behavior |
| --- | --- | --- |
| `CODEUP_USERNAME` | `kasm-user` | Renames the Linux user and primary group. Start with `a-z` or `_`, then use ASCII lowercase letters, digits, underscores or hyphens. Maximum 32 characters. |
| `CODEUP_SHELL` | `auto` | Sets the login shell and session `SHELL`. `auto` picks the first shell that the image's [features](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/README.md) add, or Bash if there is none, as in this image. `zsh` or `oh-my-zsh` also needs `CODEUP_INSTALL_ZSH` or `CODEUP_INSTALL_OH_MY_ZSH`. Explicitly requesting an unavailable shell stops startup. |
| `CODEUP_OMZ_THEME` | `robbyrussell` | Theme of Oh My Zsh, in sessions that have it. |
| `CODEUP_SUDO` | `false` | Set to `true` only for trusted users. It grants passwordless root access inside the container. |
| `CODEUP_FORM_SUDO` | `false` | Set to `true` to let users turn on sudo in the [launch form](#launch-form). |
| `CODEUP_GIT_NAME`, `CODEUP_GIT_EMAIL` | Unset | Container-wide Git defaults. Existing user and repository settings take precedence. |
| `CODEUP_SSH_KEY` | Unset | Public key that can [log in with SSH](#ssh-access). In the workspace settings it opens the sessions of all users. |
| `CODEUP_FORM_SSH` | `false` | Set to `true` to let users enter their own key in the [launch form](#launch-form). |
| `CODEUP_DOTFILES` | Unset | Public `https://` address of a Git repository to [set up in the home folder](#dotfiles) of every user. An unsupported address is logged and skipped. |
| `CODEUP_REPOSITORY` | Unset | Public `https://` address of a Git repository to [clone into `~/projects`](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/repository/README.md) for every user. |
| `CODEUP_FORM_REPOSITORY` | `false` | Set to `true` to let users enter their own repository in the [launch form](#launch-form). |
| `CODEUP_FORM_DOTFILES` | `false` | Set to `true` to let users enter their own repository in the [launch form](#launch-form). |
| `CODEUP_INSTALL_<TOOL>` | `false` | Set to `true` to [install the tool](#tools-for-a-session) in every session. `<TOOL>` is the name of a [feature](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/README.md) in capitals with `_` for `-`, such as `KUBECTL`, `GITHUB_CLI` or `ZSH`. A shell for everyone is the default of `CODEUP_SHELL=auto`. |
| `CODEUP_FORM_INSTALL_<TOOL>` | `false` | Set to `true` to let users pick the tool in the [launch form](#launch-form). They pick Zsh as their shell. |
| `CODEUP_EXTRA_PACKAGES` | Unset | Names of [extra packages](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/extra-packages/README.md) of the distribution. Needs `CODEUP_INSTALL_EXTRA_PACKAGES=true`, or users who choose them. |
| `CODEUP_FORM_WAIT` | `0` | Seconds to wait for the [launch form](#launch-form) file, up to 99. |
| `TZ` | `Etc/UTC` | Time zone name, such as `Asia/Makassar`. |

With `CODEUP_USERNAME=auto`, the entrypoint reads `KASM_USER` at startup.
It drops the domain, lowercases the local part, and replaces unsupported
characters with underscores. For example, `Dev.User@example.com` becomes
`dev_user`. Missing identity, invalid names, and account conflicts stop
startup. Use a fixed name for staged sessions where assignment happens later.

## Launch form

The CodeUP registry entries include a [Kasm launch form](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/workspace-launch-form).
Users can choose a Linux username, shell, Git identity, SSH key, Git repository, dotfiles, sudo access and
[tools for the session](#tools-for-a-session) before a session starts. Every CodeUP desktop has the same choices,
whatever its image has built in. Only Ubuntu 24 Docker leaves out sudo. Administrators
[decide which ones appear](https://github.com/upiksaleh/kasm-registry/blob/1.1/docs/registry.md#session-settings).
Blank fields and **Workspace default** keep the values from Docker Run Config Override. The theme of a session that installs Oh My Zsh
has no such choice, so set its default on the **New** page, which also puts it in the form.

Kasm saves the answers in `/dockerstartup/codeup_launch_form.json`. The initializer
reads only the settings of the image's features and checks them like the variables above.

- `CODEUP_USERNAME`
- `CODEUP_SHELL`, with `zsh` only when the image has it or the administrator lets the session install it. Older forms can still
  send `oh-my-zsh`, which installs Oh My Zsh and uses Zsh
- `CODEUP_OMZ_THEME`
- `CODEUP_GIT_NAME`
- `CODEUP_GIT_EMAIL`
- `CODEUP_SSH_KEY`, only when the administrator sets `CODEUP_FORM_SSH=true`
- `CODEUP_REPOSITORY`, only when the administrator sets `CODEUP_FORM_REPOSITORY=true`
- `CODEUP_DOTFILES`, only when the administrator sets `CODEUP_FORM_DOTFILES=true`
- `CODEUP_SUDO`, only when the administrator sets `CODEUP_FORM_SUDO=true`
- `CODEUP_INSTALL_<TOOL>`, only when the administrator sets `CODEUP_FORM_INSTALL_<TOOL>=true`
- `CODEUP_EXTRA_PACKAGES`, only when the administrator sets `CODEUP_FORM_INSTALL_EXTRA_PACKAGES=true`

Other keys are ignored. The form also rejects names that appear in a sudo rule, such as
`admin`. A rejected answer is logged and the workspace value is used. Without the
file, or with a damaged one, the session starts with the workspace settings.

The CodeUP registry entries set `CODEUP_FORM_SUDO=true`, so every user of the workspace
can choose root access inside their own container. The answer defaults to **Disabled**.
To take the choice away, remove `CODEUP_FORM_SUDO` from Docker Run Config Override and
delete the `CODEUP_SUDO` field from **Launch Config**. `CODEUP_SUDO` then applies to everyone.

They also set `CODEUP_FORM_DOTFILES=true`, `CODEUP_FORM_REPOSITORY=true` and `CODEUP_FORM_SSH=true`. To stop users from entering a repository or an SSH key,
remove the variable and delete the `CODEUP_DOTFILES` or `CODEUP_SSH_KEY` field in the same way.

If answers never apply, first check that the workspace's image tag
[supports the setting](https://github.com/upiksaleh/kasm-registry/blob/1.1/docs/registry.md#session-settings).
Then check the container log for `codeup-init`. When it shows no message about the form, the file may arrive after startup. Set `CODEUP_FORM_WAIT`
to `10` to wait for it. To fix the settings for all users, clear **Launch Config**
in the workspace.

## SSH access

Paste your public key in the launch form to log in to the session with SSH as the desktop user. Without a key, no SSH server
starts. Passwords and root logins are off. A notification shows when SSH is on.

The session listens on port 22, but other computers need a way to reach it.
[The SSH guide](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/ssh/README.md#reach-the-session-from-outside) describes Tailscale, a network with an address for each
session, and a fixed port. It also explains [what administrators should know](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/ssh/README.md#for-administrators), such as that SSH copies
files whatever Kasm allows.

## Dotfiles

Enter a public repository such as `https://github.com/you/dotfiles` in the launch form.
After the desktop starts, the session downloads it to `~/.dotfiles` and sets it up in the
background. A notification says when it is ready or what went wrong. Open a new terminal to
use the new settings. Details are in `~/.dotfiles.log`.

The rules follow [GitHub Codespaces](https://docs.github.com/en/codespaces/setting-your-user-preferences/personalizing-github-codespaces-for-your-account#dotfiles),
so most repositories work unchanged:

1. The first of these scripts that exists runs from `~/.dotfiles`: `install.sh`, `install`,
   `bootstrap.sh`, `bootstrap`, `script/bootstrap`, `setup.sh`, `setup`, `script/setup`.
2. Without a script, files and folders whose names start with a dot are linked into the home
   folder. Existing folders such as `~/.config` are merged. `.git`, `.github` and `.gitmodules`
   are left out.

**Access.** The repository and its script run as the desktop user, never as root. A script can use
`sudo` only in a session with sudo turned on. It cannot ask questions, because it has no
terminal. Use only a repository you trust, since its code can read everything in your profile.

**Addresses.** Only `https://` works, without a username, password, token or query. Kasm stores form
answers, so never put a secret in one. Private repositories are not supported.

**Existing files.** Links never overwrite a file. The previous one moves to
`~/.dotfiles-backup/<time>`. A script can overwrite files, so the session first copies the dotfiles
directly in the home folder, up to 1 MB each, and keeps those the script changed. It does not copy
files inside folders such as `~/.config`.

**Persistent profiles.** Later sessions update `~/.dotfiles` and run the setup again only when the
repository has a new commit or the last setup failed. Write scripts so they can run twice. Local
changes stay, and an update that conflicts with them is skipped. If `~/.dotfiles` already holds
another repository, nothing changes until you rename it.

**Limits.** The download stops after 5 minutes or when a file exceeds 1 GB, and the script stops after
10 minutes. The desktop stays usable in each case.

In a session with Oh My Zsh, a `.zshrc` that loads `~/.oh-my-zsh` gets a link to the session's copy
unless your script installs its own. Your `.zshrc` then sets the theme, not the launch form.

## Tools for a session

Users can add Zsh, Oh My Zsh and the tools below when they start a session, without a separate image. Installation starts once the desktop is open and runs in the background. A notification says which tools are ready. If one
fails, the desktop and the other tools still work, and `/var/lib/codeup-features` holds its log.

| Group in the form | Tools |
| --- | --- |
| Everyday tools | Basic tools such as jq, unzip and tmux, network tools, database clients, GitHub CLI, lazygit, Neovim, Starship |
| Languages | Build tools for C and C++, Go, Java, mise, Node.js, PHP, uv for Python |
| Kubernetes | Helm, Helmfile, k9s, kubectl, kubectx, Stern |
| Infrastructure | age, Ansible, OpenTofu, rclone, restic, SOPS, Terraform, Terragrunt, TFLint, Trivy |
| AI coding tools | Claude Code, Codex CLI, GitHub Copilot CLI, OpenCode |
| Networks and tunnels | cloudflared, NetBird, Tailscale |
| Desktop apps | DBeaver, FileZilla, Firefox, KeePassXC, LibreOffice, Remmina, VSCodium |

Choose **Choose tools** for a group to see its tools. Going back to **None** drops what you picked there.

- **Each session installs them again**, even with a persistent profile. The tools live in the container, not in the home folder.
- **The server needs internet access** to `get.helm.sh`, `dl.k8s.io`, `releases.hashicorp.com`, `github.com`,
  `codeload.github.com`, `pypi.org`, `files.pythonhosted.org`, `registry.npmjs.org`, `nodejs.org`, `proxy.golang.org`, `ppa.launchpadcontent.net`, `pkgs.tailscale.com` and the package servers of
  Ubuntu or Debian, whichever the picked tools need. Each
  tool has 10 minutes.
- **Versions are fixed** by the image and checked against a checksum. Zsh, the basic and network tools, the database clients, PHP, Java, the build tools and most desktop apps come from Ubuntu or Debian, whose signature APT checks.
  Users can pick only the tools listed here and need no sudo.
- **Dotfiles wait for the tools**, so an install script can use them.

In the registry, every CodeUP desktop offers all of them. To take one away or give it to everyone, use the entry's
[New page](https://github.com/upiksaleh/kasm-registry/blob/1.1/docs/registry.md#session-settings).
A tool that is [built into an image](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/README.md#let-users-pick-a-feature)
is not offered.

### Zsh and Oh My Zsh

Users pick Zsh as their **Shell**. Oh My Zsh has a field of its own, followed by its theme. It includes Zsh and uses it for new
terminals, unless the user chooses Bash. Zsh is a download of 10 to 15 MB, and Oh My Zsh adds 4 MB.
A terminal that opens before the shell is ready says so and continues with it. Press Ctrl+C to use Bash instead. If the
installation fails, terminals open with Bash and a notification says so.

A persistent profile keeps its `~/.zshrc`. In a session without Oh My Zsh, it falls back to the defaults of plain Zsh.
A `~/.zshrc` that still has those defaults changes to the ones of Oh My Zsh in a session that has it. Any other file stays as it is.

## Private networks and tunnels

Tailscale, NetBird and cloudflared connect a session to other networks. They work with Kasm's default container
privileges and without sudo. Users sign in inside the session, so no key goes into the form or the catalog.

### Tailscale

1. Run `tailscale up` in a terminal. It shows a link.
2. Open the link in any browser, such as the one on your own computer, and approve the session.
3. Send a program's traffic through the proxy at `127.0.0.2:1055`, which accepts SOCKS5 and HTTP.

   ```bash
   tailscale status
   curl --proxy socks5h://127.0.0.2:1055 http://my-server:8080
   HTTPS_PROXY=socks5://127.0.0.2:1055 kubectl get pods
   ssh -o ProxyCommand='tailscale nc %h %p' me@my-server
   ```

Add `--accept-routes` to `tailscale up` for networks behind a subnet router, and `--login-server` for your own server.
Machines that your tailnet's access rules let in can reach the ports of the session. Add `--shields-up` to block them.

### NetBird

1. Run `netbird up` in a terminal, with `--management-url https://netbird.example.com` for your own server. It shows a
   link with a code.
2. Open the link in any browser and approve the session.
3. Send a program's traffic through the SOCKS5 proxy at `127.0.0.2:1080`. Use IP addresses, because NetBird names do not
   work in this mode.

   ```bash
   netbird status --detail
   curl --proxy socks5h://127.0.0.2:1080 http://100.92.10.20:8080
   ```

Other NetBird machines cannot open connections to the session.

### cloudflared

- **Share a port:** `cloudflared tunnel --url http://localhost:3000` prints a temporary public address. Anyone with the
  address can open it until you stop the command with Ctrl+C.
- **Use your own tunnel:** `cloudflared tunnel login`, then create and run it as in
  [Cloudflare's guide](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/).
- **Open an app behind Access:** `cloudflared access tcp --hostname app.example.com --url localhost:5432`.

### Limits

- **Only programs that use the proxy reach the private network.** Full mode needs a network device and `NET_ADMIN`, which
  Kasm does not give a container by default. `ping` does not work either, so use `tailscale ping`.
- **Sign-ins follow the profile.** With a persistent profile, the next session with the tool connects on its own, and the
  profile holds the key of that machine. Use such a profile in one session at a time. Without one, Tailscale treats the session as an
  ephemeral machine and removes it within about an hour. For NetBird, run
  `netbird logout` before you end such a session, or remove the machine in the dashboard.
- **Keep keys in files.** If you use a key instead of the link, `tailscale up --auth-key=file:key.txt` and
  `netbird up --setup-key-file key.txt` keep it out of the process list.
- **The services run as the desktop user.** SSH or file sharing that a user turns on has that user's rights, never root's.
- **Logs** are in `/run/tailscale` and `/run/netbird`.

A tunnel can open a session to people outside, and outside networks to the session. Administrators who do not want that set the
tool to **Off** on the **New** page. That only removes the offer. Users can still download programs themselves, so
enforce a ban in the network's firewall.

## Session and profile behavior

Keep the entrypoint and run the container as root. The root-owned initializer
`/opt/codeup-kasm/bin/codeup-init` runs as root with the `start.sh` of each
[feature](https://github.com/upiksaleh/kasm-registry/blob/1.1/features/README.md#session-scripts), then switches to UID/GID
`1000:1000` before handing off to Kasm in `/dockerstartup`. Only the installer of
[picked tools](#tools-for-a-session) stays root in the background until it is done. Keep profile
mounts outside `/opt/codeup-kasm`. The home directory
stays at `/home/kasm-user` for every username. Give each Kasm user a separate
profile and make it writable by UID 1000. Renaming the account does not
isolate shared files. After a rename, `kasm-user` stays as an alias of the same
account for Kasm's session scripts.

Docker Exec commands also run as root unless they name a user. Set `"user": "1000"`
on commands in **Docker Exec Config** that should run as the desktop user. For shell access use
`docker exec -it --user 1000 --workdir /home/kasm-user <container> bash`.
Avoid a systemd entrypoint.

New profiles get a **Ctrl+Alt+T** shortcut for the preferred XFCE terminal.
The default Bash prompt displays the Linux account name. Existing profiles
with a `.bashrc` keep their own prompt. If that file fails or exits when Kasm loads it at
startup, the desktop starts without it. When migrating from the
earlier core, remove any `CODEUP_SHELL=fish` or `CODEUP_SHELL=zsh` override
or choose a workspace with that shell installed.
Keep personal email addresses and credentials out of public metadata.

## Test locally

From the repository root, run the [build and test commands](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#build-docker-images).
