export const focusRing = 'outline-teal-300 focus-visible:outline focus-visible:outline-2 '

// "tabs" holds { id, label, bad, className }. The panel names the tab through its id.
export default function Tabs({ label, name, tabs, selected, onSelect }) {
  const move = (event) => {
    const shown = [...event.currentTarget.children].filter(tab => tab.offsetParent)
    const index = shown.indexOf(document.activeElement)
    const next = { ArrowRight: shown[index + 1] || shown[0], ArrowLeft: shown.at(index - 1), Home: shown[0], End: shown.at(-1) }[event.key]
    if (!next) return
    event.preventDefault()
    next.focus()
    next.click()
  }
  return (
    <div role="tablist" aria-label={label} onKeyDown={move} className="flex shrink-0 gap-1 overflow-x-auto border-b border-line px-1.5 sm:px-3">
      {tabs.map(({ id, label, bad, className = '' }) => (
        <button key={id} type="button" role="tab" id={`${name}-${id}`} aria-selected={id === selected} tabIndex={id === selected ? 0 : -1} onClick={() => onSelect(id)}
          className={focusRing + className + ' flex h-11 shrink-0 items-center whitespace-nowrap border-b-[3px] px-2.5 font-medium -outline-offset-2 '
            + (id === selected ? 'border-teal-300 text-white' : 'border-transparent text-muted hover:text-slate-200')}>
          {label}
          {bad && <span className="ml-1.5 h-2 w-2 rounded-full bg-red-300"><span className="sr-only">Has an error</span></span>}
        </button>
      ))}
    </div>
  )
}
