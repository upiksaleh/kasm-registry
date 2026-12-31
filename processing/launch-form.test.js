const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const test = require('node:test')
const { addSessionSettings } = require('./session-settings')

const root = path.join(__dirname, '..')
const definitions = fs.readdirSync(path.join(root, 'workspaces'), { withFileTypes: true })
  .filter(entry => entry.isDirectory())
  .map(({ name }) => JSON.parse(fs.readFileSync(path.join(root, 'workspaces', name, 'workspace.json'))))
const example = (image, extra) => ({ friendly_name: 'Example', compatibility: [{ image }], codeup_settings: true, ...extra })
const omz = 'codeupid/kasm-core-ubuntu-noble-zsh-omz:develop'
const docker = 'codeupid/kasm-core-ubuntu-noble-docker:develop'

test('Kasm writes the answers where the image reads them', () => {
  const { file_mapping } = addSessionSettings(example(omz)).launch_config
  const entrypoint = fs.readFileSync(path.join(root, 'common/entrypoint.sh'), 'utf8')
  assert.ok(entrypoint.includes(`\nlaunch_form=${file_mapping.destination}\n`))
  assert.deepEqual([file_mapping.is_readable, file_mapping.is_writeable, file_mapping.is_executable], [true, false, false])
})

test('each desktop offers the settings its image supports', () => {
  const fields = image => addSessionSettings(example(image, { codeup_settings: { features: [] } })).launch_config.launch_form
  const keys = image => fields(image).map(field => field.key.replace('CODEUP_', ''))
  const shells = image => fields(image).find(field => field.key === 'CODEUP_SHELL').options.map(option => option.value)
  const personal = ['GIT_NAME', 'GIT_EMAIL', 'SSH_KEY', 'REPOSITORY', 'DOTFILES', 'SUDO']
  assert.deepEqual(keys('codeupid/kasm-core-ubuntu-noble:develop'), ['USERNAME', ...personal])
  assert.deepEqual(keys('codeupid/kasm-core-ubuntu-noble-zsh:develop'), ['USERNAME', 'SHELL', ...personal])
  assert.deepEqual(keys(omz), ['USERNAME', 'SHELL', 'OMZ_THEME', ...personal])
  assert.deepEqual(shells(omz), ['default', 'zsh', 'bash'])
  // Root in that container could take over the server, so sudo is not on offer.
  assert.deepEqual(keys(docker), keys(omz).filter(key => key !== 'SUDO'))
})

test('only the Docker and GNOME entries give their container more permissions', () => {
  const extra = Object.fromEntries(definitions.map(definition => {
    const { user, shm_size, environment, ...rest } = addSessionSettings(definition).run_config || {}
    return [definition.friendly_name, rest]
  }).filter(([, rest]) => Object.keys(rest).length))
  // features/docker/test.sh and features/gnome/test.sh use exactly these.
  assert.deepEqual(extra, {
    'Ubuntu 24 Docker': {
      cap_add: ['SYS_ADMIN'],
      security_opt: ['apparmor=unconfined'],
      devices: ['/dev/fuse:/dev/fuse:rwm', '/dev/net/tun:/dev/net/tun:rwm']
    },
    'Ubuntu 26 GNOME': { security_opt: ['writable-cgroups=true'], tmpfs: { '/run': '' } }
  })
  for (const container of [{}, { privileged: true }, { cap_add: 'SYS_ADMIN' }, { volumes: ['/var/run/docker.sock'] },
    { tmpfs: ['/run'] }, { tmpfs: { '/run': 1 } }]) {
    assert.throws(() => addSessionSettings(example(docker, { codeup_settings: { container } })), /can be in container/)
  }
})

test('every entry offers what its image does not have', () => {
  const all = {
    EVERYDAY: ['BASIC_TOOLS', 'DATABASE_CLIENTS', 'GITHUB_CLI', 'LAZYGIT', 'NEOVIM', 'NETWORK_TOOLS', 'STARSHIP'],
    LANGUAGES: ['BUILD_TOOLS', 'GO', 'JAVA', 'MISE', 'NODE', 'PHP', 'UV'],
    KUBERNETES: ['HELM', 'HELMFILE', 'K9S', 'KUBECTL', 'KUBECTX', 'STERN'],
    INFRASTRUCTURE: ['AGE', 'ANSIBLE', 'OPENTOFU', 'RCLONE', 'RESTIC', 'SOPS', 'TERRAFORM', 'TERRAGRUNT', 'TFLINT', 'TRIVY'],
    AI: ['CLAUDE_CODE', 'CODEX_CLI', 'COPILOT_CLI', 'OPENCODE'],
    NETWORKS: ['CLOUDFLARED', 'NETBIRD', 'TAILSCALE'],
    APPS: ['DBEAVER', 'FILEZILLA', 'FIREFOX', 'KEEPASSXC', 'LIBREOFFICE', 'REMMINA', 'VSCODIUM']
  }
  for (const definition of definitions.filter(entry => entry.codeup_settings)) {
    const { launch_config: { launch_form }, run_config: { environment } } = addSessionSettings(definition)
    const image = definition.compatibility[0].image
    const zsh = image.includes('-zsh') || image.includes('-docker')
    const framework = image.includes('-omz') || image.includes('-docker')
    // The images with one app have Firefox already.
    const firefox = /(codex|claude)-desktop/.test(image)
    const groups = { ...all, APPS: all.APPS.filter(name => !firefox || name !== 'FIREFOX') }
    const tools = Object.values(groups).flat()
    const keys = launch_form.map(({ key }) => key.replace('CODEUP_', ''))
    assert.deepEqual(keys.filter(key => key.startsWith('INSTALL_')), [...framework ? [] : ['OH_MY_ZSH'], ...tools].map(name => 'INSTALL_' + name))
    // Oh My Zsh is not a shell. Its field and the theme follow the shell.
    const shell = launch_form.find(({ key }) => key === 'CODEUP_SHELL')
    assert.deepEqual(shell.options.map(({ value }) => value), ['default', 'zsh', 'bash'], image)
    assert.deepEqual(keys.slice(1, framework ? 3 : 4), ['SHELL', ...framework ? [] : ['INSTALL_OH_MY_ZSH'], 'OMZ_THEME'])
    assert.equal(environment.CODEUP_FORM_INSTALL_ZSH, zsh ? undefined : 'true')
    assert.equal(environment.CODEUP_FORM_INSTALL_OH_MY_ZSH, framework ? undefined : 'true')
    // An image without Oh My Zsh would take "default" for the name of a theme.
    const theme = launch_form.find(({ key }) => key === 'CODEUP_OMZ_THEME')
    assert.equal(theme.value, framework ? 'default' : 'robbyrussell')
    assert.equal(theme.options.some(({ value }) => value === 'default'), framework)
    // The tools follow the question of their group, which shows them once the answer is "choose".
    assert.deepEqual(keys.slice(keys.indexOf('GROUP_EVERYDAY')),
      Object.entries(groups).flatMap(([group, names]) => ['GROUP_' + group, ...names.map(name => 'INSTALL_' + name)]))
    for (const { key, display_if } of launch_form) {
      const [group] = Object.entries(groups).find(([, names]) => names.includes(key.replace('CODEUP_INSTALL_', ''))) || []
      // Kasm 1.17 to 1.19 compares value_regex with the answer as plain text. A pattern there hides the field from everyone.
      assert.deepEqual(display_if, group ? [{ key: 'CODEUP_GROUP_' + group, value_regex: 'choose' }] : null)
    }
    assert.equal(launch_form.find(({ key }) => key === 'CODEUP_GROUP_KUBERNETES').help, 'Helm, Helmfile, k9s, kubectl, kubectx, Stern.')
  }
})

test('a group asks only when it has more than one tool to offer', () => {
  const form = features => addSessionSettings(example(omz, { codeup_settings: { features } })).launch_config.launch_form
    .filter(({ key }) => /_(GROUP|INSTALL)_/.test(key)).map(({ key, help, display_if }) => [key.replace('CODEUP_', ''), Boolean(display_if), help])
  assert.deepEqual(form(['kubectl', 'uv']).map(([key, hidden]) => [key, hidden]), [['INSTALL_UV', false], ['INSTALL_KUBECTL', false]])
  assert.deepEqual(form(['kubectl', 'helm', 'uv']).map(([key, hidden]) => [key, hidden]),
    [['INSTALL_UV', false], ['GROUP_KUBERNETES', false], ['INSTALL_HELM', true], ['INSTALL_KUBECTL', true]])
  assert.equal(form(['kubectl', 'helm'])[0][2], 'Helm, kubectl.')
})

test('an entry can limit which features users can pick', () => {
  const settings = features => addSessionSettings(example(omz, { codeup_settings: { features } }))
  const plain = settings([])
  const picked = settings(['terraform', 'kubectl'])
  const added = picked.launch_config.launch_form.slice(plain.launch_config.launch_form.length)
  assert.deepEqual(picked.launch_config.launch_form.slice(0, -2), plain.launch_config.launch_form)
  assert.deepEqual(added.map(({ key, value, options }) => [key, value, options.map(option => option.value)]),
    ['KUBECTL', 'TERRAFORM'].map(name => ['CODEUP_INSTALL_' + name, 'false', ['false', 'true']]))
  assert.deepEqual(picked.run_config.environment, {
    ...plain.run_config.environment, CODEUP_FORM_INSTALL_KUBECTL: 'true', CODEUP_FORM_INSTALL_TERRAFORM: 'true'
  })
  assert.ok(!Object.keys(plain.run_config.environment).some(key => key.includes('INSTALL')))
  // The image already has Zsh, so there is nothing to pick.
  assert.deepEqual(settings(['zsh']), plain)
  assert.throws(() => settings(['kubectl', 'fish']), /cannot install fish/)
  assert.throws(() => settings('kubectl'), /list of features/)
  assert.throws(() => addSessionSettings(example(omz, { codeup_settings: { features: ['helm'], sudo: true } })), /list of features/)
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

test('the form accepts only one public SSH key', () => {
  const settings = addSessionSettings(example(omz))
  assert.equal(settings.run_config.environment.CODEUP_FORM_SSH, 'true')
  const form = settings.launch_config.launch_form.find(field => field.key === 'CODEUP_SSH_KEY')
  const body = 'AAAAC3NzaC1lZDI1NTE5AAAAILgKy5amj8msT38LusvpLQDlKAImlqtKRWG1BWaN6JiO'
  for (const key of [`ssh-ed25519 ${body}`, `ssh-ed25519 ${body} me@laptop at home`, 'ssh-rsa AAAAB3NzaC1yc2E=',
    'ecdsa-sha2-nistp256 AAAAE2VjZHNh==', 'sk-ssh-ed25519@openssh.com AAAAGnNr me']) {
    assert.match(key, new RegExp(form.validator_regex))
  }
  for (const key of [body, 'ssh-ed25519', `command="id" ssh-ed25519 ${body}`, `ssh-ed25519 ${body}\nssh-ed25519 ${body}`,
    'ssh-dss AAAAB3NzaC1kc3M=', '-----BEGIN OPENSSH PRIVATE KEY-----', '/home/me/.ssh/id_ed25519.pub']) {
    assert.doesNotMatch(key, new RegExp(form.validator_regex))
  }
})

test('rejects unclear or conflicting entries', () => {
  assert.deepEqual(addSessionSettings({ friendly_name: 'Plain' }), { friendly_name: 'Plain' })
  assert.throws(() => addSessionSettings(example('kasmweb/firefox:1.19.0')), /needs a codeupid image/)
  assert.throws(() => addSessionSettings(example('codeupid/kasm-core-ubuntu-noble-missing:develop')), /needs a codeupid image/)
  assert.throws(() => addSessionSettings(example(omz, { run_config: {} })), /its own run_config/)
  assert.throws(() => addSessionSettings(example(omz, { codeup_settings: 'true' })), /true, false/)
  assert.throws(() => addSessionSettings(example(omz, { codeup_settings: null })), /true, false/)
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
    const { container = {} } = definition.codeup_settings
    const { environment, ...config } = run_config
    assert.deepEqual(config, { user: 'root', shm_size: '1g', ...container })
    assert.ok(Object.entries(environment).every(([key, value]) => key.startsWith('CODEUP_FORM_') && value === 'true'))
    assert.equal(environment.CODEUP_FORM_SUDO, container.cap_add ? undefined : 'true')

    const installsTheme = Object.hasOwn(environment, 'CODEUP_FORM_INSTALL_OH_MY_ZSH')
    // A blank form must be valid, keep the administrator's defaults, leave sudo off and pick nothing.
    for (const field of launch_config.launch_form) {
      assert.deepEqual(Object.keys(field).sort(), ['allow_saving', 'display_if', 'help', 'input_type', 'key', 'label', 'options',
        'placeholder', 'required', 'validator_regex', 'validator_regex_description', 'value'])
      assert.ok(field.label && field.help)
      assert.equal(field.required, false)
      assert.equal(field.value, /^CODEUP_(SUDO|INSTALL_)/.test(field.key) ? 'false'
        : field.key.startsWith('CODEUP_GROUP_') ? 'none'
        : field.key === 'CODEUP_OMZ_THEME' && installsTheme ? 'robbyrussell' : field.input_type === 'select' ? 'default' : null)
      if (field.input_type === 'select') assert.ok(field.options.some(option => option.value === field.value))
      for (const option of field.options) assert.deepEqual(Object.keys(option), ['label', 'value'])
      if (field.validator_regex) assert.match('', new RegExp(field.validator_regex))
    }
  })
}

test('the folder of an entry says which image it runs', () => {
  for (const folder of fs.readdirSync(path.join(root, 'workspaces')).filter(name => name !== 'firefox')) {
    const { compatibility } = JSON.parse(fs.readFileSync(path.join(root, 'workspaces', folder, 'workspace.json')))
    for (const { image } of compatibility) {
      const name = image.split(':')[0].replace('codeupid/', '')
      // Ubuntu 24 Tools shares the Oh My Zsh image.
      assert.equal(name, folder === 'kasm-core-ubuntu-noble-pick-tools' ? 'kasm-core-ubuntu-noble-zsh-omz' : folder)
    }
  }
})

test('every codeupid catalog image has a recipe', () => {
  const images = definitions.flatMap(({ compatibility }) => compatibility.map(({ image }) => image.split(':')[0]))
    .filter(image => image.startsWith('codeupid/')).map(image => image.replace('codeupid/', ''))
  assert.ok(images.length)
  assert.deepEqual(images.filter(image => !fs.existsSync(path.join(root, 'images', image, 'image.json'))), [])
})
