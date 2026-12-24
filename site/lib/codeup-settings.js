// Session settings of the codeupid images, for the catalog generator and the New page.
const { run_config, file_mapping, settings: definitions } = require('../../workspaces/codeup-settings.json')

// Repository names end in the variant, such as kasm-ubuntu-noble-desktop-zsh-omz.
function imageParts(image) {
  const [, name] = /^(?:docker\.io\/)?codeupid\/kasm-([a-z0-9._-]+)/.exec(image || '') || []
  return name ? name.split('-') : null
}

const supported = (items, parts) =>
  items.filter(({ requires }) => !requires || requires.some(part => parts.includes(part)))

// Kasm's launch_config and the run_config it needs, limited to what the image has.
function sessionConfig(image) {
  const parts = imageParts(image)
  if (!parts) return null
  const launch_form = []
  for (const { key, form } of supported(definitions, parts)) {
    const options = supported(form.options || [], parts).map(({ label, value }) => ({ label, value }))
    // Bash alone is not a choice.
    if (form.input_type === 'select' && options.filter(option => option.value !== 'default').length < 2) continue
    launch_form.push({
      key,
      label: null,
      value: null,
      input_type: 'text',
      required: false,
      allow_saving: true,
      placeholder: null,
      help: null,
      options: [],
      validator_regex: null,
      validator_regex_description: null,
      display_if: null,
      ...form,
      options
    })
  }
  return { run_config, launch_config: { file_mapping, launch_form } }
}

// The New page sets defaults for every user. It reuses the form's fields unless "page" overrides them.
function pageFields(image) {
  const parts = imageParts(image)
  return parts && supported(definitions, parts).map(({ key, form, page }) => {
    const field = { key, ...form, ...page }
    return { ...field, options: supported(field.options || [], parts) }
  })
}

// The page shows both sudo variables as one choice. "form" lets users answer in the launch form.
function readSettings(workspace) {
  const environment = workspace.run_config?.environment || {}
  const settings = Object.fromEntries(definitions.filter(({ key }) => key in environment)
    .map(({ key }) => [key, String(environment[key])]))
  if (String(environment.CODEUP_FORM_SUDO) === 'true') settings.CODEUP_SUDO = 'form'
  return settings
}

const hasSudoField = workspace => Boolean(workspace.launch_config?.launch_form?.some(field => field.key === 'CODEUP_SUDO'))

function settingErrors(settings, image) {
  const errors = {}
  for (const { key, validator_regex: pattern, validator_regex_description: message } of pageFields(image) || []) {
    const value = settings[key]?.trim()
    if (value && pattern && !new RegExp(pattern).test(value)) errors[key] = message
  }
  return errors
}

// Merge the settings into run_config and leave out blank ones and those the image lacks.
function applySettings(workspace, settings, image) {
  const fields = pageFields(image)
  if (!fields) return workspace
  const { environment, ...config } = workspace.run_config || {}
  const merged = { ...environment }
  delete merged.CODEUP_FORM_SUDO
  for (const { key } of definitions) {
    const field = fields.find(item => item.key === key)
    const value = settings[key]?.trim()
    if (value && field && (!field.options.length || field.options.some(option => option.value === value))) merged[key] = value
    else delete merged[key]
  }
  const askSudo = merged.CODEUP_SUDO === 'form'
  if (askSudo) {
    delete merged.CODEUP_SUDO
    merged.CODEUP_FORM_SUDO = 'true'
  }
  // Kasm starts containers as UID 1000 by default. The initializer needs root, then drops to UID 1000.
  config.user = 'root'
  if (Object.keys(merged).length) config.environment = merged
  const result = { ...workspace, run_config: config }
  if (!askSudo && hasSudoField(workspace)) {
    const { launch_form, ...launch } = workspace.launch_config
    result.launch_config = { ...launch, launch_form: launch_form.filter(field => field.key !== 'CODEUP_SUDO') }
  }
  return result
}

module.exports = { applySettings, hasSudoField, pageFields, readSettings, sessionConfig, settingErrors }
