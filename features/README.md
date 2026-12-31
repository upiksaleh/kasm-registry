# Features

A feature adds one thing to a desktop image, such as a shell, a command-line tool or a choice
in the launch form. Everything about it lives in `features/<name>/`. Each image names its features in
[`features.txt`](../images/kasm-core-ubuntu-noble/features.txt). An [image built on another one](../docs/images.md#add-an-image)
of this repository also has the features of that image.
A session can also [add features](#let-users-pick-a-feature) that its image does not have. So images differ only in what is
ready from the start.

| Feature | Category | Adds |
| --- | --- | --- |
| [`git`](git/) | personal | Name and email for Git commits |
| [`dotfiles`](dotfiles/) | personal | A user's dotfiles repository |
| [`ssh`](ssh/) | access | [SSH login](ssh/README.md) with the user's own key |
| [`repository`](repository/) | personal | A [Git repository](repository/README.md) to work on |
| [`extra-packages`](extra-packages/) | personal | [Any package](extra-packages/README.md) of Ubuntu or Debian. Off until an administrator turns it on |
| [`sudo`](sudo/) | access | Root commands without a password, when turned on |
| [`zsh`](zsh/) | shell | Zsh with the recommended defaults of Ubuntu and Debian |
| [`fish`](fish/) | shell | Fish |
| [`oh-my-zsh`](oh-my-zsh/) | prompt | Oh My Zsh with the Git plugin and selectable themes |
| [`basic-tools`](basic-tools/) | everyday | [Small terminal tools](basic-tools/README.md), such as jq, unzip, tmux and ripgrep |
| [`network-tools`](network-tools/) | everyday | [Network checks](network-tools/README.md), such as dig, ping and nmap |
| [`database-clients`](database-clients/) | everyday | [Clients](database-clients/README.md) for PostgreSQL, MariaDB, MySQL, Redis and SQLite |
| [`github-cli`](github-cli/) | everyday | [GitHub](github-cli/README.md) in the terminal, signed in by the user |
| [`lazygit`](lazygit/) | everyday | Git repositories on one screen in the terminal |
| [`neovim`](neovim/) | everyday | [Editor](neovim/README.md) for the terminal, in its current release |
| [`starship`](starship/) | everyday | [Prompt](starship/README.md) for Bash and Zsh |
| [`node`](node/) | language | [Node.js](node/README.md) with npm, the long-term support release |
| [`uv`](uv/) | language | [Python](uv/README.md) versions, projects and packages |
| [`go`](go/) | language | [Go](go/README.md) |
| [`java`](java/) | language | [OpenJDK](java/README.md) with Maven |
| [`php`](php/) | language | [PHP](php/README.md) with Composer |
| [`mise`](mise/) | language | [Languages and tools](mise/README.md) in the version that a project names |
| [`build-tools`](build-tools/) | language | [Compilers](build-tools/README.md) for C and C++, make and CMake |
| [`ansible`](ansible/) | infrastructure | [Ansible](ansible/README.md) with its community collections |
| [`kubectl`](kubectl/) | kubernetes | Kubernetes command-line client |
| [`helm`](helm/) | kubernetes | Kubernetes package manager |
| [`k9s`](k9s/) | kubernetes | Kubernetes clusters in the terminal |
| [`kubectx`](kubectx/) | kubernetes | Switches between clusters |
| [`stern`](stern/) | kubernetes | Logs of many pods at once |
| [`helmfile`](helmfile/) | kubernetes | [Many Helm releases](helmfile/README.md) in one file, with Helm |
| [`opentofu`](opentofu/) | infrastructure | [OpenTofu](opentofu/README.md), also next to Terraform |
| [`terraform`](terraform/) | infrastructure | Terraform |
| [`terragrunt`](terragrunt/) | infrastructure | [Many OpenTofu or Terraform folders](terragrunt/README.md) together |
| [`tflint`](tflint/) | infrastructure | Mistakes in Terraform and OpenTofu files |
| [`sops`](sops/) | infrastructure | [Encrypted secrets](sops/README.md) in Git |
| [`age`](age/) | infrastructure | File encryption, also for SOPS |
| [`trivy`](trivy/) | infrastructure | [Vulnerabilities](trivy/README.md) in images, folders and clusters |
| [`rclone`](rclone/) | infrastructure | [Files](rclone/README.md) in S3 and other storages |
| [`restic`](restic/) | infrastructure | [Encrypted backups](restic/README.md) |
| [`claude-code`](claude-code/) | ai | [Claude Code](claude-code/README.md), signed in by the user |
| [`codex-cli`](codex-cli/) | ai | [Codex CLI](codex-cli/README.md), signed in by the user |
| [`copilot-cli`](copilot-cli/) | ai | [GitHub Copilot CLI](copilot-cli/README.md), signed in by the user |
| [`opencode`](opencode/) | ai | [OpenCode](opencode/README.md), with the user's own provider |
| [`cloudflared`](cloudflared/) | network | Cloudflare Tunnel client |
| [`netbird`](netbird/) | network | NetBird, signed in by the user |
| [`tailscale`](tailscale/) | network | Tailscale, signed in by the user |
| [`firefox`](firefox/) | app | [Firefox](firefox/README.md), also for signing in to tools |
| [`vscodium`](vscodium/) | app | [VSCodium](vscodium/README.md), the open source build of Visual Studio Code |
| [`dbeaver`](dbeaver/) | app | [Desktop client](dbeaver/README.md) for many databases |
| [`remmina`](remmina/) | app | Remote desktops over RDP and VNC |
| [`filezilla`](filezilla/) | app | Files over SFTP and FTP |
| [`keepassxc`](keepassxc/) | app | Passwords in one encrypted file |
| [`libreoffice`](libreoffice/) | app | Documents, spreadsheets and presentations |
| [`docker`](docker/) | container | [Docker, Compose and Buildx](docker/README.md) without root. Needs more container permissions |
| [`plasma`](plasma/) | desktop | KDE Plasma in place of XFCE. Ubuntu 26.04 only |
| [`kasmos`](kasmos/) | desktop | The terminal shortcut for Kasm's KasmOS, which has KDE Plasma already. KasmOS only |
| [`gnome`](gnome/) | desktop | [Ubuntu's GNOME](gnome/README.md) in place of XFCE, with systemd. Ubuntu 26.04 only. Needs more container permissions |
| [`single-app`](single-app/) | desktop | [One app that fills the screen](single-app/README.md), with Firefox. The next two need it. Ubuntu 24.04 only |
| [`codex-desktop`](codex-desktop/) | desktop | [OpenAI's Codex app](codex-desktop/README.md) as the only app on the screen. Ubuntu 24.04 only |
| [`claude-desktop`](claude-desktop/) | desktop | [Anthropic's Claude app](claude-desktop/README.md) as the only app on the screen. Ubuntu 24.04 only |

Every image has `git`, `ssh`, `repository`, `dotfiles` and `sudo`. The Zsh desktops add `zsh` or `oh-my-zsh`, and the Docker desktop adds `docker` and leaves out `sudo`. Users can pick
`zsh`, `oh-my-zsh` and every feature between `basic-tools` and `libreoffice` for a session. `fish` is ready for new images. The Linux username and the shell choice belong to
[the images themselves](../common/settings.json), because every session needs them.

## Files

| File | Required | Purpose |
| --- | --- | --- |
| `feature.json` | Yes | What the feature is, what it needs, which version it installs and which settings it accepts |
| `form.json` | With settings | The text of those settings in the launch form and on the **New** page. Editing it does not rebuild images |
| `install.sh` | No | Runs as root while the image is built, or at session start for a [picked feature](#let-users-pick-a-feature) |
| `start.sh` | No | Runs as root at each session start, before the desktop |
| `session.sh` | No | Runs as the desktop user after the desktop has started |
| `test.sh` | No | Checks the finished image |
| `README.md` | Yes | The guide that the registry site shows on its **Features** page. Editing it does not rebuild images |

Use lowercase letters, digits and single hyphens in the folder name. Other files, such as
a `files/` folder, are available to `install.sh` next to it, in `$(dirname "$0")`.

## feature.json

[`kubectl/feature.json`](kubectl/feature.json) looks like this.

```json
{
  "name": "kubectl",
  "description": "Kubernetes command-line client.",
  "category": "kubernetes",
  "on_demand": true,
  "version": "1.38.0",
  "sha256": {
    "amd64": "1926169e7cc6b4db41157ea544fb523ef2bf610602d2685839e5628fea9c6cdd",
    "arm64": "221b7e17e75568a6b65f8c73e8c2db5392784c0083328b83e9c80e603817eee0"
  },
  "releases": {
    "repository": "kubernetes/kubernetes",
    "download": "https://dl.k8s.io/release/v{version}/bin/linux/{arch}/kubectl",
    "checksum": "{download}.sha256"
  }
}
```

| Field | Required | Purpose |
| --- | --- | --- |
| `name` | Yes | Display name |
| `description` | Yes | One sentence about what it adds |
| `category` | Yes | Group, such as `shell` or `kubernetes`. [`feature-groups.json`](../site/feature-groups.json) has them all with their names |
| `depends` | No | Features to install first, such as `["zsh"]` |
| `without` | No | Features to turn off in images with this one, such as `["sudo"]`. Their settings and session scripts are not used. Only for features without an `install.sh`, or those that sessions would install |
| `version` | No | Version to download. Omit it for APT packages |
| `sha256` | No | Checksum of the download, or one checksum per architecture. Needs `version` |
| `releases` | No | Where CI finds [new versions](#get-new-versions) and their checksums. Needs `version` and `sha256` |
| `source` | No | GitHub branch to follow. Needs a commit as `version` and one `sha256` |
| `shell` | No | Login shell in `/usr/bin` that the feature installs, such as `zsh`. The launch form offers it, and `CODEUP_SHELL=auto` picks the first one in the image |
| `on_demand` | No | `true` if a session can [install the feature](#let-users-pick-a-feature) when its image does not have it |
| `opt_in` | No | `true` if the catalog leaves the feature out of the launch form, because administrators should decide first. Needs `on_demand` |
| `settings` | No | [Settings](#add-a-setting) that administrators and users can change for a session |

An unknown or misspelled field stops the build.

### Follow a GitHub branch

[Oh My Zsh](oh-my-zsh/feature.json) has no releases, so it follows a branch.

```json
"source": {
  "type": "github-archive",
  "repository": "ohmyzsh/ohmyzsh",
  "ref": "master"
}
```

Development and daily builds install the newest commit of that branch. Stable and local
builds install the commit in `version`. Stable releases keep the version they were released with.

### Get new versions

[Update features](../.github/workflows/update-features.yml) looks for new versions every Thursday and puts all of them in one pull
request, on the branch `updates/features`. The run is due at 03:23 Asia/Makassar, but GitHub starts scheduled runs hours late and
may drop one. If Thursday's run is missing, Friday's replaces it. Merge the pull request by Saturday evening to have the versions
in Sunday's weekly images. The next run refreshes a pull request that is still open. A feature with `releases` or `source` takes part.

| Field in `releases` | Purpose |
| --- | --- |
| `repository` | GitHub repository with the releases. Previews and drafts are left out |
| `download` | Address that `install.sh` downloads. `{version}` has the numbers without a `v`, `{arch}` is `amd64` or `arm64`. For other names, use an object with one address per architecture |
| `major` | Stay on this major version, such as `26` for the Node.js release with long-term support. Omit it to get every version |
| `checksum` | Address of the maker's checksum file, for one download or a list of them. `{download}` is the address above. Omit it for a file on GitHub's release page, because GitHub publishes its checksum |

- **A version waits 3 days**, because makers withdraw most broken releases by then.
- **Every download is compared** with the published checksum. If one differs, that tool keeps its version, the others are updated
  and the run fails with the reason.
- **A version without a download** for Linux is skipped with a warning, because some releases are only for other systems.
- **Programs from npm** have only `npm`, with one package per architecture, such as
  `"npm": {"amd64": "@openai/codex@{version}-linux-x64", "arm64": "@openai/codex@{version}-linux-arm64"}`.
- **Go** has only `go`, with the platform for each architecture. The checksum comes from the checksum database of the Go project.
- **Docker** has `apt` and `suite` instead, for the maker's package repository. The packages in its
  [`install.sh`](docker/install.sh) are updated too. A new signing key stops the update until someone checks it.
- **To hold a tool back**, remove its `releases`.

The workflow needs **Settings → Actions → General → Allow GitHub Actions to create and approve pull requests**. It starts the image
tests of the branch itself, because GitHub does not start them for the push of a workflow. Run it on another branch
than the default one to see the updates without a pull request. To check new `releases` locally, compare them with the version you checked in.

```sh
python3 -B .github/scripts/update_features.py --check kubectl
```

GitHub answers 60 requests an hour without a token. Set `GH_TOKEN` for more. Without `--check`, the command writes the new version.

## Add a feature

1. Create `features/<name>/feature.json`, and `README.md` with what people do with the feature. Links to other guides and
   files stay relative. The site build stops at a broken one.
2. Add `install.sh` if there is something to install. It gets `FEATURE_VERSION` and
   `FEATURE_SHA256` for the architecture being built, and `FEATURE_REPOSITORY` when the
   feature has a `source`. It starts in an empty folder that only root can open and that is deleted afterwards.
   Download there instead of `/tmp`, and check every download against the checksum.

   ```bash
   #!/bin/bash
   set -eu
   arch=$(dpkg --print-architecture)
   curl -fsSL --retry 3 --connect-timeout 10 "https://dl.k8s.io/release/v$FEATURE_VERSION/bin/linux/$arch/kubectl" -o kubectl
   echo "$FEATURE_SHA256  kubectl" | sha256sum -c -
   install -m 0755 kubectl /usr/local/bin/kubectl
   ```

3. Add `test.sh`. Its [helpers](../common/tests/helpers.sh) start new containers without network
   access. `profile` runs commands as the desktop user, `form` does the same with launch form answers,
   and `refuses` checks that a wrong workspace setting stops the session. `$image` holds the image name.

   ```bash
   #!/bin/bash
   profile <<'CHECK'
   kubectl version --client=true
   CHECK
   ```

4. Add the name to the `features.txt` of an [image](../docs/images.md#add-an-image), then
   [build and test](../docs/images.md#build-and-test) that image.

Add [`releases`](#get-new-versions) to get new versions as a pull request. To update a tool by hand, change `version` and `sha256` in its `feature.json`.

Dependencies run before the features that need them, and each feature runs once. Only the
selected features are mounted during the build. Of their scripts, only `start.sh` and `session.sh` stay in the image.

## Let users pick a feature

A tool that installs in a few seconds does not need an image of its own. Add `"on_demand": true` to its `feature.json`, as in
[`kubectl`](kubectl/). Every CodeUP workspace whose image lacks the feature then offers it, unless its
[catalog entry](../docs/registry.md#session-settings) limits the list.

- It needs `install.sh`. A download needs `version` and `sha256`. APT checks packages of the distribution itself. Get those with
  [`install-packages.sh`](../common/install-packages.sh), as [`basic-tools`](basic-tools/install.sh) does. Python packages
  need a `requirements.txt` with their checksums, as [`ansible`](ansible/install.sh) has.
- It cannot have `without` or `start.sh`. Its `session.sh` runs once it is installed.
- Every feature in `depends` needs `on_demand` too. It is installed first if the image lacks it.
- `install.sh` must work a second time after it failed, and while the user works.
- Programs that users install with the tool itself, such as with `npm install -g`, belong in `~/.local/bin`. It is in the `PATH` of the desktop.
- A tool that has to start in every terminal, such as [`starship`](starship/install.sh), adds a line to `/etc/bash.bashrc` and a file to
  `/opt/codeup-kasm/share/shell/`, which Zsh reads. The files in the home folder belong to the user.
- A setting that says what to install, as in [`extra-packages`](extra-packages/feature.json), has the variable `CODEUP_FORM_INSTALL_<NAME>` as its
  `switch`. The form then shows it after a **Yes**, and only users who may choose the feature can answer it.

Every image gets the `install.sh` and two variables, named after the feature.

| Variable | Default | Purpose |
| --- | --- | --- |
| `CODEUP_INSTALL_KUBECTL` | `false` | `true` installs the feature in every session |
| `CODEUP_FORM_INSTALL_KUBECTL` | `false` | `true` lets users answer in the launch form |

Administrators set both on the **New** page. The label and help in the form come from `name` and `description`.

[`install-features.sh`](../common/install-features.sh) runs the same `install.sh` as root once the desktop is
open. Picks install side by side and stop after 10 minutes. Shells follow one after another, and so do packages from APT. The `session.sh` scripts wait for them, so `dotfiles` can use
the tools. A notification says what is ready and what failed. The logs are in `/var/lib/codeup-features`.

### Groups in the form

The launch form asks once for each group of tools, such as **Kubernetes**. The tools of the group appear after **Choose tools**. The group
follows from `category`, and [`feature-groups.json`](../site/feature-groups.json) says which categories have such a question. The **New** page
shows the same groups. If a workspace offers only one tool of a group, the form asks for that tool directly.

- **Kasm hides the tools** with `display_if` and does not send the answers of hidden fields. Closing a group therefore drops its picks.
- **Use plain words in `value_regex`.** Kasm 1.17 to 1.19 compares it with the answer as text. A pattern such as `^choose$` never matches and
  hides the field from everyone.
- **A new category** needs a line in `feature-groups.json`. The tests fail without it.

### Offer a shell

A feature with `shell`, such as [`zsh`](zsh/), becomes a choice in the **Shell** field instead of a field of its own. It needs the name
of its shell. One that depends on it, such as [`oh-my-zsh`](oh-my-zsh/), has its own field right after **Shell**. A session with that
feature uses its shell, unless `CODEUP_SHELL` or the user names another one.

- **Settings** of the feature, such as the theme, appear whenever the form offers it. A setting with `file` also needs a `pattern`,
  because the file does not exist yet when the session checks the answer. For the same reason, its form has no **Workspace default** and
  starts with the value from the **New** page or the default in `feature.json`.
- **Terminals wait for the shell.** Until it is installed, the account has
  [`waiting-shell.sh`](../common/waiting-shell.sh) as its login shell. If the installation fails, the account gets Bash.
- **`CODEUP_INSTALL_ZSH=true`** installs Zsh in every session and makes it the default, unless `CODEUP_SHELL` names another one.
- **The files of the user** need care, because a persistent profile can come from a session with another shell. Prepare them when the
  shell starts, as `zsh` does in `/etc/zsh/zshenv`. `session.sh` may run too late for the first terminal.

### Run a service

[`tailscale`](tailscale/session.sh) and [`netbird`](netbird/session.sh) need a program that keeps running. Follow the same rules:

- **Start it in `session.sh`, as the desktop user.** The user controls the service, so one that runs as root would give
  root access to users without sudo. Kasm also starts containers without extra privileges, so root would not add much.
- **Start it with `setsid ... &`** and do nothing if it already runs, because `session.sh` can run again.
- **Create its folder in `/run` in `install.sh`** with owner 1000 and mode 0700, for sockets and logs.
- **Listen on `127.0.0.2`** if other machines must not reach the port. Tailscale passes their connections on to `127.0.0.1`.
- **Leave keys out of settings.** Kasm stores form answers and catalogs are public. Let users sign in inside the session.

### Build it into an image

An image that lists the feature has it built in. It has neither variable and never installs it again. Prefer that
for large packages and servers without internet access.

## Add a setting

A setting is an environment variable. Administrators set it for the workspace, and users answer it in the
launch form. It takes three files in one folder. This is all of [`git`](git/), shortened to one setting.

1. Declare it in `feature.json`. An empty object accepts any line of text.

   ```json
   "settings": {
     "CODEUP_GIT_NAME": {}
   }
   ```

2. Describe it in `form.json`. `form` is a field in Kasm's
   [launch form format](https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/workspace-launch-form),
   where omitted properties get Kasm's empty values. `page` holds what differs on the **New** page of the
   registry, where administrators set defaults.

   ```json
   {
     "CODEUP_GIT_NAME": {
       "form": {
         "label": "Git name",
         "input_type": "text",
         "help": "Used for commits unless your profile already sets a name."
       },
       "page": {
         "label": "Git Name",
         "help": "Leave blank unless every user shares one Git identity."
       }
     }
   }
   ```

3. Use it in `start.sh` or `session.sh`.

   ```bash
   #!/bin/bash
   set -eu
   if [[ -n ${CODEUP_GIT_NAME:-} ]]; then
       git config --system -- user.name "$CODEUP_GIT_NAME"
   fi
   ```

The form, the **New** page and the checks in the image follow. Test the image as above and run
`python3 -B processing/session_settings.py > /dev/null` to check `form.json`.

### Rules in feature.json

[`settings.py`](../common/settings.py) applies these rules at startup, to the workspace and to the form.

| Field | Purpose |
| --- | --- |
| `default` | Value when the workspace sets none. A setting with a default always has a valid value, so a wrong one in the workspace stops the session. Without a default, a wrong one is logged and left out |
| `values` | Allowed values |
| `pattern` | Regular expression for the whole value. The form uses it too |
| `file` | File that must exist, such as `/opt/oh-my-zsh/themes/{value}.zsh-theme`. With `values`, either one is enough |
| `switch` | Administrator's `CODEUP_FORM_*` variable. Users can answer only when it is `true`. The entries in this registry turn it on |

Names start with `CODEUP_`, and each belongs to one feature. `CODEUP_FORM_` and `CODEUP_INSTALL_` are reserved. A form answer that breaks a rule is logged,
and the session uses the workspace value. An answer has at most 1024 printable characters.

### Text in form.json

- **Dropdown:** its first option keeps the default. Use `default` as the value, or the setting's own default.
- **Text with a `pattern`:** say what is allowed in `validator_regex_description`.
- **Setting with a `switch`:** add an option with the value `form` to the page's `options`, as in
  [`sudo`](sudo/form.json), or a `switch` with its own label and help, as in [`dotfiles`](dotfiles/form.json).
- **Order:** fields follow the feature list. `"after": "CODEUP_SHELL"` moves one behind another setting.

### Session scripts

`start.sh` and `session.sh` run in the order of the feature list, and only find valid settings in their environment.

- **`start.sh` runs as root.** The desktop waits for it, and a failure stops the session. Quote every value, because users
  choose them. The desktop user is always UID 1000, under any name. Changes to the environment are not kept.
- **`session.sh` runs as the desktop user.** Scripts run one after another, so each can
  rely on the ones before it. A slow script delays only the ones after it, and a failure stops nothing.
  It can run again when the desktop restarts.
