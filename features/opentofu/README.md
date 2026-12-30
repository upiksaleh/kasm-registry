# OpenTofu

[OpenTofu](https://opentofu.org/docs/), the open source fork of Terraform for infrastructure as code.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install OpenTofu**. A notification says when it is ready.

```sh
tofu version
tofu init
tofu plan
```

A session can have [Terraform](../terraform/README.md) too, because the commands are `tofu` and `terraform`. **Use only one of them for each
project.** Both keep their files in `.terraform` and `.terraform.lock.hcl`, and they download providers from different registries. Back up the state and
read [the migration guide](https://opentofu.org/docs/intro/migration/) before you move a project to the other one.

**Keep your state outside the session**, in a remote backend or a persistent profile. A state file in the container is gone when the
session ends, while what it describes keeps running.

The server downloads it from `github.com`. OpenTofu downloads its providers itself, so sessions need internet access too.
