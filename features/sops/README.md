# SOPS

[SOPS](https://getsops.io/docs/) encrypts the values in YAML, JSON and `.env` files and leaves the keys readable, so secrets can live in Git.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install SOPS**. A notification says when it is ready.

The simplest key comes from [age](../age/README.md), so pick that too.

```sh
mkdir -p ~/.config/sops/age
age-keygen -o ~/.config/sops/age/keys.txt
sops encrypt --age age1... --in-place secrets.yaml
sops secrets.yaml
sops exec-env secrets.yaml './deploy.sh'
```

`age1...` is the public key that `age-keygen` shows. `sops secrets.yaml` opens the file in your editor and encrypts it again when you save.
Put the public keys of everyone in `.sops.yaml`, as in [the guide of SOPS](https://getsops.io/docs/#using-sopsyaml-conf-to-select-kms-pgp-and-age-for-new-files).

**Keep a copy of the private key.** Without `keys.txt` nobody can read the files. A session without a persistent profile deletes it at the end.

The tool itself is installed again each time. The server downloads it from `github.com`.
