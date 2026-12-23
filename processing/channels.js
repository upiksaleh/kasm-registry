const versions = require('../images/versions.json')

function defaultChannel(channels) {
  const weekly = versions.default + '-rolling-weekly'
  return channels.has(weekly) ? weekly : channels.values().next().value ?? null
}

// Avoid listing a workspace before its recommended tag can be pulled.
async function publishedChannels(entry, request = fetch) {
  const match = /^codeupid\/(kasm-[a-z0-9._-]+):([\d.]+)-rolling-weekly$/.exec(entry.image)
  if (!match || !entry.available_tags) return entry

  const [, repo, version] = match
  const url = `https://hub.docker.com/v2/namespaces/codeupid/repositories/${repo}/tags?name=${version}&page_size=100`
  const response = await request(url, { signal: AbortSignal.timeout(15000) })
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`Docker Hub returned ${response.status} for ${repo}`)

  const { results } = await response.json()
  const available = entry.available_tags.filter(tag => results.some(item =>
    item.name === tag && item.images.some(image => image.os === 'linux' && image.architecture === 'amd64')
  ))
  if (!available.includes(version + '-rolling-weekly')) return null
  return { ...entry, available_tags: available }
}

module.exports = { defaultChannel, publishedChannels }
