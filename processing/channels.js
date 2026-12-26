const versions = require('../common/versions.json')

function defaultChannel(channels) {
  const weekly = versions.default + '-rolling-weekly'
  return channels.has(weekly) ? weekly : channels.values().next().value ?? null
}

async function fetchSizes(repository, indexes, request) {
  const sizes = new Map()
  if (!indexes.size) return sizes

  // Hub's tag list reports compressed bytes. Read the tested size from each distinct OCI index.
  const auth = await request(`https://auth.docker.io/token?service=registry.docker.io&scope=repository:${repository}:pull`,
    { signal: AbortSignal.timeout(15000) })
  if (!auth.ok) throw new Error(`Docker Hub returned ${auth.status} for ${repository}`)
  const { token } = await auth.json()
  for (const digest of indexes) {
    if (!/^sha256:[0-9a-f]{64}$/.test(digest)) throw new Error(`Invalid index digest for ${repository}`)
    const response = await request(`https://registry-1.docker.io/v2/${repository}/manifests/${digest}`, {
      headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.oci.image.index.v1+json' },
      signal: AbortSignal.timeout(15000)
    })
    if (!response.ok) throw new Error(`Cannot read ${repository}@${digest} (HTTP ${response.status})`)
    const { manifests } = await response.json()
    for (const member of manifests) {
      const size = member.annotations?.['io.codeup.kasm.uncompressed-size-mb']
      if (size === undefined) continue
      if (typeof size !== 'string' || !/^[1-9][0-9]{0,8}$/.test(size)) {
        throw new Error(`Invalid uncompressed image size for ${repository}@${member.digest}`)
      }
      sizes.set(member.digest, Number(size))
    }
  }
  return sizes
}

async function fetchTags(repository, wanted, request) {
  const [namespace, name] = repository.split('/')
  const url = `https://hub.docker.com/v2/namespaces/${namespace}/repositories/${name}/tags`
  const tags = new Map()
  const indexes = new Set()
  const signal = AbortSignal.timeout(15000)
  // A version filter would exclude develop. Older releases can be on later pages.
  for (let page = 1; ; page++) {
    const response = await request(`${url}?page_size=100&page=${page}`, { signal })
    if (response.status === 404 && page === 1) break
    if (!response.ok) throw new Error(`Docker Hub returned ${response.status} for ${repository}`)

    const { results, next } = await response.json()
    for (const { name, images, media_type, digest } of results) {
      if (!wanted.has(name)) continue
      tags.set(name, new Map((images || []).filter(i => i.os === 'linux').map(i => [i.architecture, i.digest])))
      if (namespace === 'codeupid' && media_type === 'application/vnd.oci.image.index.v1+json') indexes.add(digest)
    }
    if (!next || tags.size === wanted.size) break
  }
  return { tags, sizes: await fetchSizes(repository, indexes, request) }
}

// Kasm declares architectures per workspace, so every offered tag must support the same CPUs.
async function publishedWorkspace(workspace, request = fetch) {
  const wanted = new Set(workspace.compatibility.flatMap(entry => !entry.available_tags ? [] :
    entry.image.startsWith('codeupid/') ? [...entry.available_tags, 'latest'] : entry.available_tags))
  const repositories = new Map()
  const available = []
  let architecture = workspace.architecture
  for (const entry of workspace.compatibility) {
    const [repository, base] = entry.image.split(':')
    if (!entry.available_tags || !/^(codeupid|kasmweb)\/[a-z0-9][a-z0-9._-]*$/.test(repository)) {
      available.push({ entry })
      continue
    }

    if (!repositories.has(repository)) repositories.set(repository, await fetchTags(repository, wanted, request))
    const { tags, sizes } = repositories.get(repository)
    // Images that had their own version keep their entry until the first weekly build. Delete this once all have one.
    const earlier = !tags.has(base) && tags.get('latest')
    const platforms = earlier || tags.get(base)
    if (!platforms?.size) continue
    const managed = repository.startsWith('codeupid/')
    architecture = architecture.filter(arch => platforms.has(arch) && (!managed || versions.architectures.includes(arch)))
    if (earlier) {
      const { available_tags, ...rest } = entry
      available.push({ entry: { ...rest, image: repository + ':latest' } })
      continue
    }
    available.push({ entry, version: base.split('-')[0], tags, sizes })
  }
  if (!available.length || !architecture.length) return null
  const compatibility = available.map(({ entry, version, tags, sizes }) => {
    if (!tags) return entry
    const offered = entry.available_tags.filter(tag =>
      (tag !== 'develop' || version === versions.default) && architecture.every(arch => tags.get(tag)?.has(arch))
    )
    const result = { ...entry, available_tags: offered }
    if (!sizes.size) return result
    const estimates = offered.flatMap(tag => architecture.map(arch =>
      sizes.get(tags.get(tag).get(arch)) ?? entry.uncompressed_size_mb
    ))
    return { ...result, uncompressed_size_mb: Math.max(...estimates) }
  })
  return { ...workspace, architecture, compatibility }
}

module.exports = { defaultChannel, publishedWorkspace }
