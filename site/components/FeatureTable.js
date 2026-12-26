import { useState } from 'react'
import Link from 'next/link'
import { Formatted } from './SettingFields'
import { focusRing } from './Tabs'

const columns = 'grid grid-cols-[minmax(0,1fr)_150px] items-center lg:grid-cols-[minmax(0,1fr)_84px_44px_92px_72px] '
const downloads = ' Each session downloads it, so the server needs internet access.'

// Settings with a switch write "true" for what the others call "form". The image default leaves the variable out.
const choices = [{ value: 'false', label: 'Off' }, { value: 'form', label: 'Users choose' }, { value: 'true', label: 'Everyone' }]
export const isFeature = field => Boolean(field.asks) || field.options.some(({ value }) => value === 'form')
const read = (field, value) => field.asks && value === 'true' ? 'form' : value || field.default
const write = (field, choice) => choice === field.default ? '' : field.asks && choice === 'form' ? 'true' : choice

function Row({ id, name, imageDefault, help, children }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="-mx-2 border-t border-line/70 px-2 first:border-t-0 hover:bg-raised/40 lg:first:border-t">
      <div className={columns}>
        <button type="button" aria-expanded={open} aria-controls={`about-${id}`} onClick={() => setOpen(!open)}
          className={focusRing + 'flex min-h-[48px] items-center gap-2.5 text-left font-medium lg:min-h-[34px]'}>
          <span aria-hidden="true" className={'h-1.5 w-1.5 shrink-0 border-b-2 border-r-2 border-muted ' + (open ? 'rotate-45' : '-rotate-45')} />
          <span className="min-w-0">
            {name}
            <span className="block text-xs font-normal text-muted lg:hidden">Image default: {imageDefault}</span>
          </span>
        </button>
        <span className="hidden text-center text-[13px] text-muted lg:block">{imageDefault}</span>
        {children}
      </div>
      {open && (
        <p id={`about-${id}`} className="pb-2.5 pl-4 text-[13px] text-muted">
          {help} <Link href={`/features/${id}/`} className={focusRing + 'text-teal-300 underline underline-offset-2'}>How to use {name}</Link>
        </p>
      )}
    </div>
  )
}

export default function FeatureTable({ fields, builtIn, settings, canAsk, onChange }) {
  return (
    <>
      <div aria-hidden="true" className={columns + 'sticky top-0 z-[1] -mx-2 hidden bg-charcoal px-2 pb-1 text-center text-xs text-muted lg:grid'}>
        <span />
        <span>Image default</span>
        {choices.map(({ value, label }) => <span key={value}>{label}</span>)}
      </div>
      <div>
        {builtIn.map(({ id, name, description }) => (
          <Row key={id} id={id} name={name} imageDefault="Built in" help={description}>
            <span className="text-[13px] text-muted lg:col-span-3 lg:text-center">Always on</span>
          </Row>
        ))}
        {fields.map(field => {
          const name = field.label.replace(/^Install /, '')
          const selected = read(field, settings[field.key])
          const offered = choices.filter(({ value }) => field.asks ? value !== 'true' : value !== 'form' || canAsk(field.key))
          const select = event => onChange(field.key, write(field, event.target.value))
          return (
            <Row key={field.key} id={field.feature} name={name} imageDefault={field.label === name ? 'Off' : 'Not installed'} help={<Formatted text={field.help.replace(downloads, '')} />}>
              <div role="radiogroup" aria-label={name} className="hidden lg:contents">
                {choices.map(({ value, label }) => offered.some(choice => choice.value === value) ? (
                  <label key={value} className="flex h-[34px] cursor-pointer items-center justify-center">
                    <input type="radio" name={field.key} value={value} checked={value === selected} onChange={select} aria-label={label}
                      className={focusRing + 'h-[18px] w-[18px] cursor-pointer appearance-none rounded-full border-2 border-[#7b8f96] outline-offset-2 checked:border-teal-300 checked:bg-[radial-gradient(#5eead4_0_4px,transparent_5px)] hover:border-teal-300'} />
                  </label>
                ) : <span key={value} />)}
              </div>
              <select aria-label={name} value={selected} onChange={select} className={focusRing + 'my-1 h-10 w-full rounded-lg border border-[#7b8f96] bg-page px-2 text-base lg:hidden'}>
                {offered.map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
              </select>
            </Row>
          )
        })}
      </div>
      <p className="mt-3 text-[13px] text-muted">
        Users choose adds a question to the launch form. Each session downloads the tools that are not in the image, so the server needs internet access.
      </p>
    </>
  )
}
