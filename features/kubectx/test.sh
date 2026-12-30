#!/bin/bash
profile <<'CHECK'
mkdir ~/.kube
cat > ~/.kube/config <<'YAML'
apiVersion: v1
kind: Config
current-context: one
contexts:
- {name: one, context: {cluster: one, user: me}}
- {name: two, context: {cluster: two, user: me}}
YAML
kubectx two
[[ $(kubectx -c) == two ]]
CHECK
