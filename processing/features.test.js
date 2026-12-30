const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const { listFeatures, renderGuide } = require('./features')
const { pageSettings } = require('./session-settings')
const { basePath } = require('../site/next.config.js')
const { groupFeatures } = require('../site/lib/features')

const entry = (friendly_name, image) => ({ friendly_name, compatibility: [{ image }] })
const features = listFeatures([entry('Core', 'codeupid/kasm-core-ubuntu-noble:develop'),
  entry('Zsh', 'codeupid/kasm-core-ubuntu-noble-zsh:develop'), entry('Firefox', 'kasmweb/firefox:1.19.0')], pageSettings)

test('every feature has a guide and a place on the Features page', () => {
  const folders = fs.readdirSync(path.join(__dirname, '../features'), { withFileTypes: true }).filter(item => item.isDirectory())
  assert.deepEqual(features.map(({ id }) => id), folders.map(({ name }) => name))
  for (const { id, guide } of features) {
    assert.ok(guide.length > 200, id)
    assert.ok(!guide.includes('<h1'), id)
    // Links within a guide need a heading.
    for (const [, anchor] of guide.matchAll(/href="#([^"]+)"/g)) assert.ok(guide.includes(`id="${anchor}"`), `${id}#${anchor}`)
  }
  assert.equal(groupFeatures(features).flatMap(group => group.features).length, features.length)
  assert.ok(!groupFeatures(features).some(({ title }) => title === 'Other'), 'Add the category to site/feature-groups.json')
})

test('says which workspaces have a feature or can add it', () => {
  const find = name => features.find(({ id }) => id === name)
  assert.deepEqual([find('zsh').builtIn, find('zsh').pick], [['Zsh'], ['Core']])
  assert.deepEqual([find('ssh').builtIn, find('ssh').pick], [['Core', 'Zsh'], []])
  assert.deepEqual([find('fish').builtIn, find('fish').pick], [[], []])
  // Oh My Zsh follows a branch, so its commit is no version that people know.
  assert.equal(find('oh-my-zsh').version, null)
})

test('keeps links between guides on the site', () => {
  const link = href => /href="([^"]*)"/.exec(renderGuide(`# Title\n\n[link](${href})`, 'ssh'))[1]
  const github = 'https://github.com/upiksaleh/kasm-registry/blob/1.1/'
  assert.equal(link('../docker/README.md#use-docker'), basePath + '/features/docker/#use-docker')
  assert.equal(link('../docker/'), basePath + '/features/docker/')
  assert.equal(link('feature.json'), github + 'features/ssh/feature.json')
  assert.equal(link('../../docs/images.md#add-an-image'), github + 'docs/images.md#add-an-image')
  assert.equal(link('#log-in'), '#log-in')
  assert.equal(link('https://docs.kasm.com/'), 'https://docs.kasm.com/')
  assert.throws(() => link('../missing/README.md'), /does not exist/)
})
