const envFile = require('node:path').resolve(__dirname, '../.env')
if (require('node:fs').existsSync(envFile)) process.loadEnvFile(envFile)

const bind = process.env.REGISTRY_BIND || '127.0.0.1'
const port = process.env.REGISTRY_PORT || '8088'
const family = require('node:net').isIP(bind)
if (!family) throw new Error('REGISTRY_BIND must be an IP address.')
if (!/^[1-9]\d{0,4}$/.test(port) || Number(port) > 65535) {
  throw new Error('REGISTRY_PORT must be between 1 and 65535.')
}
let host = family === 6 ? `[${bind}]` : bind
if (bind === '0.0.0.0') host = '127.0.0.1'
if (bind === '::') host = '[::1]'
const url = new URL(process.env.REGISTRY_URL || `http://${host}:${port}/`)
if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash || ['0.0.0.0', '[::]'].includes(url.hostname)) {
  throw new Error('REGISTRY_URL must be a reachable HTTP or HTTPS base URL without credentials, a query string, or a fragment.')
}
if (!url.pathname.endsWith('/')) url.pathname += '/'

// The upstream Pages script sets SANITIZED_BRANCH for each schema.
const schema = process.env.SANITIZED_BRANCH || '1.1'

/** @type {import('next').NextConfig} */
module.exports = {
  output: 'export',
  distDir: process.env.SANITIZED_BRANCH ? '../public' : '.next',
  env: {
    name: 'CodeUP Kasm',
    description: 'A collection of Kasm Workspaces maintained by CodeUP.',
    icon: new URL(schema + '/icon.svg', url).href,
    listUrl: url.href,
    contactUrl: '',
  },
  reactStrictMode: true,
  basePath: url.pathname + schema,
  trailingSlash: true,
  // Next.js treats the dotted schema path as a file and redirects /1.1/ in a loop.
  skipTrailingSlashRedirect: process.env.NODE_ENV === 'development',
  images: { unoptimized: true },
}
