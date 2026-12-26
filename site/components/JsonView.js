import { useEffect, useRef, useState } from 'react'
import { jsonLines } from '../lib/json-lines'
import { focusRing } from './Tabs'

const colours = { key: 'text-[#7ddccf]', string: 'text-[#f0c987]', number: 'text-[#c4b1ff]', constant: 'text-[#ff9e8f]', mark: 'text-[#93a5ab]' }

// Shows JSON with colours, folds the long parts and marks what differs from "before". "note" says what it is for.
export default function JsonView({ value, before, note, labelledBy }) {
  const [toggled, setToggled] = useState(new Set())
  const box = useRef(null)
  const shown = useRef(value)
  const lines = jsonLines(value, before, toggled)
  const folded = lines.some(line => line.folded)

  const toggle = path => {
    const next = new Set(toggled)
    if (!next.delete(path)) next.add(path)
    setToggled(next)
  }
  const unfoldAll = () => {
    const next = new Set(toggled)
    // Unfolding one part can show others that are folded.
    for (let rest; (rest = jsonLines(value, before, next).filter(line => line.folded)).length;) {
      for (const { path } of rest) if (!next.delete(path)) next.add(path)
    }
    setToggled(next)
  }

  // Bring the line of the last change into view, without moving the page.
  useEffect(() => {
    const index = jsonLines(value, shown.current, toggled).findIndex(line => line.changed)
    shown.current = value
    const row = box.current.children[index]
    if (!row) return
    const top = row.offsetTop - box.current.offsetTop
    const { scrollTop, clientHeight } = box.current
    if (top < scrollTop || top > scrollTop + clientHeight - 40) box.current.scrollTop = top - clientHeight / 3
  }, [JSON.stringify(value)])

  return (
    <>
      <div className="flex min-h-[36px] shrink-0 items-center gap-3 border-b border-line px-3.5 py-1 text-[13px] text-muted">
        <span className="grow">{note}</span>
        {(folded || toggled.size > 0) && (
          <button type="button" onClick={() => folded ? unfoldAll() : setToggled(new Set())} className={focusRing + 'shrink-0 py-1 underline underline-offset-4 hover:text-white'}>
            {folded ? 'Unfold all' : 'Fold'}
          </button>
        )}
      </div>
      <div ref={box} role="tabpanel" aria-labelledby={labelledBy} tabIndex={0}
        className={focusRing + 'max-h-[62vh] min-h-0 grow overflow-auto bg-page pb-4 pt-2.5 font-mono text-[12.5px] leading-[19px] -outline-offset-2 lg:max-h-none'}>
        {lines.map(({ path, depth, folded, changed, parts }) => (
          <div key={path + depth} style={{ paddingLeft: `calc(28px + ${2 * depth + 2}ch)`, textIndent: '-2ch' }}
            className={'relative whitespace-pre-wrap pr-3.5 [overflow-wrap:anywhere] ' + (changed ? 'bg-teal-300/10 shadow-[inset_3px_0_#5eead4]' : '')}>
            {folded !== undefined && (
              <button type="button" aria-expanded={!folded} aria-label={path.split('/').pop()} onClick={() => toggle(path)}
                className={focusRing + 'absolute left-1 top-0 flex h-[19px] w-[22px] items-center justify-center text-muted -outline-offset-2 hover:text-white'}>
                <span aria-hidden="true" className={'h-1.5 w-1.5 border-b-2 border-r-2 border-current ' + (folded ? '-rotate-45' : 'rotate-45')} />
              </button>
            )}
            {parts.map(([text, kind], index) => <span key={index} className={colours[kind]}>{text}</span>)}
          </div>
        ))}
      </div>
    </>
  )
}
