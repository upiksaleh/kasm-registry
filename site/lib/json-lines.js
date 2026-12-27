// Lay out JSON in lines for the New page. A line has parts, each with its text and its kind for the colour.
const isPlain = value => value === null || typeof value !== 'object'
const kind = value => value === null || typeof value === 'boolean' ? 'constant' : typeof value === 'number' ? 'number' : 'string'
const mark = text => [text, 'mark']
const name = key => [[JSON.stringify(key), 'key'], mark(': ')]
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)

function flat(value) {
  if (isPlain(value)) return [[JSON.stringify(value), kind(value)]]
  const list = Array.isArray(value)
  if (!Object.keys(value).length) return [mark(list ? '[]' : '{}')]
  const items = Object.entries(value).map(([key, item]) => [...(list ? [] : name(key)), ...flat(item)])
  return [mark(list ? '[' : '{ '), ...items.flatMap((item, index) => index ? [mark(', '), ...item] : item), mark(list ? ']' : ' }')]
}

// Short lists stay on one line.
const isShort = value => Object.values(value).every(isPlain) && JSON.stringify(value).length <= 64

// The questions of the launch form start folded, and so does the whole form next to the rest of the entry.
const startsFolded = path => /launch_form\/[^/]+$/.test(path) || path === 'launch_config'

// So does a very long text, such as a filter for system calls.
const isLong = value => typeof value === 'string' && value.length > 1200

// "toggled" holds the paths that someone folded or unfolded. "changed" compares with the value before.
function jsonLines(value, before, toggled, path = '', depth = 0, head = [], tail = '') {
  const line = { path, depth, changed: !same(value, before) }
  if (isLong(value)) {
    const folded = !toggled.has(path)
    const text = folded ? [[JSON.stringify(value.slice(0, 40)).slice(0, -1), 'string'], mark(`… ${value.length} characters`)] : flat(value)
    return [{ ...line, folded, parts: [...head, ...text, mark(tail)] }]
  }
  if (isPlain(value) || isShort(value)) return [{ ...line, parts: [...head, ...flat(value), mark(tail)] }]
  const list = Array.isArray(value)
  const [open, close] = list ? '[]' : '{}'
  if (depth && startsFolded(path) !== toggled.has(path)) {
    const about = value.key ? [...name('key'), ...flat(value.key), mark(', ')] : []
    return [{ ...line, folded: true, parts: [...head, mark(open + ' '), ...about, mark('… ' + close + tail)] }]
  }
  const keys = Object.keys(value)
  // Fields of the launch form keep their key when others join or leave.
  const previous = key => isPlain(before ?? null) ? undefined
    : list && value[key]?.key ? before.find?.(item => item?.key === value[key].key) : before[key]
  return [
    { ...line, changed: before === undefined, folded: depth ? false : undefined, parts: [...head, mark(open)] },
    ...keys.flatMap((key, index) => jsonLines(value[key], previous(key), toggled, (path && path + '/') + (list && value[key]?.key || key),
      depth + 1, list ? [] : name(key), index < keys.length - 1 ? ',' : '')),
    { path: path + '/', depth, changed: false, parts: [mark(close + tail)] }
  ]
}

module.exports = { jsonLines }
