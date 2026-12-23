const fs = require('node:fs')
const path = require('node:path')
const glob = require('glob')
const { hashElement } = require('folder-hash')
const { createHash } = require('node:crypto')
const { defaultChannel, publishedChannels } = require('./channels')
const { renderIcon } = require('./icons')
const { env } = require('../site/next.config.js')

async function build() {
  const workspaces = []
  const channels = new Set()
  const versions = new Set()
  const icons = {}
  const names = new Set()
  fs.mkdirSync('public/icons/features', { recursive: true })

  for (const file of glob.sync('workspaces/*/workspace.json').sort()) {
    const folder = path.dirname(file)
    const workspace = JSON.parse(fs.readFileSync(file))
    const { image_src: filename, friendly_name: name } = workspace
    if (Object.hasOwn(icons, filename) || names.has(name)) {
      throw new Error(`Duplicate workspace name or icon in ${file}`)
    }
    const { image, separateBadge, feature, mark } = await renderIcon(folder, workspace)
    delete workspace.icon
    names.add(name)
    const compatibility = await Promise.all(workspace.compatibility.map(item => publishedChannels(item)))
    workspace.compatibility = compatibility.filter(Boolean)
    icons[filename] = workspace.compatibility.length ? { separateBadge, feature } : undefined
    if (!workspace.compatibility.length) {
      console.log(name + ' skipped until the weekly image is public')
      continue
    }

    const hash = await hashElement(folder, { algo: 'sha1', encoding: 'hex' })
    // Shared artwork and available tags can change independently of this folder.
    workspace.sha = createHash('sha1').update(hash.hash).update(image)
      .update(mark || '').update(JSON.stringify(workspace.compatibility)).digest('hex')
    for (const entry of workspace.compatibility) {
      for (const tag of entry.available_tags || []) channels.add(tag)
      versions.add(entry.version)
    }
    fs.writeFileSync('public/icons/' + filename, image)
    if (feature) fs.writeFileSync(`public/icons/features/${feature}.png`, mark)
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
  fs.writeFileSync('public/icons/index.json', JSON.stringify(icons))
  fs.writeFileSync('public/list.json', JSON.stringify(catalog))
  fs.writeFileSync('public/versions.json', JSON.stringify({ versions: [...versions].sort() }))
}

build().catch(error => {
  console.error(error)
  process.exitCode = 1
})
