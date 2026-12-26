const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const builtOn = require('../site/built-on.json')

test('every catalog card says what its workspace is built on', () => {
  const root = path.join(__dirname, '../workspaces')
  const names = fs.readdirSync(root).map(folder =>
    JSON.parse(fs.readFileSync(path.join(root, folder, 'workspace.json'))).friendly_name)
  assert.deepEqual(Object.keys(builtOn).sort(), names.sort())
})
