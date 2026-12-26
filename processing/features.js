const fs = require('node:fs')
const path = require('node:path')
const { Marked } = require('marked')
const { basePath } = require('../site/next.config.js')

const root = path.join(__dirname, '..')
const repository = 'https://github.com/upiksaleh/kasm-registry/blob/1.1/'

// The same anchors as on GitHub, so links to a heading work in both places.
const slug = text => text.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').trim().replace(/\s/g, '-')

// Links between the guides stay on the site. Other files of the repository open on GitHub.
function resolveLink(href, folder) {
  if (/^([a-z]+:|#)/i.test(href)) return href
  const [file, anchor] = href.split('#')
  const target = path.posix.normalize(path.posix.join('features', folder, file))
  if (!fs.existsSync(path.join(root, target))) throw new Error(`features/${folder}/README.md links to ${href}, which does not exist`)
  const [, guide] = /^features\/([a-z0-9-]+)(?:\/(?:README\.md)?)?$/.exec(target) || []
  return (guide ? `${basePath}/features/${guide}/` : repository + target) + (anchor ? '#' + anchor : '')
}

function renderGuide(markdown, folder) {
  const marked = new Marked({
    renderer: {
      heading({ tokens, depth, text }) {
        // The page has its own title.
        return depth === 1 ? '' : `<h${depth} id="${slug(text.replace(/[`*]/g, ''))}">${this.parser.parseInline(tokens)}</h${depth}>\n`
      },
      link({ href, tokens }) {
        return `<a href="${resolveLink(href, folder).replaceAll('&', '&amp;').replaceAll('"', '&quot;')}">${this.parser.parseInline(tokens)}</a>`
      }
    }
  })
  // Wide tables scroll on their own instead of the page.
  return marked.parse(markdown).replace(/<table>[\s\S]*?<\/table>/g, '<div class="scroll">$&</div>')
}

// Describe every feature for the Features pages: its guide, and the workspaces that have it or let users pick it.
function listFeatures(workspaces, images) {
  const settings = workspaces.map(({ friendly_name: name, compatibility }) => {
    const [, image] = /^codeupid\/([a-z0-9._-]+)/.exec(compatibility.at(-1).image) || []
    return { name, ...images[image] }
  })
  const names = test => settings.filter(test).map(({ name }) => name)
  return fs.readdirSync(path.join(root, 'features'), { withFileTypes: true }).filter(entry => entry.isDirectory()).map(({ name: id }) => {
    const folder = path.join(root, 'features', id)
    const { name, description, category, version, source } = JSON.parse(fs.readFileSync(path.join(folder, 'feature.json')))
    return {
      id, name, description, category,
      version: source ? null : version ?? null,
      builtIn: names(({ installed = [] }) => installed.includes(id)),
      pick: names(({ picks = {} }) => Object.hasOwn(picks, id)),
      guide: renderGuide(fs.readFileSync(path.join(folder, 'README.md'), 'utf8'), id)
    }
  })
}

module.exports = { listFeatures, renderGuide }
