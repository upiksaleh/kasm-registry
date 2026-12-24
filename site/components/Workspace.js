import Link from 'next/link'
import { useRouter } from 'next/router'

export default function Workspace({ workspace }) {
  const { basePath } = useRouter()
  const { friendly_name, image_src, categories } = workspace

  return (
    <Link href={`/new/${encodeURIComponent(btoa(friendly_name))}/`}
      className="flex w-[245px] min-h-[88px] items-center rounded bg-slate-100/90 p-2 shadow transition-all hover:shadow-xl hover:bg-gradient-to-r hover:from-charcoal hover:to-brand hover:text-white">
      <img alt="" className="mx-4 w-[50px] max-h-[66px] shrink-0 object-contain" src={`${basePath}/icons/${image_src}`} />
      <span className="min-w-0">
        <span className="block break-words text-base [text-wrap:balance]">{friendly_name}</span>
        <span className="block text-xs opacity-80">{categories?.[0] || 'Unknown'}</span>
      </span>
    </Link>
  )
}
