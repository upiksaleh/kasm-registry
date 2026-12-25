const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const test = require('node:test')
const { addSessionSettings, pageSettings } = require('./session-settings')

const root = path.join(__dirname, '..')
const definitions = fs.readdirSync(path.join(root, 'workspaces'), { withFileTypes: true })
  .filter(entry => entry.isDirectory())
  .map(({ name }) => JSON.parse(fs.readFileSync(path.join(root, 'workspaces', name, 'workspace.json'))))
const example = (image, extra) => ({ friendly_name: 'Example', compatibility: [{ image }], codeup_settings: true, ...extra })
const omz = 'codeupid/kasm-ubuntu-noble-desktop-zsh-omz:develop'

test('Kasm writes the answers where the image reads them', () => {
  const { file_mapping } = addSessionSettings(example(omz)).launch_config
  const entrypoint = fs.readFileSync(path.join(root, 'images/common/entrypoint.sh'), 'utf8')
  assert.ok(entrypoint.includes(`\nlaunch_form=${file_mapping.destination}\n`))
  assert.deepEqual([file_mapping.is_readable, file_mapping.is_writeable, file_mapping.is_executable], [true, false, false])
})

test('each desktop offers the settings its image supports', () => {
  const fields = image => addSessionSettings(example(image)).launch_config.launch_form
  const keys = image => fields(image).map(field => field.key.replace('CODEUP_', ''))
  const shells = image => fields(image).find(field => field.key === 'CODEUP_SHELL').options.map(option => option.value)
  const personal = ['GIT_NAME', 'GIT_EMAIL', 'DOTFILES', 'SUDO']
  assert.deepEqual(keys('codeupid/kasm-core-ubuntu-noble:develop'), ['USERNAME', ...personal])
  assert.deepEqual(keys('codeupid/kasm-ubuntu-noble-desktop-zsh:develop'), ['USERNAME', 'SHELL', ...personal])
  assert.deepEqual(keys(omz), ['USERNAME', 'SHELL', 'OMZ_THEME', ...personal])
  assert.deepEqual(shells(omz), ['default', 'zsh', 'bash'])
})

test('the form accepts only public HTTPS dotfiles addresses', () => {
  const form = addSessionSettings(example(omz)).launch_config.launch_form.find(field => field.key === 'CODEUP_DOTFILES')
  for (const url of ['https://github.com/me/dotfiles', 'https://git.example.com:8443/~me/dot.files.git', 'https://gitlab.com/a/b/c/']) {
    assert.match(url, new RegExp(form.validator_regex))
  }
  for (const url of ['http://github.com/me/dotfiles', 'git@github.com:me/dotfiles', 'https://github.com', 'file:///etc',
    'https://token@github.com/me/dotfiles', 'https://github.com/me/dotfiles?token=x', 'https://github.com/me/dotfiles --upload-pack=x']) {
    assert.doesNotMatch(url, new RegExp(form.validator_regex))
  }
})

test('rejects unclear or conflicting entries', () => {
  assert.deepEqual(addSessionSettings({ friendly_name: 'Plain' }), { friendly_name: 'Plain' })
  assert.throws(() => addSessionSettings(example('kasmweb/firefox:1.19.0')), /needs a codeupid image/)
  assert.throws(() => addSessionSettings(example('codeupid/kasm-ubuntu-noble-desktop-missing:develop')), /needs a codeupid image/)
  assert.throws(() => addSessionSettings(example(omz, { run_config: {} })), /its own run_config/)
  assert.throws(() => addSessionSettings(example(omz, { codeup_settings: 'true' })), /true or false/)
  assert.throws(() => addSessionSettings(example(omz, {
    compatibility: [{ image: omz }, { image: 'codeupid/kasm-core-ubuntu-noble:develop' }]
  })), /different session settings/)
})

for (const definition of definitions.filter(entry => entry.codeup_settings)) {
  test(`${definition.friendly_name} has a complete form`, () => {
    const { codeup_settings, run_config, launch_config, ...workspace } = addSessionSettings(definition)
    assert.equal(codeup_settings, undefined)
    assert.equal(workspace.friendly_name, definition.friendly_name)
    // Kasm starts containers as UID 1000 unless the entry asks for root.
    assert.deepEqual(run_config, { user: 'root', environment: { CODEUP_FORM_DOTFILES: 'true', CODEUP_FORM_SUDO: 'true' } })

    // A blank form must be valid, keep the administrator's defaults and leave sudo off.
    for (const field of launch_config.launch_form) {
      assert.deepEqual(Object.keys(field).sort(), ['allow_saving', 'display_if', 'help', 'input_type', 'key', 'label', 'options',
        'placeholder', 'required', 'validator_regex', 'validator_regex_description', 'value'])
      assert.ok(field.label && field.help)
      assert.equal(field.required, false)
      assert.equal(field.value, field.key === 'CODEUP_SUDO' ? 'false' : field.input_type === 'select' ? 'default' : null)
      if (field.input_type === 'select') assert.ok(field.options.some(option => option.value === field.value))
      for (const option of field.options) assert.deepEqual(Object.keys(option), ['label', 'value'])
      if (field.validator_regex) assert.match('', new RegExp(field.validator_regex))
    }
  })
}

test('every codeupid catalog image has a recipe', () => {
  const images = definitions.flatMap(({ compatibility }) => compatibility.map(({ image }) => image.split(':')[0]))
    .filter(image => image.startsWith('codeupid/')).map(image => image.replace('codeupid/kasm-', ''))
  assert.ok(images.length)
  assert.deepEqual(images.filter(image => !Object.hasOwn(pageSettings, image)), [])
})
