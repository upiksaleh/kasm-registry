// Session settings of the codeupid images on the New page. processing/session_settings.py describes
// the fields of each image: { "<image>": { page: [...fields], switches: { "<setting>": "<variable>" }, picks: [...form fields] } }.
module.exports = images => {
  const known = Object.values(images)
  const switches = Object.assign({}, ...known.map(image => image.switches))
  const keys = [...new Set(known.flatMap(image => image.page.map(field => field.key)))]
  // A setting with this option shows its switch as one of the choices.
  const showsSwitch = field => field.options.some(option => option.value === 'form')

  function findImage(image) {
    const [, name] = /^(?:docker\.io\/)?codeupid\/kasm-([a-z0-9._-]+)/.exec(image || '') || []
    return Object.hasOwn(images, name) ? images[name] : null
  }

  const pageFields = image => findImage(image)?.page ?? null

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
    Boolean(workspace.launch_config?.launch_form && findImage(image)?.picks.some(field => field.key === key))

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
    // The image ignores these answers unless their switch is on, so do not ask for them.
    const ignored = Object.keys(switches).filter(key => merged[switches[key]] !== 'true')
    const added = findImage(image).picks.filter(({ key }) => merged[switches[key]] === 'true' &&
      canAsk(workspace, key, image) && !hasFormField(workspace, key))
    if (added.length || ignored.some(key => hasFormField(workspace, key))) {
      const { launch_form, ...launch } = workspace.launch_config
      result.launch_config = { ...launch, launch_form: [...launch_form.filter(field => !ignored.includes(field.key)), ...added] }
    }
    return result
  }

  return { applySettings, canAsk, pageFields, readSettings, settingErrors }
}
