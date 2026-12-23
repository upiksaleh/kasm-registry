#!/bin/sh
set -eu
cd "$(dirname "$0")"
rm -rf public/icons site/public/icons site/public/list.json site/public/versions.json
node processing
npm run build --prefix site
mv public/icons public/list.json public/versions.json site/out/
rm -rf public/1.1
mv site/out public/1.1
printf '1.1\n' > public/versions.txt
printf '%s\n' '<meta http-equiv="refresh" content="0; url=./1.1/">' > public/index.html
touch public/.nojekyll
