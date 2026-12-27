// Container options of a workspace on the New page. Kasm passes run_config to Docker, so they work with every image.
// Chromium and Electron need namespaces for their own sandbox. Docker's filter for system calls blocks those, and Kasm's
// guide turns the filter off with this option: https://docs.kasm.com/docs/how-to/workspaces-sessions/container-workspace/workspaces
const unconfined = 'seccomp=unconfined'
const isFilter = option => /^seccomp[=:]/.test(option)

// A filter that this page does not know stays as it is, until someone chooses another.
function readContainer({ run_config: config } = {}) {
  const filter = config?.security_opt?.find(isFilter)
  return {
    seccomp: !filter ? '' : filter === unconfined ? 'off' : 'custom',
    shm_size: String(config?.shm_size ?? '')
  }
}

function applyContainer(workspace, options) {
  const { security_opt: security = [], shm_size, ...config } = workspace.run_config || {}
  const filter = options.seccomp === 'custom' ? security.filter(isFilter) : options.seccomp ? [unconfined] : []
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

module.exports = { applyContainer, readContainer }
