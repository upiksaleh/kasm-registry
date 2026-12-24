const assert = require('node:assert/strict')
const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const { test } = require('node:test')

test('measure local history in decimal MB and update only missing estimates', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'kasm-sizes-'))
  t.after(() => fs.rmSync(root, { recursive: true, force: true }))
  const file = path.join(root, 'workspaces/example/workspace.json')
  const script = path.join(root, 'processing/get_image_sizes.js')
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.mkdirSync(path.dirname(script))
  fs.copyFileSync(path.join(__dirname, 'get_image_sizes.js'), script)
  fs.writeFileSync(path.join(root, 'docker'), `#!/bin/sh
[ "$#" -eq 7 ] && [ "$1 $2 $3 $4 $5 $6" = 'image history --human=false --format {{.Size}} --' ] || exit 2
case "$7" in
  large) printf '1000000\\n0\\n1\\n' ;;
  small) printf '500000\\n500000\\n' ;;
  invalid) echo '9MB' ;;
  *) exit 3 ;;
esac
`, { mode: 0o755 })
  const run = (...args) => execFileSync(process.execPath, [script, ...args], {
    env: { PATH: root }, encoding: 'utf8', stdio: 'pipe'
  }).trim()
  assert.equal(run('small'), '1')
  assert.equal(run('large', 'small'), '2')
  assert.throws(() => run('invalid'), /Invalid layer size/)
  assert.throws(() => run('absent'))
  fs.writeFileSync(file, JSON.stringify({ compatibility: [
    { image: 'large', uncompressed_size_mb: 0 }, { image: 'absent', uncompressed_size_mb: 42 }
  ] }))
  run()
  assert.deepEqual(JSON.parse(fs.readFileSync(file)).compatibility.map(e => e.uncompressed_size_mb), [2, 42])
})
