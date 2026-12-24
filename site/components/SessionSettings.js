import Select from 'react-select'

// Definitions mark code with backticks.
const formatted = text => text.split('`').map((part, index) => index % 2 ? <code key={index}>{part}</code> : part)

function Field({ field, value, error, onChange, selectStyles }) {
  const { key, label, help, input_type, options } = field
  const items = [{ value: '', label: 'Image default' }, ...options]
  return (
    <>
      <label htmlFor={key} className='mb-2 font-medium'>{label}</label>
      {input_type === 'select' ? (
        <>
          <Select
            instanceId={key}
            inputId={key}
            options={items}
            onChange={(item) => onChange(key, item.value)}
            styles={selectStyles}
            value={items.find(item => item.value === value) || items[0]}
          />
          <p className='mb-6 mt-2 opacity-70'>{formatted(help)}</p>
        </>
      ) : (
        <>
          <input id={key} type={input_type} value={value} onChange={(event) => onChange(key, event.target.value)} aria-invalid={Boolean(error)} aria-describedby={key + '_help'} className={'mb-2 p-2 rounded-lg bg-slate-100 border border-solid ' + (error ? 'border-red-700' : 'border-slate-400')} />
          <p id={key + '_help'} className={'mb-6 ' + (error ? 'text-red-800' : 'opacity-70')}>{error || formatted(help)}</p>
        </>
      )}
    </>
  )
}

export default function SessionSettings({ fields, settings, errors, onChange, selectStyles, hasLaunchForm, canAsk }) {
  return (
    <>
      <h2 className='text-lg font-medium mt-4 mb-2'>Session Defaults</h2>
      <p className='mb-6 opacity-70'>
        These values are saved under <code>run_config</code> and apply to every user. Blank fields keep the image default.
        {hasLaunchForm && ' Users can change them in the launch form when they start a session.'}
      </p>
      {fields.filter(({ key }) => key !== 'CODEUP_FORM_DOTFILES' || canAsk('CODEUP_DOTFILES')).map(field => (
        <Field
          key={field.key}
          field={canAsk(field.key) ? field : { ...field, options: field.options.filter(option => option.value !== 'form') }}
          value={settings[field.key] || ''}
          error={errors[field.key]}
          onChange={onChange}
          selectStyles={selectStyles}
        />
      ))}
    </>
  )
}
