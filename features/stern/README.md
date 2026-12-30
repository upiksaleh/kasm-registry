# Stern

[Stern](https://github.com/stern/stern) follows the logs of many Kubernetes pods at once, with a color for each pod.

## Use it

Choose **Kubernetes** in the launch form, then **Yes** for **Install Stern**. A notification says when it is ready.

```sh
stern web
stern deployment/web --since 10m
stern . --namespace production --include error
stern web --output raw --no-follow > web.log
```

The name is a pattern, so `web` finds every pod that has it in its name, also new ones that start later. Stern uses the same `~/.kube/config` as
[kubectl](../kubectl/README.md), but does not need kubectl.

The tool itself is installed again each time. The server downloads it from `github.com`.
