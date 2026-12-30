# age

[age](https://age-encryption.org/) encrypts files with short keys. [SOPS](../sops/README.md) uses the same keys.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install age**. A notification says when it is ready.

```sh
age-keygen -o key.txt
age -r age1... -o backup.tar.age backup.tar
age -d -i key.txt -o backup.tar backup.tar.age
age -p -o notes.txt.age notes.txt
```

`-r` takes the public key of the person who may read the file, also an SSH key such as `ssh-ed25519 AAAA...`. `-p` asks for a password instead.

**Keep a copy of the private key.** A session without a persistent profile deletes `key.txt` at the end.

The tool itself is installed again each time. The server downloads it from `github.com`.
