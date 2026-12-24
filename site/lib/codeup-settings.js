// Settings read by images/common/entrypoint.sh in every codeupid image.
const usernamePattern = /^[a-z_][a-z0-9_-]{0,31}$/
const themePattern = /^[a-zA-Z0-9_+-]+$/
const settingKeys = [
  'CODEUP_USERNAME', 'CODEUP_SHELL', 'CODEUP_SUDO', 'CODEUP_OMZ_THEME', 'CODEUP_GIT_NAME', 'CODEUP_GIT_EMAIL'
]

// Repository names end in the variant, such as kasm-ubuntu-noble-desktop-zsh-omz.
function imageFeatures(image) {
  const [, name] = /^(?:docker\.io\/)?codeupid\/kasm-([a-z0-9._-]+)/.exec(image || '') || []
  if (!name) return null
  const parts = name.split('-')
  return { shells: ['bash', ...['zsh', 'fish'].filter(shell => parts.includes(shell))], themes: parts.includes('omz') }
}

// The page shows both sudo variables as one choice. "form" lets users answer in the launch form.
function readSettings(workspace) {
  const environment = workspace.run_config?.environment || {}
  const settings = Object.fromEntries(settingKeys.filter(key => key in environment).map(key => [key, String(environment[key])]))
  if (String(environment.CODEUP_FORM_SUDO) === 'true') settings.CODEUP_SUDO = 'form'
  return settings
}

const hasSudoField = workspace => Boolean(workspace.launch_config?.launch_form?.some(field => field.key === 'CODEUP_SUDO'))

function settingErrors(settings, image) {
  const errors = {}
  const username = settings.CODEUP_USERNAME?.trim()
  const theme = settings.CODEUP_OMZ_THEME?.trim()
  if (username && !usernamePattern.test(username)) {
    errors.CODEUP_USERNAME = 'Start with a-z or _, then use up to 31 lowercase letters, digits, underscores or hyphens.'
  }
  if (theme && imageFeatures(image)?.themes && !themePattern.test(theme)) {
    errors.CODEUP_OMZ_THEME = 'Enter a theme name without a path or file extension.'
  }
  return errors
}

// Merge the settings into run_config and leave out blank ones and those the image lacks.
function applySettings(workspace, settings, image) {
  const features = imageFeatures(image)
  if (!features) return workspace
  const { environment, ...config } = workspace.run_config || {}
  const merged = { ...environment }
  delete merged.CODEUP_FORM_SUDO
  for (const key of settingKeys) {
    const value = settings[key]?.trim()
    const supported = key === 'CODEUP_SHELL' ? value === 'auto' || features.shells.includes(value)
      : key !== 'CODEUP_OMZ_THEME' || features.themes
    if (value && supported) merged[key] = value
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

module.exports = { applySettings, hasSudoField, imageFeatures, readSettings, settingErrors, settingKeys }
