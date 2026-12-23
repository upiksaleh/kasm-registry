const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const sharp = require('sharp')
const { renderIcon } = require('./icons')

const root = path.resolve(__dirname, '..')
const folder = path.join(root, 'workspaces/example')
const example = { image_src: 'example.png', icon: { source: 'workspaces/desktop.svg' } }

test('role icons have transparent corners and a small studio badge', async () => {
  const { image, separateBadge } = await renderIcon(folder, example)
  const { data, info } = await sharp(image).raw().toBuffer({ resolveWithObject: true })
  assert.deepEqual([info.width, info.height, info.channels], [256, 256, 4])
  assert.equal(data[3], 0)
  const pixel = (256 * 185 + 185) * 4
  assert.deepEqual([...data.subarray(pixel, pixel + 4)], [8, 124, 115, 255])
  assert.equal(separateBadge, false)
})

test('the Firefox file stays byte-identical and uses a separate studio mark', async () => {
  const firefox = path.join(root, 'workspaces/firefox')
  const result = await renderIcon(firefox, require('../workspaces/firefox/workspace.json'))
  assert.deepEqual(result.image, fs.readFileSync(path.join(root, 'assets/icons/applications/firefox.png')))
  assert.equal(result.separateBadge, true)
})

test('all source icons resolve offline and filenames are unique', async () => {
  const used = new Set()
  for (const name of fs.readdirSync(path.join(root, 'workspaces'))) {
    const dir = path.join(root, 'workspaces', name)
    if (!fs.existsSync(path.join(dir, 'workspace.json'))) continue
    const workspace = JSON.parse(fs.readFileSync(path.join(dir, 'workspace.json')))
    assert.ok(!used.has(workspace.image_src))
    used.add(workspace.image_src)
    const { image, mark } = await renderIcon(dir, workspace)
    assert.ok(image.length)
    if (workspace.icon?.feature) assert.ok(mark.length)
  }
})

test('bad paths, shared output names and multiple feature badges are rejected', async () => {
  await assert.rejects(renderIcon(folder, { ...example, image_src: 'shared.png' }), /filename/)
  await assert.rejects(renderIcon(folder, { image_src: '../x.png' }), /filename/)
  await assert.rejects(renderIcon(folder, { ...example, icon: { source: '../other.svg' } }), /primary/)
  await assert.rejects(renderIcon(folder, { ...example, icon: { ...example.icon, feature: ['x', 'y'] } }), /one feature/)
})
