#!/bin/bash
profile <<'CHECK'
go version
gofmt -h 2>&1 | grep -q usage
cat > go.mod <<'MOD'
module example.com/hello
MOD
cat > main.go <<'GO'
package main

import "fmt"

func main() { fmt.Println(6 * 7) }
GO
[[ $(go run .) == 42 ]]
CHECK
