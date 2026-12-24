const versions = require('../images/versions.json')

function defaultChannel(channels) {
  const weekly = versions.default + '-rolling-weekly'
  return channels.has(weekly) ? weekly : channels.values().next().value ?? null
}

async function fetchTags(entry, request) {
  const match = /^codeupid\/(kasm-[a-z0-9._-]+):([\d.]+)-rolling-weekly$/.exec(entry.image)
  if (!match || !entry.available_tags) return { entry }

  const [, repo, version] = match
  const url = `https://hub.docker.com/v2/namespaces/codeupid/repositories/${repo}/tags?name=${version}&page_size=100`
  const response = await request(url, { signal: AbortSignal.timeout(15000) })
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`Docker Hub returned ${response.status} for ${repo}`)

  const { results } = await response.json()
  const tags = new Map(results.map(({ name, images }) => [name, new Set(
    images.filter(image => image.os === 'linux').map(image => image.architecture)
  )]))
  const weekly = tags.get(version + '-rolling-weekly')
  return weekly ? { entry, tags, weekly } : null
}

// Kasm declares architectures per workspace, so every offered tag must support the same CPUs.
async function publishedWorkspace(workspace, request = fetch) {
  const results = await Promise.all(workspace.compatibility.map(entry => fetchTags(entry, request)))
  const available = results.filter(Boolean)
  if (!available.length) return null
  const architecture = workspace.architecture.filter(arch => available.every(({ weekly }) =>
    !weekly || (versions.architectures.includes(arch) && weekly.has(arch))
  ))
  if (!architecture.length) return null
  const compatibility = available.map(({ entry, tags }) => {
    if (!tags) return entry
    const available_tags = entry.available_tags.filter(tag => architecture.every(arch => tags.get(tag)?.has(arch)))
    return { ...entry, available_tags }
  })
  return { ...workspace, architecture, compatibility }
}

module.exports = { defaultChannel, publishedWorkspace }
