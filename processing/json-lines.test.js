const assert = require('node:assert/strict')
const { test } = require('node:test')
const { jsonLines } = require('../site/lib/json-lines')

const field = (key, extra) => ({ key, label: 'A label that is long enough for a line of its own', options: [{ label: 'No', value: 'false' }], ...extra })
const value = {
  name: 'Example "quoted"', cores: 2, enabled: true, nothing: null, empty: [], architecture: ['amd64', 'arm64'],
  launch_config: { file_mapping: {}, launch_form: [field('A'), field('B')] }
}
const text = lines => lines.map(({ parts }) => parts.map(([text]) => text).join('')).join('\n')
const unfolded = new Set(['launch_config', 'launch_config/launch_form/A', 'launch_config/launch_form/B'])

test('shows the same JSON in fewer lines', () => {
  const lines = jsonLines(value, value, unfolded)
  assert.deepEqual(JSON.parse(text(lines)), value)
  assert.ok(lines.length < JSON.stringify(value, null, 2).split('\n').length)
  assert.ok(text(lines).includes('"architecture": ["amd64", "arm64"],'))
  assert.ok(!lines.some(({ changed }) => changed))
  assert.deepEqual(jsonLines({}, {}, new Set()).map(({ parts }) => parts.map(([text]) => text).join('')), ['{}'])
})

test('folds the launch form', () => {
  assert.ok(text(jsonLines(value, value, new Set())).includes('"launch_config": { … }'))
  const lines = jsonLines(value.launch_config, value.launch_config, new Set())
  assert.deepEqual(lines.filter(({ folded }) => folded).map(({ path }) => path), ['launch_form/A', 'launch_form/B'])
  assert.ok(text(lines).includes('{ "key": "A", … },'))
})

test('marks what changed, also when a field joins the form', () => {
  const next = { ...value, cores: 4, launch_config: { file_mapping: {}, launch_form: [field('New'), field('A'), field('B', { required: true })] } }
  const changed = jsonLines(next, value, new Set(['launch_config'])).filter(line => line.changed).map(({ path }) => path)
  assert.deepEqual(changed, ['cores', 'launch_config/launch_form/New', 'launch_config/launch_form/B'])
})

test('folds a very long text and shows all of it when unfolded', () => {
  const long = { security_opt: ['seccomp=' + 'x'.repeat(2000)] }
  const [, , line] = jsonLines(long, {}, new Set())
  assert.deepEqual([line.path, line.folded, line.changed], ['security_opt/0', true, true])
  assert.ok(text([line]).endsWith('… 2008 characters'))
  assert.deepEqual(JSON.parse(text(jsonLines(long, long, new Set(['security_opt/0'])))), long)
})
