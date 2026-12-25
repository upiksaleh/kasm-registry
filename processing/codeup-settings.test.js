const assert = require('node:assert/strict')
const test = require('node:test')
const { pageSettings } = require('./session-settings')
const { applySettings, canAsk, pageFields, readSettings, settingErrors } = require('../site/lib/codeup-settings')(pageSettings)

const core = 'codeupid/kasm-core-ubuntu-noble:1.19.0'
const zsh = 'codeupid/kasm-ubuntu-noble-desktop-zsh:develop'
const omz = 'codeupid/kasm-ubuntu-noble-desktop-zsh-omz:develop'

test('offers only the shells and themes in the image', () => {
  const values = (image, key) => pageFields(image).find(field => field.key === key)?.options.map(option => option.value)
  assert.deepEqual(values(core, 'CODEUP_SHELL'), ['auto', 'bash'])
  assert.deepEqual(values(zsh, 'CODEUP_SHELL'), ['auto', 'zsh', 'bash'])
  assert.deepEqual(values(omz, 'CODEUP_SHELL'), ['auto', 'zsh', 'bash'])
  assert.deepEqual([core, zsh, omz].map(image => values(image, 'CODEUP_OMZ_THEME')), [undefined, undefined, []])
  for (const image of [undefined, '', 'kasmweb/firefox:1.19.0', 'evil/codeupid/kasm-core-ubuntu-noble', 'codeupid/kasm-unknown', 'codeupid/kasm-constructor']) {
    assert.equal(pageFields(image), null)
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
  const settings = readSettings(workspace, core)
  assert.deepEqual(settings, { CODEUP_USERNAME: 'old' })
  assert.deepEqual(applySettings(workspace, settings, core), workspace)
  assert.deepEqual(applySettings(workspace, { CODEUP_USERNAME: '' }, core),
    { run_config: { hostname: 'kasm', user: 'root', environment: { TZ: 'Asia/Makassar' } } })
  assert.equal(workspace.run_config.environment.CODEUP_USERNAME, 'old')
  assert.equal(applySettings(workspace, {}, 'kasmweb/firefox:1.19.0'), workspace)
})

test('keeps the permissions of the Docker entry and leaves sudo out', () => {
  const docker = 'codeupid/kasm-ubuntu-noble-desktop-docker:develop'
  const container = { cap_add: ['SYS_ADMIN'], security_opt: ['apparmor=unconfined'], devices: ['/dev/fuse'] }
  const workspace = { run_config: { user: 'root', ...container, environment: { CODEUP_SUDO: 'true', CODEUP_FORM_SUDO: 'true' } } }
  assert.equal(pageFields(docker).some(field => field.key === 'CODEUP_SUDO'), false)
  assert.deepEqual(applySettings(workspace, { ...readSettings(workspace, docker), CODEUP_USERNAME: 'dev' }, docker),
    { run_config: { user: 'root', ...container, environment: { CODEUP_USERNAME: 'dev' } } })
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
  assert.deepEqual(readSettings(workspace, core), { CODEUP_SUDO: 'form' })
  assert.deepEqual(applySettings(workspace, { CODEUP_SUDO: 'form' }, core), workspace)
  for (const CODEUP_SUDO of ['', 'false', 'true']) {
    const result = applySettings(workspace, { CODEUP_SUDO }, core)
    assert.equal(result.run_config.environment?.CODEUP_FORM_SUDO, undefined)
    assert.equal(result.run_config.environment?.CODEUP_SUDO, CODEUP_SUDO || undefined)
    assert.deepEqual(result.launch_config, { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }] })
  }
  assert.equal(workspace.launch_config.launch_form.length, 2)
})

test('lets administrators turn off the dotfiles field and still set a shared repository', () => {
  const dotfiles = 'https://github.com/team/dotfiles'
  const workspace = {
    run_config: { user: 'root', environment: { CODEUP_FORM_DOTFILES: 'true' } },
    launch_config: { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }, { key: 'CODEUP_DOTFILES' }] }
  }
  assert.deepEqual(applySettings(workspace, readSettings(workspace, core), core), workspace)
  assert.deepEqual(applySettings(workspace, { CODEUP_FORM_DOTFILES: 'false', CODEUP_DOTFILES: dotfiles }, core), {
    run_config: { user: 'root', environment: { CODEUP_FORM_DOTFILES: 'false', CODEUP_DOTFILES: dotfiles } },
    launch_config: { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }] }
  })
  assert.deepEqual(Object.keys(settingErrors({ CODEUP_DOTFILES: 'git@github.com:team/dotfiles' }, core)), ['CODEUP_DOTFILES'])
})

test('lets administrators choose which features users can pick', () => {
  const workspace = {
    run_config: { user: 'root', environment: { CODEUP_FORM_INSTALL_HELM: 'true' } },
    launch_config: { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }, { key: 'CODEUP_INSTALL_HELM' }] }
  }
  const settings = readSettings(workspace, core)
  assert.deepEqual(settings, { CODEUP_INSTALL_HELM: 'form' })
  assert.deepEqual(applySettings(workspace, settings, core), workspace)

  // Users stop choosing Helm, everyone gets kubectl and Terraform joins the form.
  const result = applySettings(workspace, {
    CODEUP_INSTALL_HELM: 'false', CODEUP_INSTALL_KUBECTL: 'true', CODEUP_INSTALL_TERRAFORM: 'form'
  }, core)
  assert.deepEqual(result.run_config.environment,
    { CODEUP_INSTALL_HELM: 'false', CODEUP_INSTALL_KUBECTL: 'true', CODEUP_FORM_INSTALL_TERRAFORM: 'true' })
  const [username, terraform, ...rest] = result.launch_config.launch_form
  assert.deepEqual([username.key, terraform.key, terraform.value, rest], ['CODEUP_USERNAME', 'CODEUP_INSTALL_TERRAFORM', 'false', []])
  assert.equal(workspace.launch_config.launch_form.length, 2)

  // Other fields and entries without a launch form cannot get one here.
  assert.equal(canAsk(workspace, 'CODEUP_INSTALL_TERRAFORM', core), true)
  assert.equal(canAsk(workspace, 'CODEUP_SUDO', core), false)
  assert.equal(canAsk({}, 'CODEUP_INSTALL_TERRAFORM', core), false)
  assert.equal(canAsk(workspace, 'CODEUP_INSTALL_TERRAFORM', 'kasmweb/firefox:1.19.0'), false)
})

test('reports names the image would reject', () => {
  assert.deepEqual(settingErrors({ CODEUP_USERNAME: 'auto', CODEUP_OMZ_THEME: 'wezm+' }, omz), {})
  assert.deepEqual(Object.keys(settingErrors({ CODEUP_USERNAME: 'Dev User', CODEUP_OMZ_THEME: '../ys' }, omz)),
    ['CODEUP_USERNAME', 'CODEUP_OMZ_THEME'])
  assert.deepEqual(settingErrors({ CODEUP_OMZ_THEME: '../ys' }, zsh), {})
})
