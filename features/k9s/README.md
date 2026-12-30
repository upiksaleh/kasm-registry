# k9s

[k9s](https://k9scli.io/) shows and manages a Kubernetes cluster in the terminal.

## Use it

Choose **Kubernetes** in the launch form, then **Yes** for **Install k9s**. A notification says when it is ready.

```sh
k9s
k9s --context my-cluster --namespace kube-system
k9s --readonly
```

Press `?` for the keys and `:q` to quit. `--readonly` turns off everything that changes the cluster.

k9s uses the same `~/.kube/config` as [kubectl](../kubectl/README.md), but only needs kubectl for a few actions, such as opening a shell
in a container. A persistent profile keeps that file and the settings of k9s. The tool itself is installed again each time.

To reach a cluster in a private network, add [Tailscale](../tailscale/README.md) and send k9s through its proxy.

```sh
HTTPS_PROXY=socks5://127.0.0.2:1055 k9s
```

The server downloads it from `github.com`.
