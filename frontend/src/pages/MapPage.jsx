import { useCallback, useState } from 'react'
import { get } from '../api'
import { useLang } from '../i18n'
import { Loading, Problem, useCat, useLoad, useMeta } from '../ui/kit'
import { CellMap } from '../ui/Maps'

export default function MapPage() {
  const { t, pick, err } = useLang(), meta = useMeta(), cat = useCat()
  const [c, setC] = useState(''), [demo, setDemo] = useState(false)
  const { data, error } = useLoad(() => get(`/public/map?demo=${demo}${c && `&category=${c}`}`), [c, demo])
  const label = useCallback((x) => `${t('n_reports', { n: x.count })}: ${Object.entries(x.categories).map(([k, n]) => `${cat(k)} ${n}`).join(', ')}`, [t, cat]) // eslint-disable-line
  return (
    <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
      <h1 className="text-[28px]">{t('map_title')}</h1><p className="mt-1 mb-4 max-w-[60ch] text-mute">{t('map_x')}</p>
      <div className="mb-3 flex flex-wrap items-center gap-x-5 gap-y-2">
        <select className="field w-auto" aria-label={t('all_issues')} value={c} onChange={(e) => setC(e.target.value)}><option value="">{t('all_issues')}</option>{meta?.categories.map((x) => <option key={x.id} value={x.id}>{pick(x)}</option>)}</select>
        {meta?.demo_mode && <label className="flex min-h-11 items-center gap-2"><input type="checkbox" className="size-5 accent-peacock" checked={demo} onChange={(e) => setDemo(e.target.checked)} />{t('show_sim')}</label>}
      </div>
      {error && <Problem>{err(error)}</Problem>}
      {demo && <p className="mb-2 inline-block bg-marigold px-3 py-1 font-semibold">{t('sim_data')}</p>}
      {data && !data.cells.length && <p className="mb-2" role="status">{t('map_empty')}</p>}
      {meta ? <CellMap center={meta.city.center} cells={data?.cells || NONE} grid={data?.grid || 0.0045} label={label} /> : <Loading />}
    </main>
  )
}
const NONE = []
