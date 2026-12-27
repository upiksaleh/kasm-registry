#!/bin/bash
profile <<'CHECK'
tofu version
mkdir tofu
echo 'resource "terraform_data" "test" { input = "tofu" }' > tofu/main.tf
tofu -chdir=tofu init
tofu -chdir=tofu apply -auto-approve
tofu -chdir=tofu show | grep '"tofu"'
CHECK
