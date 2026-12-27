import { Field, inputStyle } from './SettingFields'

const filters = [
  { value: '', label: 'Blocked' },
  { value: 'off', label: 'Allowed' }
]
const about = {
  '': 'Docker blocks the sandbox of Chromium and Electron apps. Those that users install, such as Claude Desktop, close at once.',
  off: 'Apps that users install can open. This turns off Docker’s filter for system calls, so a flaw in the Linux kernel of the server is easier to use from a session.',
  custom: 'This entry brings its own filter.'
}
const sizes = ['512m', '1g', '2g', '4g']

export default function ContainerFields({ options, onChange }) {
  const { seccomp, shm_size: size } = options
  const select = (key, choices) => (
    <select id={key} value={options[key]} aria-describedby={key + '_help'} onChange={event => onChange({ ...options, [key]: event.target.value })}
      className={inputStyle + 'h-[38px] border-[#7b8f96]'}>
      {choices.map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
    </select>
  )
  return (
    <>
      <div className="grid gap-x-4 gap-y-3.5">
        <Field id="seccomp" label="Sandbox of desktop apps" help={about[seccomp]}>
          {select('seccomp', seccomp === 'custom' ? [...filters, { value: 'custom', label: 'Custom filter' }] : filters)}
        </Field>
        <Field id="shm_size" label="Shared memory" help="Electron apps crash when it is full, for example with many windows. It counts as memory of the session only when used.">
          {select('shm_size', [{ value: '', label: 'Kasm’s default' },
            ...(!size || sizes.includes(size) ? sizes : [size, ...sizes]).map(value => ({ value, label: value.replace(/^(\d+)([mg])$/, (_, number, unit) => `${number} ${unit.toUpperCase()}B`) }))])}
        </Field>
      </div>
      <p className="mt-3 text-[13px] text-muted">These apply to every session of the workspace, with any image. Existing sessions keep what they started with.</p>
    </>
  )
}
