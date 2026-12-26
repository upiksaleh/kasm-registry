# Helm

[Helm](https://helm.sh/docs/), the package manager for Kubernetes.

## Use it

Choose **Yes** for **Install Helm** in the launch form. A notification says when it is ready.

```sh
helm version --short
helm list --all-namespaces
```

Helm uses the same `~/.kube/config` as [kubectl](../kubectl/README.md), but does not need kubectl. A persistent profile keeps that file. The
tool itself is installed again each time.

The server downloads it from `get.helm.sh`.
