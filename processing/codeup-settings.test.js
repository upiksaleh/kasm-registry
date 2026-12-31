const assert = require('node:assert/strict')
const test = require('node:test')
const { addSessionSettings, pageSettings } = require('./session-settings')
const { applySettings, canAsk, installed, pageFields, readSettings, settingErrors, shellForAll } = require('../site/lib/codeup-settings')(pageSettings)

const core = 'codeupid/kasm-core-ubuntu-noble:1.19.0'
const zsh = 'codeupid/kasm-core-ubuntu-noble-zsh:develop'
const omz = 'codeupid/kasm-core-ubuntu-noble-zsh-omz:develop'

test('offers only the shells and themes in the image', () => {
  const values = (image, key) => pageFields(image).find(field => field.key === key)?.options.map(option => option.value)
  assert.deepEqual(values(core, 'CODEUP_SHELL'), ['auto', 'bash'])
  assert.deepEqual(values(zsh, 'CODEUP_SHELL'), ['auto', 'zsh', 'bash'])
  assert.deepEqual(values(omz, 'CODEUP_SHELL'), ['auto', 'zsh', 'bash'])
  // Administrators choose for the shells that a session can install, next to the ones in the image.
  const installs = image => pageFields(image).map(field => field.key).filter(key => /^CODEUP_INSTALL_.*ZSH$/.test(key))
  assert.deepEqual([core, zsh, omz].map(installs), [['CODEUP_INSTALL_ZSH', 'CODEUP_INSTALL_OH_MY_ZSH'], ['CODEUP_INSTALL_OH_MY_ZSH'], []])
  assert.deepEqual(values(core, 'CODEUP_INSTALL_ZSH'), ['false', 'true', 'form'])
  assert.deepEqual([core, zsh, omz].map(image => values(image, 'CODEUP_OMZ_THEME')), [[], [], []])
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
  const docker = 'codeupid/kasm-core-ubuntu-noble-docker:develop'
  const container = { cap_add: ['SYS_ADMIN'], security_opt: ['apparmor=unconfined'], devices: ['/dev/fuse'] }
  const workspace = { run_config: { user: 'root', ...container, environment: { CODEUP_SUDO: 'true', CODEUP_FORM_SUDO: 'true' } } }
  // Root in its container could take over the server.
  assert.deepEqual(pageFields(docker).map(({ key }) => key).filter(key => key === 'CODEUP_SUDO' || key.endsWith('EXTRA_PACKAGES')), [])
  assert.deepEqual(applySettings(workspace, { ...readSettings(workspace, docker), CODEUP_USERNAME: 'dev' }, docker),
    { run_config: { user: 'root', ...container, environment: { CODEUP_USERNAME: 'dev' } } })
})

test('drops a shell missing from the image', () => {
  const settings = { CODEUP_SHELL: 'zsh', CODEUP_OMZ_THEME: 'ys' }
  assert.deepEqual(applySettings({}, settings, core), { run_config: { user: 'root', environment: { CODEUP_OMZ_THEME: 'ys' } } })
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
  const field = key => pageSettings['kasm-core-ubuntu-noble'].form.find(field => field.key === key)
  const workspace = {
    run_config: { user: 'root', environment: { CODEUP_FORM_INSTALL_HELM: 'true' } },
    launch_config: { file_mapping: {}, launch_form: [{ key: 'CODEUP_USERNAME' }, field('CODEUP_INSTALL_HELM')] }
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

  // A second tool of its group brings the question of the group, and without it the question is gone.
  const both = applySettings(workspace, { CODEUP_INSTALL_HELM: 'form', CODEUP_INSTALL_KUBECTL: 'form', CODEUP_INSTALL_K9S: 'true' }, core)
  const [, group, helm, kubectl] = both.launch_config.launch_form
  assert.deepEqual([group.key, group.help, helm.key, kubectl.key], ['CODEUP_GROUP_KUBERNETES', 'Helm, kubectl.', 'CODEUP_INSTALL_HELM', 'CODEUP_INSTALL_KUBECTL'])
  assert.deepEqual(helm.display_if, [{ key: 'CODEUP_GROUP_KUBERNETES', value_regex: 'choose' }])
  assert.deepEqual(applySettings(both, { CODEUP_INSTALL_HELM: 'form' }, core), workspace)

  // Other fields and entries without a launch form cannot get one here.
  assert.equal(canAsk(workspace, 'CODEUP_INSTALL_TERRAFORM', core), true)
  assert.equal(canAsk(workspace, 'CODEUP_SUDO', core), false)
  assert.equal(canAsk({}, 'CODEUP_INSTALL_TERRAFORM', core), false)
  assert.equal(canAsk(workspace, 'CODEUP_INSTALL_TERRAFORM', 'kasmweb/firefox:1.19.0'), false)
})

test('lets administrators choose the shells that users can pick', () => {
  const published = addSessionSettings({ friendly_name: 'Example', compatibility: [{ image: core }], codeup_settings: true })
  const settings = readSettings(published, core)
  assert.equal(settings.CODEUP_INSTALL_ZSH, 'form')
  assert.equal(settings.CODEUP_INSTALL_OH_MY_ZSH, 'form')
  assert.deepEqual(applySettings(published, settings, core), published)
  const form = change => {
    const { run_config, launch_config } = applySettings(published, { ...settings, ...change }, core)
    const find = key => launch_config.launch_form.find(field => field.key === key)
    return [find('CODEUP_SHELL')?.options.map(({ value }) => value),
      ['CODEUP_INSTALL_OH_MY_ZSH', 'CODEUP_OMZ_THEME'].filter(find).join(),
      Object.entries(run_config.environment).filter(([key]) => key.endsWith('ZSH')).map(([key, value]) => `${key}=${value}`)]
  }
  const both = 'CODEUP_INSTALL_OH_MY_ZSH,CODEUP_OMZ_THEME'
  assert.deepEqual(form({}), [['default', 'zsh', 'bash'], both,
    ['CODEUP_FORM_INSTALL_ZSH=true', 'CODEUP_FORM_INSTALL_OH_MY_ZSH=true']])
  assert.deepEqual(form({ CODEUP_INSTALL_OH_MY_ZSH: 'false' }), [['default', 'zsh', 'bash'], '',
    ['CODEUP_FORM_INSTALL_ZSH=true', 'CODEUP_INSTALL_OH_MY_ZSH=false']])
  // Oh My Zsh brings Zsh, so people can still take Bash.
  assert.deepEqual(form({ CODEUP_INSTALL_ZSH: 'false' }), [['default', 'bash'], both,
    ['CODEUP_INSTALL_ZSH=false', 'CODEUP_FORM_INSTALL_OH_MY_ZSH=true']])
  // If everyone gets Oh My Zsh, only its theme is left to choose.
  assert.deepEqual(form({ CODEUP_INSTALL_ZSH: '', CODEUP_INSTALL_OH_MY_ZSH: 'true' }),
    [['default', 'bash'], 'CODEUP_OMZ_THEME', ['CODEUP_INSTALL_OH_MY_ZSH=true']])
  // The form starts with the theme of the administrator, also one that it does not list.
  for (const theme of ['ys', 'agnoster']) {
    const { value, options } = applySettings(published, { ...settings, CODEUP_OMZ_THEME: theme }, core).launch_config.launch_form
      .find(({ key }) => key === 'CODEUP_OMZ_THEME')
    assert.deepEqual([value, options.filter(option => option.value === theme).length], [theme, 1])
  }
  // Bash alone is not a choice.
  assert.deepEqual(form({ CODEUP_INSTALL_ZSH: '', CODEUP_INSTALL_OH_MY_ZSH: '' }), [undefined, '', []])
  // Turning everything off and on again gives the same form.
  const off = applySettings(published, {}, core)
  assert.deepEqual(off.launch_config.launch_form.map(({ key }) => key), ['CODEUP_USERNAME', 'CODEUP_GIT_NAME', 'CODEUP_GIT_EMAIL'])
  const tools = Object.fromEntries(Object.entries(settings).filter(([key]) => key.startsWith('CODEUP_INSTALL_')))
  assert.deepEqual(applySettings(off, tools, core).launch_config.launch_form,
    published.launch_config.launch_form.filter(({ key }) => !['CODEUP_SSH_KEY', 'CODEUP_REPOSITORY', 'CODEUP_DOTFILES', 'CODEUP_SUDO'].includes(key)))
})

test('leaves extra packages to the administrator', () => {
  const publish = codeup_settings => addSessionSettings({ friendly_name: 'Example', compatibility: [{ image: core }], codeup_settings })
  const extra = ({ run_config, launch_config }) => [
    launch_config.launch_form.filter(({ key }) => key.endsWith('EXTRA_PACKAGES')).map(({ key, display_if }) => [key.replace('CODEUP_', ''), display_if]),
    Object.keys(run_config.environment).filter(key => key.endsWith('EXTRA_PACKAGES'))
  ]
  const published = publish(true)
  assert.deepEqual(extra(published), [[], []])
  // The names follow a yes. An entry of someone else's catalog can offer them too.
  const offered = [[['INSTALL_EXTRA_PACKAGES', null],
    ['EXTRA_PACKAGES', [{ key: 'CODEUP_INSTALL_EXTRA_PACKAGES', value_regex: 'true' }]]], ['CODEUP_FORM_INSTALL_EXTRA_PACKAGES']]
  assert.deepEqual(extra(publish({ features: ['extra-packages'] })), offered)
  const apply = change => extra(applySettings(published, { ...readSettings(published, core), ...change }, core))
  assert.deepEqual(apply({ CODEUP_INSTALL_EXTRA_PACKAGES: 'form' }), offered)
  // The image ignores other names when everyone gets those of the administrator, so the form does not ask.
  assert.deepEqual(apply({ CODEUP_INSTALL_EXTRA_PACKAGES: 'true', CODEUP_EXTRA_PACKAGES: 'nano' }),
    [[], ['CODEUP_INSTALL_EXTRA_PACKAGES', 'CODEUP_EXTRA_PACKAGES']])
})

test('tells what an image does on its own', () => {
  const field = (image, key) => pageFields(image).find(field => field.key === key)
  assert.deepEqual([core, zsh, omz].map(image => field(image, 'CODEUP_SHELL').default), ['bash', 'zsh', 'zsh'])
  assert.deepEqual([core, zsh, omz].map(image => installed(image).filter(name => name.includes('zsh'))), [[], ['zsh'], ['zsh', 'oh-my-zsh']])
  assert.deepEqual([field(core, 'CODEUP_INSTALL_HELM').feature, field(core, 'CODEUP_INSTALL_HELM').default], ['helm', 'false'])
  assert.deepEqual([field(core, 'CODEUP_FORM_SSH').feature, field(core, 'CODEUP_FORM_SSH').default], ['ssh', 'false'])
  assert.deepEqual(installed('kasmweb/firefox:1.19.0'), [])
  // A shell that every session installs takes the place of the one in the image.
  assert.equal(shellForAll({ CODEUP_INSTALL_ZSH: 'form' }, core), undefined)
  assert.equal(shellForAll({ CODEUP_INSTALL_ZSH: 'true', CODEUP_INSTALL_OH_MY_ZSH: 'true' }, core), 'zsh')
  assert.equal(shellForAll({ CODEUP_INSTALL_OH_MY_ZSH: 'true' }, zsh), 'zsh')
})

test('reports names the image would reject', () => {
  assert.deepEqual(settingErrors({ CODEUP_USERNAME: 'auto', CODEUP_OMZ_THEME: 'wezm+' }, omz), {})
  assert.deepEqual(Object.keys(settingErrors({ CODEUP_USERNAME: 'Dev User', CODEUP_OMZ_THEME: '../ys' }, omz)),
    ['CODEUP_USERNAME', 'CODEUP_OMZ_THEME'])
  assert.deepEqual(settingErrors({ CODEUP_OMZ_THEME: '../ys' }, 'kasmweb/firefox:1.19.0'), {})
})
