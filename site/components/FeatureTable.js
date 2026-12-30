import { useState } from 'react'
import Link from 'next/link'
import { groupFeatures } from '../lib/features'
import { Formatted } from './SettingFields'
import { focusRing } from './Tabs'

const columns = 'grid grid-cols-[minmax(0,1fr)_150px] items-center lg:grid-cols-[minmax(0,1fr)_84px_44px_92px_72px] '
const downloads = ' Each session downloads it, so the server needs internet access.'

// Settings with a switch write "true" for what the others call "form". The image default leaves the variable out.
const choices = [{ value: 'false', label: 'Off' }, { value: 'form', label: 'Users choose' }, { value: 'true', label: 'Everyone' }]
export const isFeature = field => Boolean(field.asks) || field.options.some(({ value }) => value === 'form')
const read = (field, value) => field.asks && value === 'true' ? 'form' : value || field.default
const write = (field, choice) => choice === field.default ? '' : field.asks && choice === 'form' ? 'true' : choice

const rowStyle = '-mx-2 border-t border-line/70 px-2 first:border-t-0 hover:bg-raised/40 lg:first:border-t'
const Arrow = ({ open }) => <span aria-hidden="true" className={'h-1.5 w-1.5 shrink-0 border-b-2 border-r-2 border-muted ' + (open ? 'rotate-45' : '-rotate-45')} />

// One of the choices for a feature or a whole group. "selected" is empty when the features of a group differ.
function Choices({ id, name, offered, selected, onSelect }) {
  return (
    <>
      <div role="radiogroup" aria-label={name} className="hidden lg:contents">
        {choices.map(({ value, label }) => offered.includes(value) ? (
          <label key={value} className="flex h-[34px] cursor-pointer items-center justify-center">
            <input type="radio" name={id} value={value} checked={value === selected} onChange={() => onSelect(value)} aria-label={label}
              className={focusRing + 'h-[18px] w-[18px] cursor-pointer appearance-none rounded-full border-2 border-[#7b8f96] outline-offset-2 checked:border-teal-300 checked:bg-[radial-gradient(#5eead4_0_4px,transparent_5px)] hover:border-teal-300'} />
          </label>
        ) : <span key={value} />)}
      </div>
      <select aria-label={name} value={selected} onChange={event => onSelect(event.target.value)} className={focusRing + 'my-1 h-10 w-full rounded-lg border border-[#7b8f96] bg-page px-2 text-base lg:hidden'}>
        {!selected && <option value="" disabled>Mixed</option>}
        {choices.filter(({ value }) => offered.includes(value)).map(({ value, label }) => <option key={value} value={value}>{label}</option>)}
      </select>
    </>
  )
}

function Row({ id, name, imageDefault, help, nested, children }) {
  const [open, setOpen] = useState(false)
  return (
    <div className={rowStyle}>
      <div className={columns}>
        <button type="button" aria-expanded={open} aria-controls={`about-${id}`} onClick={() => setOpen(!open)}
          className={focusRing + 'flex min-h-[48px] items-center gap-2.5 text-left lg:min-h-[34px] ' + (nested ? 'pl-4' : 'font-medium')}>
          <Arrow open={open} />
          <span className="min-w-0">
            {name}
            <span className="block text-xs font-normal text-muted lg:hidden">Image default: {imageDefault}</span>
          </span>
        </button>
        <span className="hidden text-center text-[13px] text-muted lg:block">{imageDefault}</span>
        {children}
      </div>
      {open && (
        <p id={`about-${id}`} className={'pb-2.5 text-[13px] text-muted ' + (nested ? 'pl-8' : 'pl-4')}>
          {help} <Link href={`/features/${id}/`} className={focusRing + 'text-teal-300 underline underline-offset-2'}>How to use {name}</Link>
        </p>
      )}
    </div>
  )
}

// A closed group shows its tools in one line. Its choice changes all of them.
function Group({ title, tools, names, children, ...choice }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <div className={rowStyle}>
        <div className={columns}>
          <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}
            className={focusRing + 'flex min-h-[48px] items-center gap-2.5 text-left font-medium lg:col-span-2 lg:min-h-[44px]'}>
            <Arrow open={open} />
            <span className="min-w-0">
              {title}
              <span className="block text-xs font-normal text-muted lg:truncate">{names.join(', ')}</span>
            </span>
          </button>
          {tools.length > 0 ? <Choices name={title} {...choice} /> : <span className="text-[13px] text-muted lg:col-span-3 lg:text-center">Always on</span>}
        </div>
      </div>
      {open && children}
    </>
  )
}

export default function FeatureTable({ features, fields, builtIn, settings, canAsk, onChange }) {
  const fieldOf = Object.fromEntries(fields.map(field => [field.feature, field]))
  const nameOf = field => field.label.replace(/^Install /, '')
  const offeredFor = field => choices.map(({ value }) => value).filter(value => field.asks ? value !== 'true' : value !== 'form' || canAsk(field.key))
  const selectedFor = field => read(field, settings[field.key])
  const change = (list, choice) => onChange(Object.fromEntries(list.map(field => [field.key, write(field, choice)])))

  const row = ({ id, name, description }, nested) => {
    const field = fieldOf[id]
    if (!field) {
      return (
        <Row key={id} id={id} name={name} imageDefault="Built in" help={description} nested={nested}>
          <span className="text-[13px] text-muted lg:col-span-3 lg:text-center">Always on</span>
        </Row>
      )
    }
    const label = nameOf(field)
    return (
      <Row key={id} id={id} name={label} imageDefault={field.label === label ? 'Off' : 'Not installed'} nested={nested}
        help={<Formatted text={field.help.replace(downloads, '')} />}>
        <Choices id={field.key} name={label} offered={offeredFor(field)} selected={selectedFor(field)} onSelect={choice => change([field], choice)} />
      </Row>
    )
  }

  const groups = groupFeatures(features.filter(({ id }) => id in fieldOf || builtIn.includes(id)))
  return (
    <>
      <div aria-hidden="true" className={columns + 'sticky top-0 z-[1] -mx-2 hidden bg-charcoal px-2 pb-1 text-center text-xs text-muted lg:grid'}>
        <span />
        <span>Image default</span>
        {choices.map(({ value, label }) => <span key={value}>{label}</span>)}
      </div>
      <div>
        {groups.filter(({ collapsible }) => !collapsible).flatMap(group => group.features).map(feature => row(feature, false))}
        {groups.filter(({ collapsible }) => collapsible).map(({ title, features }) => {
          const tools = features.map(({ id }) => fieldOf[id]).filter(Boolean)
          const selected = new Set(tools.map(selectedFor))
          return (
            <Group key={title} id={`group-${title}`} title={title} tools={tools} names={features.map(({ name }) => name)}
              offered={choices.map(({ value }) => value).filter(value => tools.every(field => offeredFor(field).includes(value)))}
              selected={selected.size === 1 ? [...selected][0] : ''} onSelect={choice => change(tools, choice)}>
              {features.map(feature => row(feature, true))}
            </Group>
          )
        })}
      </div>
      <p className="mt-3 text-[13px] text-muted">
        Users choose adds a question to the launch form. Each session downloads the tools that are not in the image, so the server needs internet access.
      </p>
    </>
  )
}
