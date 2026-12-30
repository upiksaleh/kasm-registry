#!/bin/bash
profile <<'CHECK'
mkdir scan
printf '%s\n' 'FROM ubuntu:latest' 'USER root' > scan/Dockerfile
trivy config --quiet --skip-check-update --format json scan | grep -q '"Type": "dockerfile"'
CHECK
