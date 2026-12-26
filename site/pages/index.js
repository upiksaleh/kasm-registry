import { useState, useEffect, useMemo } from 'react'
import Head from 'next/head'
import Workspace from '../components/Workspace'
import { listVersions, majorMinor } from '../lib/versions'
import styles from '../styles/Home.module.css'

export default function Home({ searchText }) {
  const [workspaces, setWorkspaces] = useState(null)
  const [versions, setVersions] = useState(null)
  const [version, setVersion] = useState(null)

  useEffect(() => {
    let currentVersion = localStorage.getItem("version") || null
    fetch('list.json')
      .then((res) => res.json())
      .then((workspaces) => {
        const sorted = listVersions(workspaces.workspaces)

        setVersions(sorted)
        if (sorted.length && !sorted.includes(currentVersion)) {
          currentVersion = sorted[0]
          localStorage.setItem("version", currentVersion);
        }
        setVersion(currentVersion)
        setWorkspaces(workspaces)
      })
  }, [])

  const updateVersion = (version) => {
    localStorage.setItem("version", version);
    setVersion(version)
  }

  const filteredWorkspaces = useMemo(() => {
    if (!workspaces?.workspaces || !version) return [];

    const cleanSearchTerm = searchText?.toLowerCase().trim();

    return workspaces.workspaces.filter((workspace) => {
      // Filter by version compatibility
      const isCompatible = workspace.compatibility?.some(
        (el) => majorMinor(el.version) === version
      );

      if (!isCompatible) return false;
      if (!cleanSearchTerm) return true;

      // Filter by search term
      const workspaceName = (workspace.name || workspace.friendly_name).toLowerCase();
      const matchesName = workspaceName.includes(cleanSearchTerm);
      const matchesCategory = workspace.categories?.some(
        (category) => category.toLowerCase().includes(cleanSearchTerm)
      );

      return matchesName || matchesCategory;
    });
  }, [workspaces, version, searchText]);

  return (
    <div className="">
      <Head>
        <title>{process.env.name} Workspace Registry</title>
        <meta name="description" content={process.env.description} />
        <link rel="icon" href={process.env.icon} />
      </Head>


      <main className="p-8 py-10 xl:px-20">
        <h1 className='flex flex-wrap-reverse uppercase tracking-widest justify-center mb-10 gap-5'>
        <span className='flex items-center text-lg bg-charcoal rounded overflow-hidden shadow'>
            <span className='flex px-3 text-xs opacity-100'>Workspaces</span>
            <span className='text-white p-3 py-1 flex bg-brand'>{workspaces && workspaces.workspacecount}</span>
          </span>
          <span className='flex items-center text-lg bg-charcoal rounded overflow-hidden shadow'>
            <span className='flex px-3 text-xs opacity-100'>Kasm Version</span>
            <span className='text-white gap-3 p-3 py-1 flex items-center bg-brand'>{versions && versions.map((v) => (
              <button type="button" aria-pressed={v === version} className={'cursor-pointer ' + (v === version ? 'text-white' : 'text-white/90 text-xs')} key={v} onClick={() => updateVersion(v)}>{v}</button>
            ))}</span>
          </span>
        </h1>
        <div className="mx-auto grid max-w-[1200px] grid-cols-[repeat(auto-fill,minmax(min(100%,264px),1fr))] gap-4">
          {filteredWorkspaces.length > 0 ? (
            filteredWorkspaces.map((workspace) => (
              <Workspace key={workspace.sha + version} workspace={workspace} version={version} />
            ))
          ) : (
            <p className="col-span-full text-center">No workspaces found{searchText && ` matching "${searchText}"`}</p>
          )}
        </div>

        <div className={styles.grid}></div>
      </main>
    </div >
  )
}
