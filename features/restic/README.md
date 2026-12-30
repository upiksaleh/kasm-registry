# restic

[restic](https://restic.readthedocs.io/) makes encrypted backups to a server, S3 or a folder, and stores only what changed.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install restic**. A notification says when it is ready.

```sh
export RESTIC_REPOSITORY=sftp:backup@backup.example.com:/srv/restic
restic init
restic backup ~/project
restic snapshots
restic restore latest --target ~/restored
restic forget --keep-daily 7 --keep-weekly 4 --prune
```

It also works with every storage of [rclone](../rclone/README.md), as `rclone:storage:my-bucket`.

restic asks for the password of the backup. **Without that password nobody can restore it**, so keep it outside the session.

The tool itself is installed again each time. The server downloads it from `github.com`.
