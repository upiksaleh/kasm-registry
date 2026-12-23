const fs = require('node:fs')
const path = require('node:path')
const sharp = require('sharp')

const assets = path.resolve(__dirname, '../assets/icons')

function read(root, file) {
  const source = path.resolve(root, file)
  if (fs.realpathSync(source) !== source || !fs.statSync(source).isFile()) {
    throw new Error(`Invalid icon source: ${file}`)
  }
  return fs.readFileSync(source)
}

async function renderIcon(folder, workspace) {
  const { image_src: filename, icon } = workspace
  if (typeof filename !== 'string' || !/^[\w.-]+\.(png|svg|jpe?g|webp|gif)$/i.test(filename)) {
    throw new Error(`Invalid icon filename: ${filename}`)
  }
  if (!icon) return { image: read(folder, filename), separateBadge: true }

  const { source, feature } = icon
  if (typeof source !== 'string' || !/^(applications|distros|workspaces)\/[a-z0-9-]+\.(svg|png)$/.test(source)) {
    throw new Error(`Invalid primary icon: ${source}`)
  }
  const branded = source.startsWith('workspaces/')
  const extension = branded ? '.png' : path.extname(source)
  if (filename !== path.basename(folder) + extension) {
    throw new Error(`Expected icon filename ${path.basename(folder) + extension}`)
  }

  let image = read(assets, source)
  if (branded) {
    const badge = await sharp(read(assets, 'brand/codeup.svg')).resize(78).png().toBuffer()
    const border = Buffer.from('<svg width="92" height="92" xmlns="http://www.w3.org/2000/svg"><rect width="92" height="92" rx="24" fill="white"/></svg>')
    image = await sharp(image).resize(232, 232).ensureAlpha()
      .extend({ bottom: 24, right: 24, background: 'transparent' })
      .composite([{ input: border, left: 164, top: 164 }, { input: badge, left: 171, top: 171 }])
      .png().toBuffer()
  }
  if (feature !== undefined && (typeof feature !== 'string' || !/^[a-z0-9-]+$/.test(feature))) {
    throw new Error('Select at most one feature icon')
  }
  return { image, separateBadge: !branded, feature, mark: feature && read(assets, `features/${feature}.png`) }
}

module.exports = { renderIcon }
