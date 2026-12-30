#!/bin/bash
profile <<'CHECK'
helm version --short
printf '%s\n' 'releases:' '- name: web' '  chart: ./web' > helmfile.yaml
[[ $(helmfile list --skip-charts --output json) == *'"name":"web"'* ]]
CHECK
