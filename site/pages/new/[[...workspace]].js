import Head from 'next/head'
import { useState, useEffect, useRef } from 'react'
import { saveAs } from 'file-saver';
import CreatableSelect from 'react-select/creatable';
import Select from 'react-select';
import { useRouter } from 'next/router'
import allworkspaces from '../../../public/list.json'
import { applySettings, hasSudoField, imageFeatures, readSettings, settingErrors } from '../../lib/codeup-settings'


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

export default function New({ workspace }) {

  const name = useRef(null);
  const friendly_name = useRef(null);
  const description = useRef(null);

  const [categories, setCategories] = useState(null)
  const [architecture, setArchitecture] = useState(null)
  const [icon, setIcon] = useState(null)
  const [ext, setExt] = useState('png')
  const [inlineImage, setInlineImage] = useState(null)
  const selectedVersion = useRef(-1)

  const defaultState = {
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

  const [combined, setCombined] = useState(defaultState)
  const [settings, setSettings] = useState({})
  const image = combined.compatibility?.[selectedVersion.current]?.image ?? combined.name
  const features = imageFeatures(image)
  const errors = features ? settingErrors(settings, image) : {}
  const output = applySettings(combined, settings, image)

  const router = useRouter()
  // const { workspace } = router.query

  useEffect(() => {
    if(workspace === null) {
      description.current.value = ''
      name.current.value = ''
      friendly_name.current.value = ''
      setCategories(null)
      setArchitecture(null)
      setIcon(null)
      setInlineImage(null)
      setCombined(defaultState)
      setSettings({})
    }
    else if (workspace && workspace[0]) {
      const { sha, ...workspaceDetails } = allworkspaces.workspaces.find(el => el.friendly_name === atob(workspace[0]))
      description.current.value = workspaceDetails.description
      const entries = workspaceDetails.compatibility || []
      const version = localStorage.getItem("version")
      const index = entries.findIndex(item => item.version.split('.', 2).join('.') === version)
      selectedVersion.current = index < 0 ? entries.length - 1 : index
      name.current.value = entries[selectedVersion.current]?.image ?? workspaceDetails.name ?? ''
      friendly_name.current.value = workspaceDetails.friendly_name
      if (workspaceDetails.categories) {
        let catMap = []
        workspaceDetails.categories.map((e) => catMap.push({
          label: e,
          value: e,
        }))
        setCategories(catMap)
      }
      if (workspaceDetails.architecture) {
        let archMap = []
        workspaceDetails.architecture.map((e) => archMap.push({
          label: e,
          value: e,
        }))
        setArchitecture(archMap)
      }

      setInlineImage(`${router.basePath}/icons/${workspaceDetails.image_src}`)

      setCombined({
        ...defaultState,
        ...workspaceDetails
      })
      setSettings(readSettings(workspaceDetails))
    }
  }, [workspace])

  const customStyles = {
    control: (base, state) => ({
      ...base,
      background: "#f1f5f9",
      borderRadius: '0.5rem',
      borderColor: "#94a3b8"
    }),
    multiValue: (styles, { data }) => {
      return {
        ...styles,
        backgroundColor: '#dde6f1',
      };
    }
  }

  useEffect(() => {
    if (combined && combined.friendly_name) {
      const updateWorkspace = {
        ...combined
      }
      updateWorkspace.image_src = friendlyUrl(updateWorkspace.friendly_name) + '.' + ext
      setCombined(updateWorkspace)
    }
  }, [ext])

  const updateCategories = (items) => {
    const updateWorkspace = {
      ...combined
    }
    updateWorkspace.categories = items.map(cat => cat.value)
    setCombined(updateWorkspace)
    let catMap = []
    updateWorkspace.categories.map((e) => catMap.push({
      label: e,
      value: e,
    }))
    setCategories(catMap)
  }

  const updateArchitecture = (items) => {
    const updateWorkspace = {
      ...combined
    }
    updateWorkspace.architecture = items.map(arch => arch.value)
    setCombined(updateWorkspace)
    let archMap = []
    updateWorkspace.architecture.map((e) => archMap.push({
      label: e,
      value: e,
    }))
    setArchitecture(archMap)
  }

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
    encodedUrl = encodedUrl.trim('-');
    return encodedUrl;
  }

  const downloadZip = () => {
    var JSZip = require("jszip");
    const zip = new JSZip()
    const folder = zip.folder(combined.friendly_name)
    folder.file('workspace.json', JSON.stringify(output, null, 2))
    if (icon) {
      folder.file(combined.image_src, icon.file)
    }
    else if (inlineImage) {
      const promise = fetch(inlineImage).then(response => response.blob())
      folder.file(combined.image_src, promise)
    }
    zip.generateAsync({ type: "blob" })
      .then(function (content) {
        // Force down of the Zip file
        saveAs(content, friendlyUrl(combined.friendly_name) + '.zip');
      });
  }

  const handleChange = (event) => {
    const updateWorkspace = {
      ...combined
    }
    if (event.target.name === 'name' && combined.compatibility?.[selectedVersion.current]) {
      updateWorkspace.compatibility = combined.compatibility.map((item, index) =>
        index === selectedVersion.current ? { ...item, image: event.target.value } : item)
    } else {
      updateWorkspace[event.target.name] = event.target.value
    }
    if (event.target.name === 'icon') {
      delete updateWorkspace.icon
      setIcon({
        value: event.target.value,
        file: event.target.files[0]
      })
      setExt(event.target.value.substr(event.target.value.lastIndexOf('.') + 1))
      setInlineImage(null)
      // return
    }

    if (updateWorkspace.friendly_name && !inlineImage) {
      updateWorkspace.image_src = friendlyUrl(updateWorkspace.friendly_name) + '.' + ext
    }

    setCombined(updateWorkspace)
  }

  const updateSetting = (key, value) => setSettings({ ...settings, [key]: value })

  const settingInput = (key, label, help, type = 'text') => (
    <>
      <label htmlFor={key} className='mb-2 font-medium'>{label}</label>
      <input id={key} type={type} value={settings[key] || ''} onChange={(event) => updateSetting(key, event.target.value)} aria-invalid={Boolean(errors[key])} aria-describedby={key + '_help'} className={'mb-2 p-2 rounded-lg bg-slate-100 border border-solid ' + (errors[key] ? 'border-red-700' : 'border-slate-400')} />
      <p id={key + '_help'} className={'mb-6 ' + (errors[key] ? 'text-red-800' : 'opacity-70')}>{errors[key] || help}</p>
    </>
  )

  const settingSelect = (key, label, help, choices) => {
    const items = [{ value: '', label: 'Image default' }, ...choices]
    return (
      <>
        <label htmlFor={key} className='mb-2 font-medium'>{label}</label>
        <Select
          instanceId={key}
          inputId={key}
          options={items}
          onChange={(item) => updateSetting(key, item.value)}
          styles={customStyles}
          value={items.find(item => item.value === (settings[key] || '')) || items[0]}
        />
        <p className='mb-6 mt-2 opacity-70'>{help}</p>
      </>
    )
  }

  const options = [
    { value: 'Browser', label: 'Browser' },
    { value: 'Communication', label: 'Communication' },
    { value: 'Desktop', label: 'Desktop' },
    { value: 'Development', label: 'Development' },
    { value: 'Games', label: 'Games' },
    { value: 'Multimedia', label: 'Multimedia' },
    { value: 'Office', label: 'Office' },
    { value: 'Privacy', label: 'Privacy' },
    { value: 'Productivity', label: 'Productivity' },
    { value: 'Remote Access', label: 'Remote Access' }
  ]

  return (
    <div className="">
      <Head>
        <title>{process.env.name} Workspace Registry</title>
        <meta name="description" content={process.env.description} />
        <link rel="icon" href={process.env.icon} />
      </Head>
      <div className='flex flex-col lg:flex-row w-full my-20 max-w-6xl text-sm rounded-xl overflow-hidden mx-auto'>
        <div className='w-full lg:w-1/2 p-16 bg-slate-300'>
          <h1 className='text-2xl font-medium mb-2'>Add Workspace</h1>
          <div className='flex flex-col'>
            <p className='mb-8 opacity-70'>Review the workspace settings or download the JSON file and icon for the <code>workspaces/</code> directory.</p>

            <label className='mb-2 font-medium'>Icon</label>
            <input type="file" name="icon" onChange={handleChange} className='mb-2 p-2 rounded-lg bg-slate-100 border border-solid border-slate-400' />
            <p className='mb-6 opacity-70'>Choose an icon. The download will include the renamed image.</p>

            <label className='mb-2 font-medium'>Friendly Name</label>
            <input ref={friendly_name} name="friendly_name" onChange={handleChange} className='mb-2 p-2 rounded-lg bg-slate-100 border border-solid border-slate-400' />
            <p className='mb-6 opacity-70'>Enter the name users will see in the catalog.</p>

            <label className='mb-2 font-medium'>Categories</label>
            <CreatableSelect
              instanceId="1"
              name="categories"
              isMulti
              options={options}
              onChange={updateCategories}
              styles={customStyles}
              value={categories}
            />
            <p className='mb-6 mt-2 opacity-70'>Choose existing categories or add your own.</p>

            <label className='mb-2 font-medium'>Description</label>
            <input ref={description} name="description" onChange={handleChange} className='mb-2 p-2 rounded-lg bg-slate-100 border border-solid border-slate-400' />
            <p className='mb-6 opacity-70'>Briefly describe the workspace.</p>

            <label className='mb-2 font-medium'>Docker Image</label>
            <input ref={name} name="name" onChange={handleChange} className='mb-2 p-2 rounded-lg bg-slate-100 border border-solid border-slate-400' />
            <p className='mb-6 opacity-70'>Enter the Docker image and tag, such as <code className='text-xs p-1 px-2 rounded bg-white/40'>kasmweb/filezilla:develop</code>. Images under <code>codeupid/kasm-</code> show more settings below.</p>

            <label className='mb-2 font-medium'>Architecture</label>
            <Select
              instanceId="2"
              name="architecture"
              isMulti
              options={[
                { value: 'amd64', label: 'amd64' },
                { value: 'arm64', label: 'arm64' },
              ]}
              onChange={updateArchitecture}
              styles={customStyles}
              value={architecture}
            />
            <p className='mb-6 mt-2 opacity-70'>Select the architectures supported by the image.</p>

            {features && (
              <>
                <h2 className='text-lg font-medium mt-4 mb-2'>Session Defaults</h2>
                <p className='mb-6 opacity-70'>
                  These values are saved under <code>run_config</code> and apply to every user. Blank fields keep the image default.
                  {combined.launch_config && ' Users can change them in the launch form when they start a session.'}
                </p>
                {settingInput('CODEUP_USERNAME', 'Linux Username', <>Enter a name, or <code>auto</code> to use each person&apos;s Kasm username.</>)}
                {settingSelect('CODEUP_SHELL', 'Shell', 'Choose from the shells installed in this image.', [
                  { value: 'auto', label: 'Automatic' },
                  ...features.shells.map(shell => ({ value: shell, label: shell[0].toUpperCase() + shell.slice(1) }))
                ])}
                {features.themes && settingInput('CODEUP_OMZ_THEME', 'Oh My Zsh Theme', <>Enter a bundled theme, such as <code>robbyrussell</code>.</>)}
                {settingSelect('CODEUP_SUDO', 'Sudo Access', 'Allow passwordless root access inside the container only for trusted users.', [
                  { value: 'false', label: 'Disabled' },
                  { value: 'true', label: 'Enabled for everyone' },
                  ...(hasSudoField(combined) ? [{ value: 'form', label: 'Let users choose' }] : [])
                ])}
                {settingInput('CODEUP_GIT_NAME', 'Git Name', 'Leave blank unless every user shares one Git identity.')}
                {settingInput('CODEUP_GIT_EMAIL', 'Git Email', 'This address is public if you publish the registry.', 'email')}
              </>
            )}

          </div>
        </div>
        <div className='w-full lg:w-1/2 p-16 bg-slate-100'>
          <Workspace workspace={combined} icon={icon} inlineImage={inlineImage} />
          <pre className='my-8 overflow-y-auto text-xs'>{JSON.stringify(output, null, 2)}</pre>
          <button onClick={downloadZip} disabled={Object.keys(errors).length > 0} className='p-4 relative z-10 px-5 bg-brand border-t border-white/20 border-solid hover:bg-charcoal transition m-2 rounded items-center text-white/70 flex cursor-pointer disabled:opacity-50 disabled:pointer-events-none'>Download</button>
        </div>
      </div>
    </div>
  )

}


function Workspace({ workspace, icon, inlineImage }) {

  const [showDescription, setShowDescription] = useState(false);

  const [srcBlob, setSrcBlob] = useState(null)
  useEffect(() => {
    if (!icon?.file) return
    const url = URL.createObjectURL(icon.file)
    setSrcBlob(url)
    return () => URL.revokeObjectURL(url)
  }, [icon])

  const installButton = () => {
    return <button className={"text-xs w-full p-4 py-1 rounded-lg flex justify-center items-center bg-brand font-bold text-white"}>Install</button>
  }
  const editButton = () => {
    return <div className="text-xs text-color w-full p-4 py-1 rounded-lg bg-black/5 flex justify-center items-center">Edit</div>
  }

  return (
    <div className={"rounded-xl group w-full shadow max-w-xs relative overflow-hidden h-[100px] border border-solid flex flex-col justify-between bg-slate-300 border-slate-400/50"}>
      <div className={"absolute top-0 left-0 right-0 h-[200px] transition-all" + (showDescription ? ' -translate-y-1/2' : '')}>
        <div onClick={() => setShowDescription(true)} className={"h-[100px] p-4 relative overflow-hidden cursor-pointer"}>
          <img className="h-12 absolute left-3 top-2" src={inlineImage || srcBlob || undefined} alt={workspace.friendly_name} />
          <div className="flex-col pl-16">
            <div className="font-bold leading-4">{workspace.friendly_name || 'Friendly Name'}</div>
            <div className="text-xs opacity-70">{workspace.categories?.[0] || 'Workspace'}</div>
            <div className=" h-8"></div>
          </div>

          <div className="absolute bottom-0 left-0 right-0 bg-slate-400/20 h-8 text-[10px] flex items-center justify-center">
            {workspace.architecture && workspace.architecture.map((arch, index) => (
              <span key={'arch' + index} className="p-2 py-0 m-[1px] inline-block rounded bg-slate-400/70">{arch}</span>
            ))}

            {workspace.categories.map((cat, index) => (
              <span key={'cat' + index} className="p-2 py-0 m-[1px] inline-block rounded bg-slate-300/90">{cat}</span>
            ))}
          </div>
        </div>
        <div className="h-[100px] text-xs relative p-2 pl-4 flex">
          <button className="absolute right-2 top-2 bg-slate-100 rounded-full flex justify-center items-center h-6 w-6" onClick={() => setShowDescription(false)}>
            <svg style={{ height: '14px' }} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 512"><path d="M310.6 150.6c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L160 210.7 54.6 105.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L114.7 256 9.4 361.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0L160 301.3 265.4 406.6c12.5 12.5 32.8 12.5 45.3 0s12.5-32.8 0-45.3L205.3 256 310.6 150.6z" /></svg>
          </button>
          <div className="flex flex-col flex-grow"><div className="font-bold">{workspace.friendly_name}</div> {workspace.description}</div>
          <div className="flex flex-col justify-end gap-1">
            {editButton()}
            {installButton()}
          </div>
        </div>
      </div>
    </div>
  )
}
