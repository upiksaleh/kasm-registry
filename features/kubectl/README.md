# kubectl

The [Kubernetes command-line client](https://kubernetes.io/docs/reference/kubectl/).

## Use it

Choose **Kubernetes** in the launch form, then **Yes** for **Install kubectl**. A notification says when it is ready.

```sh
kubectl version --client
kubectl --kubeconfig ~/cluster.yaml get nodes
```

Put your configuration in `~/.kube/config`. A persistent profile keeps it for the next session. The tool itself is installed again each time.

To reach a cluster in a private network, add [Tailscale](../tailscale/README.md) and send kubectl through its proxy.

```sh
HTTPS_PROXY=socks5://127.0.0.2:1055 kubectl get pods
```

The server downloads it from `dl.k8s.io`.
