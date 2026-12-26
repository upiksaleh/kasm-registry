const fs = require('node:fs')
const path = require('node:path')
const glob = require('glob')
const { hashElement } = require('folder-hash')
const { createHash } = require('node:crypto')
const { defaultChannel, publishedWorkspace } = require('./channels')
const { listFeatures } = require('./features')
const { readIcon } = require('./icons')
const { addSessionSettings, pageSettings } = require('./session-settings')
const { env } = require('../site/next.config.js')

// Entries had these icon names until December 2026. Installed workspaces may still load them from the registry.
const formerIcons = {
  'kasm-core-ubuntu-noble.png': 'ubuntu-noble-core.png',
  'kasm-core-ubuntu-noble-pick-tools.png': 'ubuntu-noble-desktop-pick-tools.png',
  'kasm-core-ubuntu-noble-zsh.png': 'ubuntu-noble-desktop-zsh.png',
  'kasm-core-ubuntu-noble-zsh-omz.png': 'ubuntu-noble-desktop-zsh-omz.png'
}

async function build() {
  const workspaces = []
  const channels = new Set()
  const versions = new Set()
  const filenames = new Set()
  const names = new Set()
  fs.mkdirSync('public/icons', { recursive: true })

  for (const file of glob.sync('workspaces/*/workspace.json').sort()) {
    const folder = path.dirname(file)
    const definition = addSessionSettings(JSON.parse(fs.readFileSync(file)))
    const { image_src: filename, friendly_name: name } = definition
    if (filenames.has(filename) || names.has(name)) {
      throw new Error(`Duplicate workspace name or icon in ${file}`)
    }
    const image = readIcon(folder, definition)
    delete definition.icon
    filenames.add(filename)
    names.add(name)
    if (formerIcons[filename]) fs.writeFileSync('public/icons/' + formerIcons[filename], image)
    const workspace = await publishedWorkspace(definition)
    if (!workspace) {
      console.log(name + ' skipped because no compatible image is available')
      continue
    }

    const hash = await hashElement(folder, { algo: 'sha1', encoding: 'hex' })
    // Shared artwork, tags, measured sizes and session settings can change independently of this folder.
    const sha = createHash('sha1').update(hash.hash).update(image)
      .update(JSON.stringify(workspace.compatibility)).update(JSON.stringify(workspace.architecture))
    if (workspace.launch_config) sha.update(JSON.stringify([workspace.run_config, workspace.launch_config]))
    workspace.sha = sha.digest('hex')
    for (const entry of workspace.compatibility) {
      if (!Number.isSafeInteger(entry.uncompressed_size_mb) || entry.uncompressed_size_mb < 1) {
        throw new Error(`Invalid uncompressed size for ${entry.image}`)
      }
      for (const tag of entry.available_tags || []) channels.add(tag)
      versions.add(entry.version)
    }
    fs.writeFileSync('public/icons/' + filename, image)
    workspaces.push(workspace)
    console.log(name + ' added')
  }

  const catalog = {
    name: env.name || 'Unknown store',
    workspacecount: workspaces.length,
    icon: env.icon || null,
    description: env.description || null,
    list_url: env.listUrl || null,
    contact_url: env.contactUrl || null,
    modified: Date.now(),
    workspaces,
    channels: [...channels],
    default_channel: defaultChannel(channels)
  }
  fs.writeFileSync('public/list.json', JSON.stringify(catalog))
  // The New page and the Features pages import these files. They are not part of the published catalog.
  fs.writeFileSync('site/session-settings.json', JSON.stringify(pageSettings))
  fs.writeFileSync('site/features.json', JSON.stringify(listFeatures(workspaces, pageSettings)))
  fs.writeFileSync('public/versions.json', JSON.stringify({ versions: [...versions].sort() }))
}

build().catch(error => {
  console.error(error)
  process.exitCode = 1
})
