# rclone

[rclone](https://rclone.org/docs/) copies files to and from S3, Google Drive, SFTP and many other storages.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install rclone**. A notification says when it is ready.

```sh
rclone config
rclone lsd storage:
rclone copy ./site storage:my-bucket/site --progress
rclone sync ./site storage:my-bucket/site --dry-run
```

`sync` also deletes files at the destination that the source does not have, so try it with `--dry-run` first.

`rclone config` keeps passwords and tokens in `~/.config/rclone/rclone.conf`, which a persistent profile keeps too. It can protect that file with a
password. `rclone mount` does not work, because Kasm gives a container no access to `/dev/fuse`.

The tool itself is installed again each time. The server downloads it from `github.com`.
