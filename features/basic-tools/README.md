# Basic tools

Small terminal tools that a desktop image leaves out.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install Basic tools**. A notification says when it is ready.

| Command | Purpose |
| --- | --- |
| `jq` | Read and change JSON |
| `unzip`, `zip` | ZIP archives |
| `rsync` | Copy folders, also over SSH |
| `tmux` | Terminals that keep running after you close the window |
| `htop` | Processes and memory |
| `nano`, `less` | Edit and read files |
| `tree`, `file` | Show folders and file types |
| `rg` | Search in files with ripgrep |
| `fd` | Find files by name |
| `fzf` | Pick from a list by typing |
| `bat` | Show files with colors |
| `shellcheck` | Find mistakes in shell scripts |

```sh
kubectl get pods -o json | jq -r '.items[].metadata.name'
rg --hidden "server_name" /etc
bat $(fd .conf | fzf)
```

They are the versions of Ubuntu or Debian, from the package servers of the distribution. A session installs them again each time and adds
about 50 MB.
