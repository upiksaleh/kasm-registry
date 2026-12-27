// Container options of a workspace on the New page. Kasm passes run_config to Docker, so they work with every image.
// app-sandbox-seccomp.json is Docker's default filter for system calls from https://github.com/moby/profiles (Apache-2.0),
// plus one rule: clone and unshare may create namespaces. Chromium and Electron need that for their own sandbox.
const appSandbox = 'seccomp=' + JSON.stringify(require('./app-sandbox-seccomp.json'))
const filters = { apps: appSandbox, off: 'seccomp=unconfined' }
const isFilter = option => /^seccomp[=:]/.test(option)

// A filter that this page does not know stays as it is, until someone chooses another.
function readContainer({ run_config: config } = {}) {
  const filter = config?.security_opt?.find(isFilter)
  return {
    seccomp: filter ? Object.keys(filters).find(name => filters[name] === filter) || 'custom' : '',
    shm_size: String(config?.shm_size ?? '')
  }
}

function applyContainer(workspace, options) {
  const { security_opt: security = [], shm_size, ...config } = workspace.run_config || {}
  const filter = options.seccomp === 'custom' ? security.filter(isFilter) : options.seccomp ? [filters[options.seccomp]] : []
  const list = [...security.filter(option => !isFilter(option)), ...filter]
  if (!workspace.run_config && !list.length && !options.shm_size) return workspace
  const { environment, ...rest } = config
  return {
    ...workspace,
    run_config: {
      ...rest,
      ...(list.length ? { security_opt: list } : {}),
      ...(options.shm_size ? { shm_size: options.shm_size } : {}),
      ...(environment ? { environment } : {})
    }
  }
}

module.exports = { applyContainer, appSandbox, readContainer }
