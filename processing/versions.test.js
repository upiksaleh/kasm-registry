const assert = require('node:assert/strict')
const test = require('node:test')
const { listVersions, majorMinor } = require('../site/lib/versions')

test('lists 1.20 as its own version, newest first', () => {
  const workspaces = [
    { compatibility: [{ version: '1.9.x' }, { version: '1.19.x' }] },
    { compatibility: [{ version: '1.20.x' }, { version: '1.19.0' }] },
    {}
  ]
  assert.deepEqual(listVersions(workspaces), ['1.20', '1.19', '1.9'])
})

test('keeps the trailing zero of 1.20', () => {
  assert.equal(majorMinor('1.20.x'), '1.20')
})
