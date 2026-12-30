# DBeaver

[DBeaver Community](https://github.com/dbeaver/dbeaver/wiki), a desktop client for PostgreSQL, MySQL, MariaDB, SQLite, SQL Server and many other databases.

## Use it

Choose **Desktop apps** in the launch form, then **Yes** for **Install DBeaver**. A notification says when it is ready.

It appears in the applications menu under **Development**. At the first start it asks for a few settings and offers a sample database.

- **Drivers** come from `repo1.maven.org` the first time you connect to a kind of database.
- **A server that is only reachable over SSH** works too. Fill in the **SSH** tab of the connection.
- **Connections and scripts** are in `~/.local/share/DBeaverData`, which a persistent profile keeps, with saved passwords.

For the terminal there are [database clients](../database-clients/README.md).

DBeaver brings its own Java. The server downloads it from `github.com`, about 140 MB, and installs it again each time.
