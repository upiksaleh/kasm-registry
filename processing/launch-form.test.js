const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const test = require('node:test')
const { imageFeatures } = require('../site/lib/codeup-settings')

const root = path.join(__dirname, '..')
const entrypoint = fs.readFileSync(path.join(root, 'images/common/entrypoint.sh'), 'utf8')
const reader = fs.readFileSync(path.join(root, 'images/common/launch-form.py'), 'utf8')
const accepted = reader.match(/^KEYS = \(([^)]*)\)/m)[1].match(/CODEUP_\w+/g)
const definitions = fs.readdirSync(path.join(root, 'workspaces')).map(folder =>
  JSON.parse(fs.readFileSync(path.join(root, 'workspaces', folder, 'workspace.json'))))

test('keeps the sudo permission with the administrator', () => {
  assert.ok(accepted.includes('CODEUP_SUDO') && !accepted.includes('CODEUP_FORM_SUDO'))
})

for (const { friendly_name: name, compatibility, launch_config: config, run_config } of definitions) {
  const features = imageFeatures(compatibility[0].image)
  if (!features) {
    test(`${name} has no launch form`, () => assert.equal(config, undefined))
    continue
  }
  test(`${name} offers settings its image supports`, () => {
    const { destination, is_readable, is_writeable, is_executable } = config.file_mapping
    assert.ok(entrypoint.includes(`launch_form=${destination}\n`))
    assert.deepEqual([is_readable, is_writeable, is_executable], [true, false, false])

    const fields = new Map(config.launch_form.map(field => [field.key, field]))
    assert.equal(fields.size, config.launch_form.length)
    assert.deepEqual([...fields.keys()].filter(key => !accepted.includes(key)), [])
    assert.equal(fields.has('CODEUP_SHELL'), features.shells.length > 1)
    assert.equal(fields.has('CODEUP_OMZ_THEME'), features.themes)
    const shells = fields.get('CODEUP_SHELL')?.options.map(option => option.value) || []
    assert.deepEqual(shells.filter(shell => shell !== 'default' && !features.shells.includes(shell)), [])

    // Kasm starts containers as UID 1000 unless the entry asks for root.
    assert.deepEqual(run_config, { user: 'root', environment: { CODEUP_FORM_SUDO: 'true' } })
    assert.deepEqual(fields.get('CODEUP_SUDO').options.map(option => option.value), ['false', 'true'])

    // A blank form must be valid, keep the administrator's defaults and leave sudo off.
    for (const field of fields.values()) {
      assert.equal(field.required, false)
      assert.equal(field.value, field.key === 'CODEUP_SUDO' ? 'false' : field.input_type === 'select' ? 'default' : null)
      if (field.validator_regex) assert.match('', new RegExp(field.validator_regex))
    }
  })
}
