# Terragrunt

[Terragrunt](https://terragrunt.gruntwork.io/docs/) runs many OpenTofu or Terraform folders together and keeps their settings in one place.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install Terragrunt**. A notification says when it is ready.

It needs [OpenTofu](../opentofu/README.md) or [Terraform](../terraform/README.md) in the same session, so pick one of those too.

```sh
terragrunt plan
terragrunt run --all plan
terragrunt run --all apply
```

With both installed, it uses OpenTofu. Set `TG_TF_PATH=terraform` for the other one.

The tool itself is installed again each time. The server downloads it from `github.com`.
