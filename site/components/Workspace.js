import { useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import Link from 'next/link'
import { useRouter } from 'next/router'
import builtOn from '../built-on.json'
import { majorMinor } from '../lib/versions'

const side = 'absolute inset-0 transition-transform duration-300 motion-reduce:transition-none '
const focusRing = 'outline-teal-300 focus-visible:outline focus-visible:outline-2 '

export default function Workspace({ workspace, version }) {
  const { basePath } = useRouter()
  const { friendly_name, image_src, categories, architecture, description, compatibility } = workspace
  const { image, available_tags, uncompressed_size_mb } = compatibility.find(entry => majorMinor(entry.version) === version)
  const defaultChannel = image.slice(image.lastIndexOf(':') + 1)
  const channels = available_tags || [defaultChannel]

  const [open, setOpen] = useState(false)
  const [channel, setChannel] = useState(channels.includes(defaultChannel) ? defaultChannel : channels[0])
  const front = useRef(null)
  const close = useRef(null)

  // The side out of view is inert, so focus has to move to the other one.
  const turn = (next) => {
    flushSync(() => setOpen(next))
    const target = next ? close : front
    target.current.focus({ preventScroll: true })
  }

  return (
    <article
      aria-label={friendly_name}
      onKeyDown={(event) => { if (open && event.key === 'Escape') turn(false) }}
      className="relative h-48 overflow-clip rounded-lg border border-line bg-charcoal shadow-lg transition-colors hover:border-teal-600">
      <button type="button" ref={front} aria-expanded={open} inert={open ? '' : undefined} onClick={() => turn(true)}
        className={side + focusRing + 'group grid h-full w-full grid-cols-[104px_1fr] grid-rows-[1fr_36px] rounded-lg text-left -outline-offset-2 ' + (open ? '-translate-y-full' : '')}>
        <span className="flex items-center justify-center">
          <img alt="" className="h-[76px] w-[76px] object-contain transition-transform duration-300 group-hover:scale-[1.4] group-focus-visible:scale-[1.4] motion-reduce:transition-none" src={`${basePath}/icons/${image_src}`} />
        </span>
        <span className="relative min-w-0 self-center pl-2 pr-3 pt-4">
          <span className="block break-words font-semibold leading-snug text-slate-100">{friendly_name}</span>
          <span className="block break-words text-[13px] leading-5 text-muted">{builtOn[friendly_name]}</span>
          <span className="block text-[13px] leading-5 text-muted">{architecture?.join(', ')}</span>
        </span>
        <span className="relative col-span-2 flex items-center justify-center bg-raised/90 text-[13px] text-muted">{categories?.join(' · ') || 'Unknown'}</span>
        <span className="absolute right-0 top-0 rounded-bl-lg bg-raised px-2.5 py-0.5 text-xs text-muted">{(uncompressed_size_mb / 1000).toFixed(1)} GB</span>
      </button>

      <div inert={open ? undefined : ''} className={side + 'flex flex-col gap-1 px-2.5 pb-3 pt-2 ' + (open ? '' : 'translate-y-full')}>
        <h2 className="break-words pr-7 text-[15px] font-semibold leading-6 text-slate-100">{friendly_name}</h2>
        <button type="button" ref={close} aria-label="Close" onClick={() => turn(false)}
          className={focusRing + 'absolute right-0 top-0 flex h-9 w-9 items-center justify-center rounded text-xl leading-none text-muted -outline-offset-2 hover:text-white'}>×</button>
        <p className="min-h-0 grow overflow-y-auto text-xs leading-[1.4] text-slate-300">{description}</p>
        <div className="flex gap-1.5">
          {/* The native arrow is wide enough to cut off "-rolling-weekly" on the narrowest card. */}
          <span className="relative min-w-0 grow">
            <select aria-label="Channel" value={channel} onChange={(event) => setChannel(event.target.value)}
              className={focusRing + 'h-9 w-full appearance-none rounded border border-line bg-page pl-1.5 pr-4 text-xs text-slate-200'}>
              {channels.map((tag) => <option key={tag}>{tag}</option>)}
            </select>
            <span aria-hidden="true" className="pointer-events-none absolute inset-y-0 right-1 flex items-center text-[10px] text-muted">▾</span>
          </span>
          <Link href={`/new/${encodeURIComponent(btoa(friendly_name))}/${channel === defaultChannel ? '' : `?channel=${channel}`}`}
            className={focusRing + 'flex h-9 items-center rounded bg-brand px-2.5 text-[13px] font-semibold text-white outline-offset-2 hover:bg-teal-700'}>Configure</Link>
        </div>
      </div>
    </article>
  )
}
