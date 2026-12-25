#!/bin/bash
set -eu
apt-get update
apt-get install -y --no-install-recommends fish
rm -rf /var/lib/apt/lists/*
