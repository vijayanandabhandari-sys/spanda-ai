import { useEffect, useState } from 'react'
import { useLang } from '../i18n'

export function useMeta() {
  const [m, set] = useState(useMeta.cache)
  useEffect(() => { if (!m) fetch('/api/meta').then((r) => r.json()).then((d) => set((useMeta.cache = d))).catch(() => {}) }, [m])
  return m
}
export function useCat() {
  const m = useMeta(); const { pick } = useLang()
  return (id) => pick(m?.categories.find((c) => c.id === id)) || ''
}

const TONE = { draft: 'bg-line/60 text-ink', awaiting_confirmation: 'bg-marigold-soft text-ink', submitted: 'bg-peacock-soft text-peacock', acknowledged: 'bg-peacock-soft text-peacock', in_progress: 'bg-peacock-soft text-peacock', resolved: 'bg-leaf-soft text-leaf', rejected: 'bg-kumkum-soft text-kumkum', needs_attention: 'bg-kumkum-soft text-kumkum' }
export const Status = ({ s }) => { const { t } = useLang(); return <span className={`tag ${TONE[s]}`}>{t(s)}</span> }
export const DemoTag = () => { const { lang } = useLang(); return <span className="tag bg-marigold text-ink">{lang === 'hi' ? 'डेमो' : 'Simulated'}</span> }

export const Problem = ({ children, action }) => <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-kumkum-soft px-4 py-3 text-kumkum"><span>{children}</span>{action}</div>
export const Loading = () => { const { t } = useLang(); return <p role="status" className="py-10 text-mute">{t('loading')}…</p> }
export function DemoStrip() { const { t } = useLang(); return <p className="bg-marigold px-4 py-2 text-center text-[15px] font-semibold text-ink">{t('demo_banner')}</p> }

export function useLoad(fn, deps) {
  const [s, set] = useState({ loading: true })
  const [n, again] = useState(0)
  useEffect(() => {
    let live = true
    set((o) => ({ ...o, loading: true, error: null }))
    fn().then((data) => live && set({ data }), (error) => live && set({ error }))
    return () => { live = false }
  }, [...deps, n]) // eslint-disable-line
  return { ...s, reload: () => again((x) => x + 1), set: (data) => set({ data }) }
}
