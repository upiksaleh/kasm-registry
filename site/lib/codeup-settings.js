// Session settings of the codeupid images on the New page. processing/session_settings.py describes
// the fields of each image: { "<image>": { form: [...fields], page: [...fields], switches: { "<setting>": "<variable>" },
// picks: { "<feature>": { key: "<setting>", fields: ["<setting>"], shell: "<shell>", group: "<question>", opt_in: true } }, installed: ["<feature>"] } }.
// A pick has a shell if it installs one. The shell itself has the name of its feature. Tools have a group, whose question
// is in the form as well. The catalog leaves out a pick with opt_in, unless an entry names it.
const SHELL = 'CODEUP_SHELL'

// The questions that open the tools of a group.
const groupKeys = picks => new Set(Object.values(picks).flatMap(({ group }) => group ?? []))

// Build the launch form of an image with the features that a workspace offers for a session. offer(name) returns
// 'users' if they can pick the feature, 'everyone' if each session installs it, or nothing.
function launchForm({ form, picks, switches }, offer) {
  const features = Object.entries(picks).map(([name, pick]) => ({ ...pick, offered: offer(name) }))
  const hidden = new Set(features.flatMap(({ key, fields, offered }) =>
    [...(offered === 'users' ? [] : [key]), ...fields.filter(field => !offered || (offered === 'everyone' && field in switches))]))
  const missing = Object.keys(picks).filter(name => !offer(name))
  const groupOf = Object.fromEntries(features.filter(({ group }) => group).flatMap(({ key, fields, group }) => [key, ...fields].map(item => [item, group])))
  const names = {}
  for (const { key, label } of form.filter(({ key }) => key in groupOf && !hidden.has(key))) {
    if (features.some(pick => pick.key === key)) (names[groupOf[key]] ??= []).push(label.replace(/^Install /, ''))
  }
  // What to install, such as the names of packages, matters only after a yes.
  const answers = Object.fromEntries(features.filter(({ shell, group }) => !shell && !group)
    .flatMap(({ key, fields }) => fields.filter(field => field in switches).map(field => [field, key])))
  // A question for a single tool would only add a step.
  const asks = group => names[group]?.length > 1
  return form.filter(({ key }) => !hidden.has(key) && (!groupKeys(picks).has(key) || asks(key)))
    // Kasm 1.17 to 1.19 compares value_regex with the answer as plain text, so a pattern would hide the field from everyone.
    // It does not send the answers of hidden fields, so closing a group drops its picks.
    .map(field => asks(field.key) ? { ...field, help: names[field.key].join(', ') + '.' }
      : asks(groupOf[field.key]) ? { ...field, display_if: [{ key: groupOf[field.key], value_regex: 'choose' }] }
        : field.key in answers ? { ...field, display_if: [{ key: answers[field.key], value_regex: 'true' }] } : field)
    .map(field => field.key === SHELL ? { ...field, options: field.options.filter(({ value }) => !missing.includes(value)) } : field)
    // Bash alone is not a choice, unless a feature brings another shell.
    .filter(({ key, options }) => key !== SHELL || options.filter(({ value }) => value !== 'default').length > 1 ||
      features.some(({ shell, offered }) => shell && offered))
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

  // The shell that replaces the one of the image, because every session installs it.
  const shellForAll = (settings, image) => Object.values(findImage(image)?.picks || {})
    .find(({ key, shell }) => shell && settings[key] === 'true')?.shell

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
      const { form, picks, switches } = findImage(image)
      const features = Object.values(picks)
      // Build the fields that depend on the offered features again. The others come with the catalog entry.
      const rebuilt = new Set([...groupKeys(picks), ...features.flatMap(({ key, fields, shell }) => [key, ...fields, ...(shell ? [SHELL] : [])])])
      const offered = launchForm({ form, picks, switches }, name => merged[picks[name].key] === 'true' ? 'everyone'
        : merged[switches[picks[name].key]] === 'true' ? 'users' : undefined).map(field => {
        // Without a choice for the workspace default, such as for the theme, the form starts with the administrator's value.
        const value = merged[field.key]
        if (!value || !features.some(({ fields }) => fields.includes(field.key)) || field.input_type !== 'select' ||
          field.options.some(option => option.value === 'default')) return field
        const options = field.options.some(option => option.value === value) ? field.options : [{ label: value, value }, ...field.options]
        return { ...field, value, options }
      })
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
