const assert = require('node:assert/strict')
const { test } = require('node:test')
const { defaultChannel, publishedChannels } = require('./channels')
const version = require('../images/versions.json').default
const weekly = version + '-rolling-weekly'
const daily = version + '-rolling-daily'
const entry = { image: 'codeupid/kasm-test:' + weekly, available_tags: [version, weekly, daily] }

test('only offer public amd64 tags and prefer the weekly channel', async () => {
  const results = []
  const request = async () => ({ ok: true, json: async () => ({ results }) })
  assert.equal(defaultChannel(new Set()), null)
  assert.equal(defaultChannel(new Set(['custom'])), 'custom')
  assert.equal(defaultChannel(new Set([daily, weekly])), weekly)
  assert.equal(await publishedChannels(entry, async () => ({ status: 404 })), null)
  await assert.rejects(publishedChannels(entry, async () => ({ status: 429 })), /429/)
  results.push({ name: daily, images: [{ os: 'linux', architecture: 'amd64' }] })
  results.push({ name: weekly, images: [{ os: 'linux', architecture: 'arm64' }] })
  assert.equal(await publishedChannels(entry, request), null)
  results[1].images.push({ os: 'linux', architecture: 'amd64' })
  assert.deepEqual((await publishedChannels(entry, request)).available_tags, [weekly, daily])
  assert.deepEqual(await publishedChannels({ image: 'kasmweb/firefox:1.19.0' }), { image: 'kasmweb/firefox:1.19.0' })
})
