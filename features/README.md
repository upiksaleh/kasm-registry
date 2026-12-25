# Features

A feature adds one thing to a desktop image, such as a shell or a command-line tool.
Everything about it lives in `features/<name>/`. A desktop variant is a
[list of feature names](../images/workspaces/desktop/README.md#add-a-variant).

| Feature | Category | Adds |
| --- | --- | --- |
| [`zsh`](zsh/) | shell | Zsh with Ubuntu's recommended defaults |
| [`fish`](fish/) | shell | Fish |
| [`oh-my-zsh`](oh-my-zsh/) | prompt | Oh My Zsh with the Git plugin and selectable themes |
| [`kubectl`](kubectl/) | tool | Kubernetes command-line client |
| [`helm`](helm/) | tool | Kubernetes package manager |
| [`terraform`](terraform/) | tool | Terraform |

The published desktops use `zsh` and `oh-my-zsh`. The others are ready for new variants.

## Files

| File | Required | Purpose |
| --- | --- | --- |
| `feature.json` | Yes | What the feature is, what it needs and which version it installs |
| `install.sh` | No | Runs as root while the image is built |
| `test.sh` | No | Checks the finished image |
| `README.md` | No | Notes. Editing it does not rebuild images |

Use lowercase letters, digits and single hyphens in the folder name. Other files, such as
a `files/` folder, are available to `install.sh` in the folder it runs from.

## feature.json

This is [`kubectl/feature.json`](kubectl/feature.json).

```json
{
  "name": "kubectl",
  "description": "Kubernetes command-line client.",
  "category": "tool",
  "version": "1.38.0",
  "sha256": {
    "amd64": "1926169e7cc6b4db41157ea544fb523ef2bf610602d2685839e5628fea9c6cdd",
    "arm64": "221b7e17e75568a6b65f8c73e8c2db5392784c0083328b83e9c80e603817eee0"
  }
}
```

| Field | Required | Purpose |
| --- | --- | --- |
| `name` | Yes | Display name |
| `description` | Yes | One sentence about what it adds |
| `category` | Yes | Group, such as `shell`, `prompt` or `tool` |
| `depends` | No | Features to install first, such as `["zsh"]` |
| `version` | No | Version to download. Omit it for APT packages |
| `sha256` | No | Checksum of the download, or one checksum per architecture. Needs `version` |
| `source` | No | GitHub branch to follow. Needs a commit as `version` and one `sha256` |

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

## Add a feature

1. Create `features/<name>/feature.json`.
2. Add `install.sh` if there is something to install. It gets `FEATURE_VERSION` and
   `FEATURE_SHA256` for the architecture being built, and `FEATURE_REPOSITORY` when the
   feature has a `source`. Check every download against the checksum.

   ```bash
   #!/bin/bash
   set -eu
   arch=$(dpkg --print-architecture)
   curl -fsSL --retry 3 "https://dl.k8s.io/release/v$FEATURE_VERSION/bin/linux/$arch/kubectl" -o /tmp/kubectl
   echo "$FEATURE_SHA256  /tmp/kubectl" | sha256sum -c -
   install -m 0755 /tmp/kubectl /usr/local/bin/kubectl
   rm /tmp/kubectl
   ```

3. Add `test.sh`. Its `profile` helper runs commands as the desktop user in a new
   container without network access. `$image` holds the image name for other containers.

   ```bash
   #!/bin/bash
   profile <<'CHECK'
   kubectl version --client=true
   CHECK
   ```

4. Add the name to a [variant](../docs/images.md#add-a-variant), then
   [build and test](../docs/images.md#build-and-test) that variant.

To update a tool, change `version` and `sha256` in its `feature.json`.

Dependencies run before the features that need them, and each feature runs once. Only the
selected features are mounted during the build, and their scripts stay out of the image.
Settings that users choose for a session are not part of a feature yet. They are described in
[session settings](../docs/registry.md#add-a-session-setting).
