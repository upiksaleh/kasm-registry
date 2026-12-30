# kubectx

[kubectx](https://github.com/ahmetb/kubectx) switches between the clusters in your `~/.kube/config`.

## Use it

Choose **Kubernetes** in the launch form, then **Yes** for **Install kubectx**. A notification says when it is ready.

```sh
kubectx
kubectx production
kubectx -
kubectx prod=gke_my-project_europe-west1_main
```

Without a name it lists the clusters, `-` goes back to the previous one, and the last line gives a cluster a shorter name. With
[Basic tools](../basic-tools/README.md), `kubectx` without a name lets you pick from the list.

It changes the same file that [kubectl](../kubectl/README.md), [Helm](../helm/README.md) and [k9s](../k9s/README.md) read, so all of them follow, in every
terminal. For another namespace, use `kubectl config set-context --current --namespace web`.

The tool itself is installed again each time. The server downloads it from `github.com`.
