const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const { readIcon } = require('./icons')

const root = path.resolve(__dirname, '..')
const folder = path.join(root, 'workspaces/example')
const example = { image_src: 'example.svg', icon: { source: 'workspaces/desktop.svg' } }

test('each workspace uses one unchanged icon with a unique output name', () => {
  const used = new Set()
  for (const name of fs.readdirSync(path.join(root, 'workspaces'))) {
    const dir = path.join(root, 'workspaces', name)
    if (!fs.existsSync(path.join(dir, 'workspace.json'))) continue
    const workspace = JSON.parse(fs.readFileSync(path.join(dir, 'workspace.json')))
    assert.ok(!used.has(workspace.image_src))
    used.add(workspace.image_src)
    const image = readIcon(dir, workspace)
    assert.ok(image.length)
    if (workspace.icon) {
      assert.deepEqual(Object.keys(workspace.icon), ['source'])
      assert.deepEqual(image, fs.readFileSync(path.join(root, 'assets/icons', workspace.icon.source)))
    }
  }
})

test('shared SVG and workspace-local files pass through unchanged', () => {
  const svg = fs.readFileSync(path.join(root, 'assets/icons/workspaces/desktop.svg'))
  assert.deepEqual(readIcon(folder, example), svg)
  assert.deepEqual(readIcon(path.join(root, 'assets/icons/workspaces'), { image_src: 'desktop.svg' }), svg)
})

test('unsafe paths and incorrect output names or formats are rejected', () => {
  assert.throws(() => readIcon(folder, { ...example, image_src: 'shared.svg' }), /filename/)
  assert.throws(() => readIcon(folder, { ...example, image_src: 'example.png' }), /filename/)
  assert.throws(() => readIcon(folder, { image_src: '../x.png' }), /filename/)
  assert.throws(() => readIcon(folder, { ...example, icon: { source: '../other.svg' } }), /source/)
})
