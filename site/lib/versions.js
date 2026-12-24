// Kasm versions are compared as text: as a number, 1.20 would become 1.2.
const majorMinor = (version) => version.split('.', 2).join('.')

// Unique major.minor versions, newest first.
function listVersions(workspaces) {
  const versions = workspaces.flatMap(
    (workspace) => (workspace.compatibility || []).map((entry) => majorMinor(entry.version))
  )
  return [...new Set(versions)].sort(
    (a, b) => b.localeCompare(a, 'en', { numeric: true })
  )
}

module.exports = { listVersions, majorMinor }
