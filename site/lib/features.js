// The categories of feature.json in the order and with the names of the Features page.
const groups = [
  { title: 'Personal', categories: ['personal'] },
  { title: 'Access', categories: ['access'] },
  { title: 'Shells', categories: ['shell', 'prompt'] },
  { title: 'Tools', categories: ['tool'] },
  { title: 'Networks', categories: ['network'] },
  { title: 'Containers', categories: ['container'] },
  { title: 'Desktops', categories: ['desktop'] }
]

function groupFeatures(features) {
  const known = groups.flatMap(({ categories }) => categories)
  return [...groups, { title: 'Other', categories: [...new Set(features.map(({ category }) => category))].filter(name => !known.includes(name)) }]
    .map(({ title, categories }) => ({ title, features: features.filter(({ category }) => categories.includes(category)) }))
    .filter(group => group.features.length)
}

module.exports = { groupFeatures }
