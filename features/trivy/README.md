# Trivy

[Trivy](https://trivy.dev/) finds known vulnerabilities, secrets and wrong settings in container images, folders and Kubernetes clusters.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install Trivy**. A notification says when it is ready.

```sh
trivy image nginx:1.29
trivy fs --scanners vuln,secret,misconfig .
trivy config ./terraform
trivy k8s --report summary
```

`trivy image` reads the image from its registry and does not need Docker. Add `--severity HIGH,CRITICAL` for a shorter list, and `--exit-code 1` to
stop a script when something is found.

The first scan downloads a database of about 100 MB from `mirror.gcr.io` or `ghcr.io` to `~/.cache/trivy`. A persistent profile keeps it.

The tool itself is installed again each time. The server downloads it from `github.com`.
