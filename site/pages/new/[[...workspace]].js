import Head from 'next/head'
import { useState, useEffect } from 'react'
import { saveAs } from 'file-saver';
import CreatableSelect from 'react-select/creatable';
import { NotificationManager } from 'react-notifications'
import { useRouter } from 'next/router'
import allworkspaces from '../../../public/list.json'
import ContainerFields from '../../components/ContainerFields'
import FeatureTable, { isFeature } from '../../components/FeatureTable'
import JsonView from '../../components/JsonView'
import SettingFields, { Field, inputStyle } from '../../components/SettingFields'
import Tabs, { focusRing } from '../../components/Tabs'
import features from '../../features.json'
import images from '../../session-settings.json'
import codeupSettings from '../../lib/codeup-settings'
import { applyContainer, readContainer } from '../../lib/container-options'
import copyText from '../../lib/copy'
import { majorMinor } from '../../lib/versions'

const { applySettings, canAsk, installed, pageFields, readSettings, settingErrors, shellForAll } = codeupSettings(images)

export async function getStaticPaths() {
  let paths = allworkspaces.workspaces.map(workspace => ({
    params: {
      workspace: [btoa(workspace.friendly_name)]
    }
  }))
  paths.push({
    params: { workspace: null }
  })
  return {
    paths,
    fallback: false, // can also be true or 'blocking'
  }
}

// `getStaticPaths` requires using `getStaticProps`
export async function getStaticProps({ params }) {
  const workspace = params.workspace
  return {
    // Passed to the page component as props
    props: { workspace: workspace ?? null },
  }
}

const defaultEntry = {
  friendly_name: null,
  image_src: null,
  description: null,
  cores: 2,
  memory: 2768,
  gpu_count: 0,
  cpu_allocation_method: "Inherit",
  docker_registry: "https://index.docker.io/v1/",
  categories: [],
  require_gpu: false,
  enabled: true,
  image_type: 'Container',
}

const categories = ['Browser', 'Communication', 'Desktop', 'Development', 'Games', 'Multimedia', 'Office', 'Privacy', 'Productivity', 'Remote Access']
const asOption = value => ({ value, label: value })

// The parts of the entry that Kasm has a field for, and the entry itself.
const parts = [
  { id: 'run', label: 'Run Config', place: 'Docker Run Config Override', pick: entry => entry.run_config },
  { id: 'launch', label: 'Launch Config', place: 'Launch Config', pick: entry => entry.launch_config },
  { id: 'all', label: 'workspace.json', pick: entry => entry }
]

const imageOf = (entry, selected) => entry.compatibility?.[selected]?.image ?? entry.name

function friendlyUrl(url) {
  // make the url lowercase
  var encodedUrl = url.toString().toLowerCase();
  // replace & with and
  encodedUrl = encodedUrl.split(/\&+/).join("-and-")
  // remove invalid characters
  encodedUrl = encodedUrl.split(/[^a-z0-9]/).join("-");
  // remove duplicates
  encodedUrl = encodedUrl.split(/-+/).join("-");
  // trim leading & trailing characters
  encodedUrl = encodedUrl.replace(/^-|-$/g, '');
  return encodedUrl;
}

// What the page shows for a catalog entry, before any change. It depends on what the visitor chose in the catalog.
function openEntry(workspace) {
  if (!workspace) return { entry: defaultEntry, selected: -1, settings: {}, container: readContainer(), tab: 'entry', part: 'all' }
  const { sha, ...details } = allworkspaces.workspaces.find(el => el.friendly_name === atob(workspace[0]))
  const entries = details.compatibility || []
  const version = localStorage.getItem("version")
  const index = entries.findIndex(item => majorMinor(item.version) === version)
  const selected = index < 0 ? entries.length - 1 : index
  // A catalog card adds the channel that was chosen on it.
  const channel = new URLSearchParams(window.location.search).get('channel')
  if (entries[selected]?.available_tags?.includes(channel)) {
    details.compatibility = entries.map((item, index) => index === selected
      ? { ...item, image: item.image.replace(/:[^:/]*$/, ':' + channel) } : item)
  }
  const entry = { ...defaultEntry, ...details }
  const image = imageOf(entry, selected)
  return {
    entry, selected, settings: readSettings(entry, image), container: readContainer(entry),
    ...(pageFields(image) ? { tab: 'features', part: 'run' } : { tab: 'entry', part: 'all' })
  }
}

const selectStyles = (() => {
  const indicator = (base) => ({ ...base, color: '#a3b3b8', padding: 6, ':hover': { color: '#e2e8f0' } })
  return {
    control: (base, { isFocused }) => ({
      ...base,
      background: "#13191b",
      borderRadius: '0.5rem',
      borderColor: isFocused ? '#5eead4' : "#7b8f96",
      boxShadow: isFocused ? '0 0 0 1px #5eead4' : 'none',
      ':hover': {}
    }),
    menu: (base) => ({ ...base, backgroundColor: '#13191b', border: '1px solid #3f4d52', zIndex: 2 }),
    option: (base, { isFocused, isSelected }) => ({
      ...base,
      color: '#e2e8f0',
      backgroundColor: isSelected ? '#087c73' : isFocused ? '#2b363a' : 'transparent',
      ':active': { backgroundColor: '#087c73' }
    }),
    input: (base) => ({ ...base, color: '#e2e8f0' }),
    placeholder: (base) => ({ ...base, color: '#a3b3b8' }),
    dropdownIndicator: indicator,
    clearIndicator: indicator,
    indicatorSeparator: (base) => ({ ...base, backgroundColor: '#3f4d52' }),
    multiValue: (base) => ({ ...base, backgroundColor: '#2b363a' }),
    multiValueLabel: (base) => ({ ...base, color: '#e2e8f0' })
  }
})()

const buttonStyle = focusRing + 'flex min-h-[44px] grow items-center justify-center whitespace-nowrap rounded-lg border px-3.5 font-medium outline-offset-2 disabled:pointer-events-none disabled:opacity-50 lg:min-h-[36px] lg:grow-0 '

export default function New({ workspace }) {
  const router = useRouter()
  const [opened, setOpened] = useState(null)
  const [entry, setEntry] = useState(defaultEntry)
  const [settings, setSettings] = useState({})
  const [container, setContainer] = useState(readContainer())
  const [icon, setIcon] = useState(null)
  const [resets, setResets] = useState(0)
  const [tab, setTab] = useState('entry')
  const [part, setPart] = useState('all')
  // On a phone, the JSON is one more tab next to those of the form.
  const [showJson, setShowJson] = useState(false)

  const show = (next) => {
    setOpened(next)
    setEntry(next.entry)
    setSettings(next.settings)
    setContainer(next.container)
    setIcon(null)
    setResets(count => count + 1)
  }

  useEffect(() => {
    const next = openEntry(workspace)
    show(next)
    setTab(next.tab)
    setPart(next.part)
    setShowJson(false)
  }, [workspace])

  useEffect(() => () => { if (icon) URL.revokeObjectURL(icon.url) }, [icon])

  const selected = opened?.selected ?? -1
  const image = imageOf(entry, selected)
  const fields = pageFields(image)?.filter(({ asks }) => !asks || canAsk(entry, asks, image))
  const errors = settingErrors(settings, image)
  const hasErrors = Object.keys(errors).length > 0
  const output = applyContainer(applySettings(entry, settings, image), container)
  const before = opened ? applyContainer(applySettings(opened.entry, opened.settings, imageOf(opened.entry, selected)), opened.container) : output

  const tabs = [...(fields ? [{ id: 'features', label: 'Features' }, { id: 'defaults', label: 'Defaults', bad: hasErrors }] : []), { id: 'container', label: 'Container' }, { id: 'entry', label: 'Catalog entry' }]
  // Another image can take tabs away.
  const openTab = tabs.some(({ id }) => id === tab) ? tab : 'entry'
  const shownParts = parts.filter(({ pick }) => pick(output))
  const openPart = shownParts.find(({ id }) => id === part) || parts.at(-1)

  const changeTab = (id) => {
    setShowJson(id === 'json')
    if (id === 'json') return
    setTab(id)
    if (id === 'entry') setPart('all')
    else if (part === 'all') setPart('run')
  }

  // The catalog names an icon after its folder, so it keeps that name unless there is a new picture.
  const withIcon = (next, file) => next.friendly_name && (file || !workspace)
    ? { ...next, image_src: friendlyUrl(next.friendly_name) + '.' + (file ? file.name.split('.').pop() : 'png') } : next
  const updateEntry = (change) => setEntry(withIcon({ ...entry, ...change }, icon?.file))
  const updateImage = (value) => updateEntry(entry.compatibility?.[selected]
    ? { compatibility: entry.compatibility.map((item, index) => index === selected ? { ...item, image: value } : item) } : { name: value })
  const updateSetting = (key, value) => setSettings({ ...settings, [key]: value })
  const updateIcon = (file) => {
    if (!file) return
    setIcon({ file, url: URL.createObjectURL(file) })
    setEntry(withIcon(entry, file))
  }

  const picture = icon?.url || (workspace && opened && `${router.basePath}/icons/${opened.entry.image_src}`)

  const copy = ({ label, place, pick }) => {
    if (copyText(JSON.stringify(pick(output), null, 2))) NotificationManager.info(`Paste it into ${place} in Kasm.`, `${label} copied`, 4000)
    else NotificationManager.error('Select the text and copy it yourself.', `${label} not copied`, 4000)
  }

  const downloadZip = () => {
    var JSZip = require("jszip");
    const zip = new JSZip()
    const folder = zip.folder(entry.friendly_name)
    folder.file('workspace.json', JSON.stringify(output, null, 2))
    if (icon) {
      folder.file(entry.image_src, icon.file)
    }
    else if (picture) {
      const promise = fetch(picture).then(response => response.blob())
      folder.file(entry.image_src, promise)
    }
    zip.generateAsync({ type: "blob" })
      .then(function (content) {
        // Force down of the Zip file
        saveAs(content, friendlyUrl(entry.friendly_name) + '.zip');
      });
  }

  return (
    <div className="p-3 text-sm sm:p-5 lg:h-full">
      <Head>
        <title>{process.env.name} Workspace Registry</title>
        <meta name="description" content={process.env.description} />
        <link rel="icon" href={process.env.icon} />
      </Head>
      <div className="mx-auto flex max-w-3xl flex-col rounded-xl border border-line bg-charcoal lg:h-full lg:max-w-7xl lg:overflow-hidden">
        <div className="flex shrink-0 items-center gap-3 border-b border-line px-4 py-2.5">
          {picture ? <img src={picture} alt="" className="h-10 w-10 shrink-0 object-contain" />
            : <span className="h-10 w-10 shrink-0 rounded-lg border border-dashed border-[#7b8f96]" />}
          <div className="min-w-0 grow">
            <h1 className="break-words text-lg font-semibold leading-6">{opened ? entry.friendly_name || 'New workspace' : '\u00a0'}</h1>
            <p className="text-[13px] text-muted [overflow-wrap:anywhere]">{opened ? image || 'Enter a name and a Docker image to start.' : '\u00a0'}</p>
          </div>
          <button type="button" disabled={!icon && JSON.stringify(output) === JSON.stringify(before)} onClick={() => show(opened)}
            className={buttonStyle + 'shrink-0 !grow-0 border-[#7b8f96] hover:bg-raised'}>Reset</button>
        </div>

        <div className="lg:grid lg:min-h-0 lg:grow lg:grid-cols-2">
          <section aria-label="Settings" className="flex min-h-0 min-w-0 flex-col border-line lg:border-r">
            <Tabs label="Settings" name="settings" tabs={[...tabs, { id: 'json', label: 'JSON', className: 'lg:hidden' }]}
              selected={showJson ? 'json' : openTab} onSelect={changeTab} />
            <div role="tabpanel" aria-labelledby={`settings-${openTab}`} className={'min-h-0 overflow-y-auto px-4 pb-4 pt-3 ' + (showJson ? 'hidden lg:block' : '')}>
              {openTab === 'features' && (
                <FeatureTable
                  key={image}
                  features={features}
                  fields={fields.filter(isFeature)}
                  builtIn={features.filter(({ id, category }) => installed(image).includes(id) && category !== 'personal' &&
                    !fields.some(field => field.feature === id && isFeature(field))).map(({ id }) => id)}
                  settings={settings}
                  canAsk={key => canAsk(entry, key, image)}
                  onChange={changes => setSettings({ ...settings, ...changes })}
                />
              )}
              {openTab === 'defaults' && (
                <>
                  <SettingFields fields={fields.filter(field => !isFeature(field))} settings={settings} errors={errors}
                    shell={features.find(({ id }) => id === shellForAll(settings, image))?.name} onChange={updateSetting} />
                  <p className="mt-3 text-[13px] text-muted">
                    These values are saved under <code>run_config</code> and apply to every user.
                    {entry.launch_config && ' Users can change them in the launch form when they start a session.'}
                  </p>
                </>
              )}
              {openTab === 'container' && <ContainerFields options={container} onChange={setContainer} />}
              {openTab === 'entry' && (
                <div className="grid gap-x-4 gap-y-3.5 sm:grid-cols-2">
                  <Field id="friendly_name" label="Friendly Name" help="The name users see in the catalog.">
                    <input id="friendly_name" value={entry.friendly_name || ''} onChange={event => updateEntry({ friendly_name: event.target.value })} className={inputStyle + 'border-[#7b8f96]'} />
                  </Field>
                  <Field id="categories" label="Categories" help="Choose existing categories or add your own.">
                    <CreatableSelect
                      instanceId="categories"
                      inputId="categories"
                      isMulti
                      options={categories.map(asOption)}
                      onChange={items => updateEntry({ categories: items.map(({ value }) => value) })}
                      styles={selectStyles}
                      value={entry.categories.map(asOption)}
                    />
                  </Field>
                  <Field id="description" label="Description" wide>
                    <textarea id="description" rows={2} value={entry.description || ''} onChange={event => updateEntry({ description: event.target.value.replace(/\n/g, ' ') })} className={inputStyle + 'border-[#7b8f96]'} />
                  </Field>
                  <Field id="name" label={entry.compatibility ? `Docker Image for Kasm ${entry.compatibility[selected]?.version}` : 'Docker Image'} wide
                    help={<>Images under <code>codeupid/</code> that this registry builds add the Features and Defaults tabs.</>}>
                    <input id="name" value={image || ''} placeholder="kasmweb/filezilla:develop" spellCheck={false} onChange={event => updateImage(event.target.value)} className={inputStyle + 'border-[#7b8f96] placeholder:text-muted'} />
                  </Field>
                  <fieldset>
                    <legend className="mb-1.5 font-medium">Architecture</legend>
                    <div className="flex gap-5">
                      {['amd64', 'arm64'].map(name => (
                        <label key={name} className="flex h-[38px] cursor-pointer items-center gap-2">
                          <input type="checkbox" checked={Boolean(entry.architecture?.includes(name))} className={focusRing + 'h-[18px] w-[18px] accent-teal-300 outline-offset-2'}
                            onChange={event => updateEntry({ architecture: ['amd64', 'arm64'].filter(item => item === name ? event.target.checked : entry.architecture?.includes(item)) })} />
                          {name}
                        </label>
                      ))}
                    </div>
                  </fieldset>
                  <Field id="icon" label="Icon" help="The download includes it under the right name.">
                    <input key={resets} id="icon" type="file" accept="image/*" onChange={event => updateIcon(event.target.files[0])}
                      className={inputStyle + '!p-1 border-[#7b8f96] file:mr-2.5 file:h-7 file:rounded file:border-0 file:bg-raised file:px-2.5 file:text-slate-200'} />
                  </Field>
                </div>
              )}
            </div>
          </section>

          <section aria-label="JSON" className="flex min-h-0 min-w-0 flex-col">
            <div className={(showJson ? 'flex' : 'hidden lg:flex') + ' min-h-0 grow flex-col'}>
              <Tabs label="JSON" name="json" tabs={shownParts} selected={openPart.id} onSelect={setPart} />
              <JsonView
                key={(workspace?.[0] || '') + openPart.id}
                value={openPart.pick(output)}
                before={openPart.pick(before)}
                note={openPart.place ? <>In Kasm, paste it into <strong>{openPart.place}</strong>.</> : 'The whole catalog entry.'}
                labelledBy={`json-${openPart.id}`}
              />
            </div>
            <div className="sticky bottom-0 z-[1] flex shrink-0 flex-wrap items-center gap-2 rounded-b-xl border-t border-line bg-charcoal px-3.5 py-2.5">
              {shownParts.filter(({ place }) => place).map(item => (
                <button key={item.id} type="button" disabled={hasErrors} onClick={() => copy(item)} className={buttonStyle + 'border-[#7b8f96] hover:bg-raised'}>Copy {item.label}</button>
              ))}
              <button type="button" onClick={downloadZip} disabled={hasErrors || !entry.friendly_name} className={buttonStyle + 'border-brand bg-brand text-white hover:bg-teal-800'}>Download ZIP</button>
              <span role="status" className="text-[13px] text-red-300">{hasErrors && 'Fix the marked field under Defaults first.'}</span>
            </div>
          </section>
        </div>
      </div>
    </div>
  )

}

// The settings and the JSON scroll on their own on a computer, so the page itself fits the window.
New.fitsWindow = true
