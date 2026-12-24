const assert = require('node:assert/strict')
const { test } = require('node:test')
const { defaultChannel, publishedWorkspace } = require('./channels')
const version = require('../images/versions.json').default
const weekly = version + '-rolling-weekly'
const daily = version + '-rolling-daily'
const entry = { image: 'codeupid/kasm-test:' + weekly, available_tags: [version, weekly, daily, 'develop'] }
const workspace = { architecture: ['amd64', 'arm64'], compatibility: [entry] }
const amd = { os: 'linux', architecture: 'amd64' }
const arm = { os: 'linux', architecture: 'arm64' }

function reply(...results) {
  return async () => ({ ok: true, json: async () => ({ results }) })
}

test('prefer weekly and leave entries without channels untouched', async () => {
  assert.equal(defaultChannel(new Set()), null)
  assert.equal(defaultChannel(new Set(['custom'])), 'custom')
  assert.equal(defaultChannel(new Set([daily, weekly])), weekly)
  const firefox = { ...workspace, compatibility: [{ image: 'kasmweb/firefox:1.19.0' }] }
  assert.deepEqual(await publishedWorkspace(firefox, assert.fail), firefox)
})

test('hide missing weekly images, ignore other operating systems and surface lookup failures', async () => {
  assert.equal(await publishedWorkspace(workspace, async () => ({ status: 404 })), null)
  await assert.rejects(publishedWorkspace(workspace, async () => ({ status: 429 })), /429/)
  assert.equal(await publishedWorkspace(workspace, reply({ name: daily, images: [amd] })), null)
  assert.equal(await publishedWorkspace(workspace, reply({ name: weekly, images: [{ ...arm, os: 'windows' }] })), null)
})

test('weekly controls visibility during migration and partial tags stay out of the dropdown', async () => {
  const rolling = { name: weekly, images: [amd] }
  const request = reply(rolling, { name: daily, images: [arm, amd] }, { name: version, images: [amd] },
    { name: 'develop', images: [amd] })
  const old = await publishedWorkspace(workspace, request)
  assert.deepEqual(old.architecture, ['amd64'])
  assert.deepEqual(old.compatibility[0].available_tags, [version, weekly, daily, 'develop'])
  rolling.images.push(arm)
  const both = await publishedWorkspace(workspace, request)
  assert.deepEqual(both.architecture, ['amd64', 'arm64'])
  assert.deepEqual(both.compatibility[0].available_tags, [weekly, daily])
  const limited = await publishedWorkspace({ ...workspace, architecture: ['arm64'] }, request)
  assert.deepEqual(limited.architecture, ['arm64'])
})

test('architectures must be supported by every listed Kasm series', async () => {
  const other = '1.18.0-rolling-weekly'
  const compatibility = [entry, { image: 'codeupid/kasm-test:' + other, available_tags: [other, 'develop'] }]
  const request = reply({ name: weekly, images: [amd, arm] }, { name: other, images: [amd] },
    { name: 'develop', images: [amd, arm] })
  const result = await publishedWorkspace({ ...workspace, compatibility }, request)
  assert.deepEqual(result.architecture, ['amd64'])
  assert.deepEqual(result.compatibility.map(e => e.available_tags), [[weekly, 'develop'], [other]])
})

test('discover develop and stable across pages without exposing Docker-only tags', async () => {
  const pages = [[weekly, daily, 'latest', version + '-previous'], [version, 'develop']]
  const result = await publishedWorkspace(workspace, async url => {
    const query = new URL(url).searchParams
    assert.equal(query.has('name'), false)
    const page = Number(query.get('page'))
    const results = pages[page - 1].map(name => ({ name, images: [amd, arm] }))
    return { ok: true, json: async () => ({ results, next: page === 1 ? '?page=2' : null }) }
  })
  assert.deepEqual(result.compatibility, [entry])
})

test('Firefox shares one repository lookup across releases and uses stable as its base tag', async () => {
  const firefox = require('../workspaces/firefox/workspace.json')
  const tags = firefox.compatibility.map(entry => entry.image.split(':')[1])
  const request = reply(...[...tags, 'develop'].map(name => ({ name, images: [amd, arm] })))
  let calls = 0
  const result = await publishedWorkspace(firefox, url => {
    assert.equal(new URL(url).pathname, '/v2/namespaces/kasmweb/repositories/firefox/tags')
    calls++
    return request()
  })
  assert.equal(calls, 1)
  assert.deepEqual(result.compatibility.map(entry => entry.available_tags),
    tags.map(tag => tag === version ? [tag, 'develop'] : [tag]))
})
