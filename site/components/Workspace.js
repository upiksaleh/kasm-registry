import Link from 'next/link'
import { useRouter } from 'next/router'
import icons from '../../public/icons/index.json'

export default function Workspace({ workspace }) {
  const { basePath } = useRouter()
  const { friendly_name, image_src, categories } = workspace
  const { feature, separateBadge } = icons[image_src] || {}

  return (
    <Link href={`/new/${encodeURIComponent(btoa(friendly_name))}/`}
      className="flex w-[264px] min-h-[88px] items-center gap-3 rounded bg-slate-100/90 px-4 py-3 shadow transition-all hover:shadow-xl hover:bg-gradient-to-r hover:from-charcoal hover:to-brand hover:text-white">
      <img alt="" className="w-11 h-11 object-contain shrink-0" src={`${basePath}/icons/${image_src}`} />
      <span>
        <span className="block text-base leading-5">{friendly_name}</span>
        <span className="mt-1 flex items-center gap-1.5 text-xs">
          {feature && <img src={`${basePath}/icons/features/${feature}.png`} alt="" className="w-4 h-4 object-contain" />}
          <span className="opacity-70">{categories?.[0] || 'Unknown'}</span>
        </span>
      </span>
      {separateBadge && <img alt="" className="w-4 h-4 ml-auto" src={`${basePath}/icon.svg`} />}
    </Link>
  )
}
