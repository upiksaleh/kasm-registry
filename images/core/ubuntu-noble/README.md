# Ubuntu Noble Core

`codeupid/kasm-core-ubuntu-noble` provides an XFCE desktop for Kasm Workspaces
1.19. Run it with Bash or extend it to build a
[Desktop workspace](https://github.com/upiksaleh/kasm-registry/tree/1.1/images/workspaces/desktop).
In the registry, this Bash desktop appears as **Ubuntu Noble (Minimal)**.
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

The image starts with the Linux account `kasm-user` and requires no overrides.
To change a default, set only the relevant variables in **Admin → Workspaces →
Edit → Docker Run Config Override (JSON)**. The example shows the defaults.
For a registry entry, put the object under `run_config` in `workspace.json`.
Start a new session after changing the settings.

```json
{
  "environment": {
    "CODEUP_USERNAME": "kasm-user",
    "CODEUP_SHELL": "bash",
    "CODEUP_SUDO": "false"
  }
}
```

| Variable | Default | Behavior |
| --- | --- | --- |
| `CODEUP_USERNAME` | `kasm-user` | Renames the Linux user and primary group. Start with `a-z` or `_`, then use ASCII lowercase letters, digits, underscores or hyphens. Maximum 32 characters. |
| `CODEUP_SHELL` | `bash` | Sets the login shell and session `SHELL`. The core defaults to Bash. `auto` tries Zsh, Fish and Bash in that order. Explicitly requesting an unavailable shell stops startup. |
| `CODEUP_SUDO` | `false` | Set to `true` only for trusted users. It grants passwordless root access inside the container. |
| `CODEUP_GIT_NAME`, `CODEUP_GIT_EMAIL` | Unset | Container-wide Git defaults. Existing user and repository settings take precedence. |
| `CODEUP_FORM_WAIT` | `0` | Seconds to wait for the [launch form](#launch-form) file, up to 99. |
| `TZ` | `Etc/UTC` | Time zone name, such as `Asia/Makassar`. |

With `CODEUP_USERNAME=auto`, the entrypoint reads `KASM_USER` at startup.
It drops the domain, lowercases the local part, and replaces unsupported
characters with underscores. For example, `Dev.User@example.com` becomes
`dev_user`. Missing identity, invalid names, and account conflicts stop
startup. Use a fixed name for staged sessions where assignment happens later.

## Launch form

The CodeUP registry entries include a [Kasm launch form](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/workspace-launch-form).
Users can choose a Linux username, Git name and Git email before a session starts.
The Zsh desktops add the shell, and the Oh My Zsh desktop adds the theme.
Blank fields and **Workspace default** keep the values from Docker Run Config Override.

Kasm saves the answers in `/dockerstartup/codeup_launch_form.json`. The initializer
reads only these five keys and checks them like the variables above.

- `CODEUP_USERNAME`
- `CODEUP_SHELL`
- `CODEUP_OMZ_THEME`
- `CODEUP_GIT_NAME`
- `CODEUP_GIT_EMAIL`

`CODEUP_SUDO` stays with the administrator. Other keys are ignored. The form also
rejects names that appear in a sudo rule, such as `admin`. A rejected answer is
logged and the workspace value is used. Without the file, or with a damaged one,
the session starts with the workspace settings.

If answers never apply, check the container log for `codeup-init`. When it shows no
message about the form, the file may arrive after startup. Set `CODEUP_FORM_WAIT`
to `10` to wait for it. To fix the settings for all users, clear **Launch Config**
in the workspace.

## Session and profile behavior

Keep the image's user and entrypoint defaults. The root-owned initializer
`/opt/codeup-kasm/bin/codeup-init` runs as root, then switches to UID/GID
`1000:1000` before handing off to Kasm in `/dockerstartup`. Keep profile
mounts outside `/opt/codeup-kasm`. The home directory
stays at `/home/kasm-user` for every username. Give each Kasm user a separate
profile and make it writable by UID 1000. Renaming the account does not
isolate shared files.

The image's Docker user is root. Set `"user": "1000"` on individual Docker
Exec commands that should run as the desktop user. For shell access use
`docker exec -it --user 1000 --workdir /home/kasm-user <container> bash`.
Avoid overriding the Docker Run user or using a systemd entrypoint.

New profiles get a **Ctrl+Alt+T** shortcut for the preferred XFCE terminal.
The default Bash prompt displays the Linux account name. Existing profiles
with a `.bashrc` keep their own prompt. When migrating from the
earlier core, remove any `CODEUP_SHELL=fish` or `CODEUP_SHELL=zsh` override
or choose a workspace with that shell installed.
Keep personal email addresses and credentials out of public metadata.

## Test locally

From the repository root, run the [build and test commands](https://github.com/upiksaleh/kasm-registry/blob/1.1/README.md#build-docker-images).
