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

// Features that the image already has are not offered again.
function pickFields({ on_demand, installed }, features, friendlyName) {
  const unknown = features.filter(name => !Object.hasOwn(on_demand, name) && !installed.includes(name))
  if (unknown.length) throw new Error(`The image of ${friendlyName} cannot install ${unknown.join(', ')} for a session`)
  return Object.keys(on_demand).filter(name => features.includes(name)).map(name => on_demand[name])
}

function sessionConfig(image, features, friendlyName) {
  const [, name] = /^(?:docker\.io\/)?codeupid\/kasm-([a-z0-9._-]+)/.exec(image || '') || []
  if (!Object.hasOwn(images, name)) return null
  const { form, switches } = images[name]
  const launch_form = [...form, ...pickFields(images[name], features, friendlyName)]
  // The entries in this registry let users answer every field of their form.
  const environment = Object.fromEntries(launch_form.filter(({ key }) => key in switches).map(({ key }) => [switches[key], 'true']))
  return { run_config: { user: 'root', environment }, launch_config: { file_mapping, launch_form } }
}

// "codeup_settings": true stands for the run_config and launch_config of the image. It is not published.
// "codeup_settings": { "features": ["kubectl"] } also lets users pick those features in the form.
function addSessionSettings({ codeup_settings: shared = false, ...workspace }) {
  if (shared === false) return workspace
  const name = workspace.friendly_name
  const features = shared === true ? [] : shared?.features
  if (!Array.isArray(features) || (shared !== true && (Object.keys(shared).length !== 1 || !features.length))) {
    throw new Error(`Set codeup_settings to true, false or a list of features in ${name}`)
  }
  if ('run_config' in workspace || 'launch_config' in workspace) {
    throw new Error(`Remove codeup_settings to give ${name} its own run_config or launch_config`)
  }
  const configs = workspace.compatibility.map(({ image }) => sessionConfig(image, features, name))
  if (configs.includes(null)) throw new Error(`codeup_settings needs a codeupid image from this repository in ${name}`)
  // Kasm keeps one form per workspace, so every listed version must support it.
  if (new Set(configs.map(config => JSON.stringify(config))).size !== 1) {
    throw new Error(`The images in ${name} support different session settings`)
  }
  return { ...workspace, ...configs[0] }
}

// The New page needs the administrator's fields, and the form fields that administrators can add.
const pageSettings = Object.fromEntries(Object.entries(images).map(([name, { page, switches, on_demand }]) =>
  [name, { page, switches, picks: Object.values(on_demand) }]))

module.exports = { addSessionSettings, pageSettings }
