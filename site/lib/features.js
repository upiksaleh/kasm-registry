// The categories of feature.json in the order and with the names of the Features and New pages. Those with a key are also
// a question in the launch form, which processing/session_settings.py adds.
const groups = require('../feature-groups.json')

function groupFeatures(features) {
  const known = groups.flatMap(({ categories }) => categories)
  return [...groups, { title: 'Other', categories: [...new Set(features.map(({ category }) => category))].filter(name => !known.includes(name)) }]
    .map(({ title, categories, key }) => ({ title, collapsible: Boolean(key), features: categories.flatMap(name => features.filter(({ category }) => category === name)) }))
    .filter(group => group.features.length)
}

module.exports = { groupFeatures }
