// Session settings of the codeupid images on the New page. processing/session_settings.py describes
// the fields of each image: { "<image>": { form: [...fields], page: [...fields], switches: { "<setting>": "<variable>" },
// picks: { "<feature>": { key: "<setting>", fields: ["<setting>"], shell: "<choice>" } }, installed: ["<feature>"] } }.
const SHELL = 'CODEUP_SHELL'

// Build the launch form of an image with the features that a workspace offers for a session. offer(name) returns
// 'users' if they can pick the feature, 'everyone' if each session installs it, or nothing.
function launchForm({ form, picks }, offer) {
  const features = Object.entries(picks).map(([name, pick]) => ({ ...pick, offered: offer(name) }))
  const hidden = new Set(features.flatMap(({ key, fields, offered }) =>
    [...(offered === 'users' ? [] : [key]), ...(offered ? [] : fields)]))
  const missing = features.filter(({ offered }) => !offered).map(({ shell }) => shell)
  return form.filter(({ key }) => !hidden.has(key)).map(field => {
    if (field.key === SHELL) return { ...field, options: field.options.filter(({ value }) => !missing.includes(value)) }
    // The theme of Oh My Zsh only matters to people who pick it.
    const pick = features.find(({ fields, shell, offered }) => shell && offered === 'users' && fields.includes(field.key))
    return pick ? { ...field, display_if: [{ key: SHELL, value_regex: `^${pick.shell}$` }] } : field
    // Bash alone is not a choice.
  }).filter(({ key, options }) => key !== SHELL || options.filter(({ value }) => value !== 'default').length > 1)
}

module.exports = images => {
  const known = Object.values(images)
  const switches = Object.assign({}, ...known.map(image => image.switches))
  const keys = [...new Set(known.flatMap(image => image.page.map(field => field.key)))]
  // A setting with this option shows its switch as one of the choices.
  const showsSwitch = field => field.options.some(option => option.value === 'form')

  function findImage(image) {
    const [, name] = /^(?:docker\.io\/)?codeupid\/([a-z0-9._-]+)/.exec(image || '') || []
    return Object.hasOwn(images, name) ? images[name] : null
  }

  const pageFields = image => findImage(image)?.page ?? null

  // The features that the image has in every session.
  const installed = image => findImage(image)?.installed ?? []

  // The feature whose shell replaces the one of the image, because every session installs it.
  const shellForAll = (settings, image) => Object.entries(findImage(image)?.picks || {})
    .findLast(([, { key, shell }]) => shell && settings[key] === 'true')?.[0]

  function readSettings(workspace, image) {
    const environment = workspace.run_config?.environment || {}
    const settings = Object.fromEntries(keys.filter(key => key in environment).map(key => [key, String(environment[key])]))
    for (const field of (pageFields(image) || []).filter(showsSwitch)) {
      if (String(environment[switches[field.key]]) === 'true') settings[field.key] = 'form'
    }
    return settings
  }

  const hasFormField = (workspace, key) => Boolean(workspace.launch_config?.launch_form?.some(field => field.key === key))

  // Features to pick can join any launch form. The other fields come with the catalog entry.
  const canAsk = (workspace, key, image) => hasFormField(workspace, key) ||
    Boolean(workspace.launch_config?.launch_form && Object.values(findImage(image)?.picks || {}).some(pick => pick.key === key))

  function settingErrors(settings, image) {
    const errors = {}
    for (const { key, validator_regex: pattern, validator_regex_description: message } of pageFields(image) || []) {
      const value = settings[key]?.trim()
      if (value && pattern && !new RegExp(pattern).test(value)) errors[key] = message
    }
    return errors
  }

  // Merge the settings into run_config and leave out blank ones and those the image lacks.
  function applySettings(workspace, settings, image) {
    const fields = pageFields(image)
    if (!fields) return workspace
    const { environment, ...config } = workspace.run_config || {}
    const merged = { ...environment }
    for (const key of [...keys, ...Object.values(switches)]) delete merged[key]
    for (const field of fields) {
      const value = settings[field.key]?.trim()
      if (!value || (field.options.length && !field.options.some(option => option.value === value))) continue
      if (value === 'form' && showsSwitch(field)) merged[switches[field.key]] = 'true'
      else merged[field.key] = value
    }
    // Kasm starts containers as UID 1000 by default. The initializer needs root, then drops to UID 1000.
    config.user = 'root'
    if (Object.keys(merged).length) config.environment = merged
    const result = { ...workspace, run_config: config }
    if (workspace.launch_config?.launch_form) {
      const { form, picks } = findImage(image)
      const features = Object.values(picks)
      // Build the fields that depend on the offered features again. The others come with the catalog entry.
      const rebuilt = new Set(features.flatMap(({ key, fields, shell }) => [key, ...fields, ...(shell ? [SHELL] : [])]))
      const offered = launchForm({ form, picks }, name => merged[picks[name].key] === 'true' ? 'everyone'
        : merged[switches[picks[name].key]] === 'true' ? 'users' : undefined)
      const order = form.map(({ key }) => key)
      const place = ({ key }) => order.includes(key) ? order.indexOf(key) : order.length
      // The image ignores an answer unless its switch is on, so do not ask for it.
      const kept = workspace.launch_config.launch_form.filter(({ key }) => !rebuilt.has(key) &&
        (!switches[key] || merged[switches[key]] === 'true'))
      result.launch_config = {
        ...workspace.launch_config,
        launch_form: [...kept, ...offered.filter(({ key }) => rebuilt.has(key))].sort((a, b) => place(a) - place(b))
      }
    }
    return result
  }

  return { applySettings, canAsk, installed, pageFields, readSettings, settingErrors, shellForAll }
}

module.exports.launchForm = launchForm
