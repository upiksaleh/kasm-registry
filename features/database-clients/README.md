# Database clients

Command-line clients for databases that run on other servers. No database server is installed.

## Use it

Choose **Everyday tools** in the launch form, then **Yes** for **Install Database clients**. A notification says when it is ready.

| Command | Database |
| --- | --- |
| `psql`, `pg_dump`, `pg_restore` | PostgreSQL |
| `mariadb`, `mariadb-dump` | MariaDB and MySQL. `mysql` works too |
| `redis-cli` | Redis and Valkey |
| `sqlite3` | SQLite files |

```sh
psql "host=db.example.com user=app dbname=app sslmode=require"
mariadb -h db.example.com -u app -p app
redis-cli -h cache.example.com --tls ping
sqlite3 app.db .tables
```

Let the client ask for the password, or keep it in `~/.pgpass` or `~/.my.cnf` with mode 600. A password in the command shows up in the
shell history. A persistent profile keeps those files.

## Versions

They are the versions of the distribution: PostgreSQL 16 on Ubuntu 24, 18 on Ubuntu 26 and 15 on KasmOS. `pg_dump` refuses a server that is
newer than itself, so pick a desktop with at least the version of your server.

They come from the package servers of Ubuntu or Debian. A session installs them again each time and adds about 100 MB.
