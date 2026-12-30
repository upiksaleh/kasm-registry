# TFLint

[TFLint](https://github.com/terraform-linters/tflint) finds mistakes in Terraform and OpenTofu files, such as unused variables and missing versions.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install TFLint**. A notification says when it is ready.

```sh
tflint
tflint --recursive
```

Rules for a cloud, such as instance types that do not exist, come from plugins. Name them in `.tflint.hcl` and run `tflint --init` once. A
persistent profile keeps them in `~/.tflint.d`.

```hcl
plugin "aws" {
  enabled = true
  version = "0.50.0"
  source  = "github.com/terraform-linters/tflint-ruleset-aws"
}
```

The tool itself is installed again each time. The server downloads it from `github.com`.
