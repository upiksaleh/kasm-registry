const versions = require('../images/versions.json')

function defaultChannel(channels) {
  const weekly = versions.default + '-rolling-weekly'
  return channels.has(weekly) ? weekly : channels.values().next().value ?? null
}

async function fetchTags(repository, wanted, request) {
  const [namespace, name] = repository.split('/')
  const url = `https://hub.docker.com/v2/namespaces/${namespace}/repositories/${name}/tags`
  const tags = new Map()
  const signal = AbortSignal.timeout(15000)
  // A version filter would exclude develop. Older releases can be on later pages.
  for (let page = 1; ; page++) {
    const response = await request(`${url}?page_size=100&page=${page}`, { signal })
    if (response.status === 404 && page === 1) return tags
    if (!response.ok) throw new Error(`Docker Hub returned ${response.status} for ${repository}`)

    const { results, next } = await response.json()
    for (const { name, images } of results) {
      if (!wanted.has(name)) continue
      tags.set(name, new Set(images.filter(image => image.os === 'linux').map(image => image.architecture)))
    }
    if (!next || tags.size === wanted.size) return tags
  }
}

// Kasm declares architectures per workspace, so every offered tag must support the same CPUs.
async function publishedWorkspace(workspace, request = fetch) {
  const wanted = new Set(workspace.compatibility.flatMap(entry => entry.available_tags || []))
  const repositories = new Map()
  const available = []
  let architecture = workspace.architecture
  for (const entry of workspace.compatibility) {
    const [repository, base] = entry.image.split(':')
    if (!entry.available_tags || !/^(codeupid\/kasm-|kasmweb\/)[a-z0-9][a-z0-9._-]*$/.test(repository)) {
      available.push({ entry })
      continue
    }

    if (!repositories.has(repository)) repositories.set(repository, await fetchTags(repository, wanted, request))
    const tags = repositories.get(repository)
    const platforms = tags.get(base)
    if (!platforms?.size) continue
    const managed = repository.startsWith('codeupid/')
    architecture = architecture.filter(arch => platforms.has(arch) && (!managed || versions.architectures.includes(arch)))
    available.push({ entry, version: base.split('-')[0], tags })
  }
  if (!available.length || !architecture.length) return null
  const compatibility = available.map(({ entry, version, tags }) => {
    if (!tags) return entry
    const available_tags = entry.available_tags.filter(tag =>
      (tag !== 'develop' || version === versions.default) && architecture.every(arch => tags.get(tag)?.has(arch))
    )
    return { ...entry, available_tags }
  })
  return { ...workspace, architecture, compatibility }
}

module.exports = { defaultChannel, publishedWorkspace }
