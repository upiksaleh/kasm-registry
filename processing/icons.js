const fs = require('node:fs')
const path = require('node:path')

const assets = path.resolve(__dirname, '../assets/icons')

function read(root, file) {
  const source = path.resolve(root, file)
  if (fs.realpathSync(source) !== source || !fs.statSync(source).isFile()) {
    throw new Error(`Invalid icon source: ${file}`)
  }
  return fs.readFileSync(source)
}

function readIcon(folder, { image_src: filename, icon }) {
  if (typeof filename !== 'string' || !/^[\w.-]+\.(png|svg|jpe?g|webp|gif)$/i.test(filename)) {
    throw new Error(`Invalid icon filename: ${filename}`)
  }
  if (!icon) return read(folder, filename)

  const { source } = icon
  if (typeof source !== 'string' || !/^(applications|distros|workspaces)\/[a-z0-9-]+\.(svg|png)$/.test(source)) {
    throw new Error(`Invalid icon source: ${source}`)
  }
  const expected = path.basename(folder) + path.extname(source)
  if (filename !== expected) throw new Error(`Expected icon filename ${expected}`)
  return read(assets, source)
}

module.exports = { readIcon }
