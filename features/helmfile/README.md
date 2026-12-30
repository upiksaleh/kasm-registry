# Helmfile

[Helmfile](https://helmfile.readthedocs.io/) describes many [Helm](../helm/README.md) releases in one file and installs what is missing or changed.

## Use it

Choose **Kubernetes** in the launch form, then **Yes** for **Install Helmfile**. A notification says when it is ready.

```yaml
# helmfile.yaml
repositories:
  - name: ingress-nginx
    url: https://kubernetes.github.io/ingress-nginx
releases:
  - name: ingress
    namespace: ingress
    chart: ingress-nginx/ingress-nginx
```

```sh
helmfile init
helmfile diff
helmfile apply
```

`helmfile init` once installs the Helm plugins that `diff` and `apply` need, in your home folder. A persistent profile keeps them. Helm comes with
Helmfile, so you do not have to pick it too.

The tool itself is installed again each time. The server downloads it from `github.com`.
