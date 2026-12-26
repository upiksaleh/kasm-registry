import { focusRing } from './Tabs'

export const inputStyle = focusRing + 'block w-full rounded-lg border bg-page px-2.5 py-2 text-base outline-offset-2 lg:text-sm '

// Definitions mark code with backticks.
export const Formatted = ({ text }) => text.split('`').map((part, index) => index % 2 ? <code key={index}>{part}</code> : part)

export function Field({ id, label, help, error, wide, children }) {
  return (
    <div className={wide ? 'sm:col-span-2' : ''}>
      <label htmlFor={id} className="mb-1.5 block font-medium">{label}</label>
      {children}
      {(error || help) && <p id={id + '_help'} className={'mt-1.5 text-[13px] ' + (error ? 'text-red-300' : 'text-muted')}>{error || help}</p>}
    </div>
  )
}

// "shell" is a shell that every session installs. It takes the place of the one in the image.
export default function SettingFields({ fields, settings, errors, shell, onChange }) {
  return (
    <div className="grid gap-x-4 gap-y-3.5 sm:grid-cols-2">
      {fields.map(({ key, label, help, input_type, options, default: value }) => {
        const names = Object.fromEntries(options.map(option => [option.value, option.label]))
        const imageDefault = key === 'CODEUP_SHELL' && shell || names[value] || value
        const props = {
          id: key, value: settings[key] || '', onChange: event => onChange(key, event.target.value),
          'aria-describedby': key + '_help', 'aria-invalid': Boolean(errors[key])
        }
        return (
          <Field key={key} id={key} label={label} help={<Formatted text={help} />} error={errors[key]} wide={['CODEUP_SSH_KEY', 'CODEUP_DOTFILES'].includes(key)}>
            {input_type === 'select' ? (
              <select {...props} className={inputStyle + 'h-[38px] border-[#7b8f96]'}>
                <option value="">{imageDefault ? `Image default: ${imageDefault}` : 'Image default'}</option>
                {options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
            ) : (
              <input {...props} type={input_type} placeholder={imageDefault ? `Image default: ${imageDefault}` : 'Not set'}
                className={inputStyle + 'placeholder:text-muted ' + (errors[key] ? 'border-red-300' : 'border-[#7b8f96]')} />
            )}
          </Field>
        )
      })}
    </div>
  )
}
