const { execFileSync } = require('node:child_process')
const path = require('node:path')

// Fields of every image, read from its feature list with the resolver that builds the image.
const images = JSON.parse(execFileSync('python3', ['-B', path.join(__dirname, 'session_settings.py')],
  { encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'] }))

// Kasm writes the answers here and the image reads them at startup.
const file_mapping = {
  destination: '/dockerstartup/codeup_launch_form.json',
  is_readable: true,
  is_writeable: false,
  is_executable: false
}

function sessionConfig(image) {
  const [, name] = /^(?:docker\.io\/)?codeupid\/kasm-([a-z0-9._-]+)/.exec(image || '') || []
  if (!Object.hasOwn(images, name)) return null
  const { form, switches } = images[name]
  // The entries in this registry let users answer every field.
  const environment = Object.fromEntries(Object.values(switches).map(key => [key, 'true']))
  return { run_config: { user: 'root', environment }, launch_config: { file_mapping, launch_form: form } }
}

// "codeup_settings": true stands for the run_config and launch_config of the image. It is not published.
function addSessionSettings({ codeup_settings: shared = false, ...workspace }) {
  if (shared === false) return workspace
  const name = workspace.friendly_name
  if (shared !== true) throw new Error(`Set codeup_settings to true or false in ${name}`)
  if ('run_config' in workspace || 'launch_config' in workspace) {
    throw new Error(`Remove codeup_settings to give ${name} its own run_config or launch_config`)
  }
  const configs = workspace.compatibility.map(({ image }) => sessionConfig(image))
  if (configs.includes(null)) throw new Error(`codeup_settings needs a codeupid image from this repository in ${name}`)
  // Kasm keeps one form per workspace, so every listed version must support it.
  if (new Set(configs.map(config => JSON.stringify(config))).size !== 1) {
    throw new Error(`The images in ${name} support different session settings`)
  }
  return { ...workspace, ...configs[0] }
}

// The New page needs only the administrator's fields.
const pageSettings = Object.fromEntries(Object.entries(images).map(([name, { page, switches }]) => [name, { page, switches }]))

module.exports = { addSessionSettings, pageSettings }
