# Terraform

[Terraform](https://developer.hashicorp.com/terraform/docs), for infrastructure as code.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install Terraform**. A notification says when it is ready.

```sh
terraform version
terraform init
terraform plan
```

**Keep your state outside the session**, in a remote backend or a persistent profile. A state file in the container is gone when the
session ends, while what it describes keeps running.

The server downloads it from `releases.hashicorp.com`. Terraform downloads its providers itself, so sessions need internet access too.
