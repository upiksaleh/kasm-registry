const assert = require('node:assert/strict')
const test = require('node:test')
const { applySettings, imageFeatures, readSettings, settingErrors } = require('../site/lib/codeup-settings')

const core = 'codeupid/kasm-core-ubuntu-noble:1.19.0'
const zsh = 'codeupid/kasm-ubuntu-noble-desktop-zsh:develop'
const omz = 'codeupid/kasm-ubuntu-noble-desktop-zsh-omz:develop'

test('offers only the shells and themes in the image', () => {
  assert.deepEqual(imageFeatures(core), { shells: ['bash'], themes: false })
  assert.deepEqual(imageFeatures(zsh), { shells: ['bash', 'zsh'], themes: false })
  assert.deepEqual(imageFeatures(omz), { shells: ['bash', 'zsh'], themes: true })
  for (const image of [undefined, '', 'kasmweb/firefox:1.19.0', 'evil/codeupid/kasm-core']) {
    assert.equal(imageFeatures(image), null)
  }
})

test('writes string values and leaves out blank ones', () => {
  const settings = { CODEUP_USERNAME: ' dev ', CODEUP_SHELL: 'zsh', CODEUP_SUDO: 'false', CODEUP_GIT_NAME: ' ' }
  assert.deepEqual(applySettings({ friendly_name: 'Dev' }, settings, zsh), {
    friendly_name: 'Dev',
    run_config: { user: 'root', environment: { CODEUP_USERNAME: 'dev', CODEUP_SHELL: 'zsh', CODEUP_SUDO: 'false' } }
  })
  assert.deepEqual(applySettings({ friendly_name: 'Dev' }, {}, zsh), { friendly_name: 'Dev', run_config: { user: 'root' } })
})

test('keeps the rest of run_config', () => {
  const workspace = { run_config: { hostname: 'kasm', user: 'root', environment: { TZ: 'Asia/Makassar', CODEUP_USERNAME: 'old' } } }
  const settings = readSettings(workspace)
  assert.deepEqual(settings, { CODEUP_USERNAME: 'old' })
  assert.deepEqual(applySettings(workspace, settings, core), workspace)
  assert.deepEqual(applySettings(workspace, { CODEUP_USERNAME: '' }, core),
    { run_config: { hostname: 'kasm', user: 'root', environment: { TZ: 'Asia/Makassar' } } })
  assert.equal(workspace.run_config.environment.CODEUP_USERNAME, 'old')
  assert.equal(applySettings(workspace, {}, 'kasmweb/firefox:1.19.0'), workspace)
})

test('drops a shell or theme missing from the image', () => {
  const settings = { CODEUP_SHELL: 'zsh', CODEUP_OMZ_THEME: 'ys' }
  assert.deepEqual(applySettings({}, settings, core), { run_config: { user: 'root' } })
  assert.deepEqual(applySettings({}, settings, omz), { run_config: { user: 'root', environment: settings } })
})

test('starts the image as root, which Kasm does not do by default', () => {
  assert.equal(applySettings({ run_config: { user: '1000' } }, {}, core).run_config.user, 'root')
})

test('shows the sudo field only when users may choose', () => {
  const workspace = {
    run_config: { user: 'root', environment: { CODEUP_FORM_SUDO: 'true' } },
    launch_config: { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }, { key: 'CODEUP_SUDO' }] }
  }
  assert.deepEqual(readSettings(workspace), { CODEUP_SUDO: 'form' })
  assert.deepEqual(applySettings(workspace, { CODEUP_SUDO: 'form' }, core), workspace)
  for (const CODEUP_SUDO of ['', 'false', 'true']) {
    const result = applySettings(workspace, { CODEUP_SUDO }, core)
    assert.equal(result.run_config.environment?.CODEUP_FORM_SUDO, undefined)
    assert.equal(result.run_config.environment?.CODEUP_SUDO, CODEUP_SUDO || undefined)
    assert.deepEqual(result.launch_config, { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }] })
  }
  assert.equal(workspace.launch_config.launch_form.length, 2)
})

test('reports names the image would reject', () => {
  assert.deepEqual(settingErrors({ CODEUP_USERNAME: 'auto', CODEUP_OMZ_THEME: 'wezm+' }, omz), {})
  assert.deepEqual(Object.keys(settingErrors({ CODEUP_USERNAME: 'Dev User', CODEUP_OMZ_THEME: '../ys' }, omz)),
    ['CODEUP_USERNAME', 'CODEUP_OMZ_THEME'])
  assert.deepEqual(settingErrors({ CODEUP_OMZ_THEME: '../ys' }, zsh), {})
})
