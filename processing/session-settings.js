const { sessionConfig } = require('../site/lib/codeup-settings')

// "codeup_settings": true stands for the shared run_config and launch_config. It is not published.
function addSessionSettings({ codeup_settings: shared = false, ...workspace }) {
  if (shared === false) return workspace
  const name = workspace.friendly_name
  if (shared !== true) throw new Error(`Set codeup_settings to true or false in ${name}`)
  if ('run_config' in workspace || 'launch_config' in workspace) {
    throw new Error(`Remove codeup_settings to give ${name} its own run_config or launch_config`)
  }
  const configs = workspace.compatibility.map(({ image }) => sessionConfig(image))
  if (configs.includes(null)) throw new Error(`codeup_settings needs a codeupid image in ${name}`)
  // Kasm keeps one form per workspace, so every listed version must support it.
  if (new Set(configs.map(config => JSON.stringify(config))).size !== 1) {
    throw new Error(`The images in ${name} support different session settings`)
  }
  return { ...workspace, ...configs[0] }
}

module.exports = { addSessionSettings }
