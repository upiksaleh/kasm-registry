#!/bin/bash
profile <<'CHECK'
[[ $(node -p '6 * 7') == 42 ]]
npm --version
npx --version
# Users install programs for themselves, without root.
[[ $(npm config get prefix) == ~/.local && :$PATH: == *:$HOME/.local/bin:* ]]
mkdir hello
echo '{"name": "hello", "version": "1.0.0", "bin": "hello.js"}' > hello/package.json
printf '%s\n' '#!/usr/bin/env node' 'console.log("hello")' > hello/hello.js
npm install -g --offline ./hello
[[ $(hello) == hello ]]
CHECK
