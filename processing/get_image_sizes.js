const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const path = require('node:path')

// The containerd image store also counts compressed blobs in docker inspect's total.
function imageSizeMB(image) {
  const history = execFileSync('docker', [
    'image', 'history', '--human=false', '--format', '{{.Size}}', '--', image
  ], { encoding: 'utf8' }).trim().split('\n')
  if (history.some(size => !/^\d+$/.test(size))) throw new Error(`Invalid layer size for ${image}`)
  const bytes = history.reduce((sum, size) => sum + Number(size), 0)
  if (!Number.isSafeInteger(bytes) || bytes < 1) throw new Error(`Invalid image size for ${image}`)
  return Math.ceil(bytes / 1_000_000)
}

function fillMissingSizes() {
  const root = path.join(__dirname, '../workspaces')
  for (const dir of fs.readdirSync(root)) {
    const file = path.join(root, dir, 'workspace.json')
    if (!fs.existsSync(file)) continue
    const workspace = JSON.parse(fs.readFileSync(file))
    const missing = workspace.compatibility.filter(entry => entry.uncompressed_size_mb === 0)
    if (!missing.length) continue
    for (const entry of missing) entry.uncompressed_size_mb = imageSizeMB(entry.image)
    fs.writeFileSync(file, JSON.stringify(workspace, null, 2) + '\n')
    console.log(`Updated ${workspace.friendly_name}`)
  }
}

if (require.main === module) {
  const images = process.argv.slice(2)
  if (images.length) console.log(Math.max(...images.map(imageSizeMB)))
  else fillMissingSizes()
}
