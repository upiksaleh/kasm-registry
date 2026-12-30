# Go

[Go](https://go.dev/doc/) with its compiler, `go test`, `go vet` and `gofmt`.

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install Go**. A notification says when it is ready.

```sh
go mod init example.com/hello
go get golang.org/x/text
go run .
go install golang.org/x/tools/gopls@latest
```

- **`go install`** puts programs in `~/.local/bin`, which is in the `PATH` of the desktop. If you set `GOBIN` yourself, that stays.
- **A project that needs a newer Go** gets it by itself, from the line `go` or `toolchain` in its `go.mod`.
- **Packages with C code** also need [Build tools](../build-tools/README.md).

Modules go to `~/go`, which a persistent profile keeps. Go itself is installed again each time.

The server downloads Go and modules from `proxy.golang.org`, and checks modules with `sum.golang.org`.
