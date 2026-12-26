import Head from 'next/head'
import Link from 'next/link'
import { useEffect, useState } from 'react'
import features from '../../features.json'
import { focusRing } from '../../components/Tabs'
import { groupFeatures } from '../../lib/features'

export async function getStaticPaths() {
  return { paths: [null, ...features.map(({ id }) => [id])].map(feature => ({ params: { feature } })), fallback: false }
}

export async function getStaticProps({ params }) {
  const groups = groupFeatures(features).map(({ title, features }) => ({
    title, features: features.map(({ id, name, description, builtIn, pick }) => ({ id, name, description, where: summary(builtIn, pick) }))
  }))
  return { props: { groups, feature: features.find(({ id }) => id === params.feature?.[0]) ?? null } }
}

const desktops = count => count === 1 ? '1 desktop' : `${count} desktops`
function summary(builtIn, pick) {
  const parts = [builtIn.length && `Built into ${desktops(builtIn.length)}`, pick.length && `${builtIn.length ? 'can' : 'Can'} be added in ${desktops(pick.length)}`]
  return parts.filter(Boolean).join(', ') || 'In no published desktop yet'
}

const matches = ({ name, description }, words) => words.every(word => `${name} ${description}`.toLowerCase().includes(word))

function List({ groups, searchText }) {
  const words = searchText.toLowerCase().split(/\s+/).filter(Boolean)
  const found = groups.flatMap(({ title, features }) => features.map(feature => ({ ...feature, group: title }))).filter(feature => matches(feature, words))
  return (
    <>
      <h1 className="text-2xl font-semibold">Features</h1>
      <p className="mb-4 mt-1 max-w-4xl text-sm text-muted">
        What the CodeUP desktops offer on top of the desktop itself. Some features come with the image, and others join when you start a session.
      </p>
      {!found.length && <p>No feature matches your search.</p>}
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {found.map(({ id, name, group, description, where }) => (
          <li key={id}>
            <Link href={`/features/${id}/`} className={focusRing + 'flex h-full flex-col rounded-lg border border-line bg-charcoal px-4 py-3 outline-offset-2 transition-colors hover:border-teal-600'}>
              <span className="flex items-baseline justify-between gap-2">
                <span className="font-semibold text-slate-100">{name}</span>
                <span className="text-xs text-muted">{group}</span>
              </span>
              <span className="mb-2 mt-0.5 text-[13px] leading-5 text-slate-300">{description}</span>
              <span className="mt-auto text-xs text-muted">{where}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}

function Workspaces({ title, names }) {
  if (!names.length) return null
  return (
    <div>
      <dt className="font-semibold text-slate-100">{title}</dt>
      <dd className="mt-1 flex flex-wrap gap-x-3 gap-y-1">
        {names.map(name => <Link key={name} href={`/new/${encodeURIComponent(btoa(name))}/`} className={focusRing + 'text-teal-300 underline underline-offset-2'}>{name}</Link>)}
      </dd>
    </div>
  )
}

function Detail({ groups, feature }) {
  const { id, name, description, version, builtIn, pick, guide } = feature
  return (
    <div className="lg:grid lg:grid-cols-[200px_minmax(0,1fr)] lg:gap-8">
      <nav aria-label="Features" className="text-sm">
        <Link href="/features/" className={focusRing + 'inline-block py-1 text-teal-300 underline underline-offset-2'}>All features</Link>
        <div className="hidden lg:block">
          {groups.map(({ title, features }) => (
            <div key={title} className="mt-3">
              <div className="text-xs font-semibold text-muted">{title}</div>
              {features.map(item => (
                <Link key={item.id} href={`/features/${item.id}/`} aria-current={item.id === id ? 'page' : undefined}
                  className={focusRing + '-mx-2 block rounded px-2 py-1 -outline-offset-2 hover:bg-raised ' + (item.id === id ? 'bg-raised font-semibold text-white' : 'text-slate-300')}>{item.name}</Link>
              ))}
            </div>
          ))}
        </div>
      </nav>
      <article className="mt-3 min-w-0 rounded-xl border border-line bg-charcoal p-4 sm:p-6 lg:mt-0">
        <h1 className="text-2xl font-semibold">{name}</h1>
        <p className="mt-1 text-muted">{description}</p>
        <div className="mt-5 gap-8 xl:grid xl:grid-cols-[minmax(0,1fr)_260px] xl:items-start">
          <dl className="mb-6 flex flex-col gap-3 rounded-lg border border-line bg-page px-4 py-3 text-[13px] xl:order-last xl:mb-0">
            {version && <div><dt className="inline font-semibold text-slate-100">Version</dt> <dd className="inline">{version}</dd></div>}
            <Workspaces title="Built into" names={builtIn} />
            <Workspaces title="Can be added to a session of" names={pick} />
            {!builtIn.length && !pick.length && <div>In no published desktop yet.</div>}
          </dl>
          <div className="guide min-w-0 max-w-[80ch] text-[15px]" dangerouslySetInnerHTML={{ __html: guide }} />
        </div>
      </article>
    </div>
  )
}

export default function Features({ groups, feature, searchText = '' }) {
  // Opening a result leaves the search. Typing something else starts a new one.
  const [searched, setSearched] = useState(searchText)
  useEffect(() => setSearched(searchText), [feature])

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-5">
      <Head>
        <title>{`${feature ? feature.name : 'Features'} · ${process.env.name} Workspace Registry`}</title>
        <meta name="description" content={feature ? feature.description : process.env.description} />
        <link rel="icon" href={process.env.icon} />
      </Head>
      {feature && (!searchText || searchText === searched) ? <Detail groups={groups} feature={feature} /> : <List groups={groups} searchText={searchText} />}
    </div>
  )
}
