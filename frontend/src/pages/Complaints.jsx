import { Link } from 'react-router-dom'
import { get } from '../api'
import { useLang } from '../i18n'
import { DemoTag, Loading, Problem, Status, useCat, useLoad } from '../ui/kit'

export default function Complaints() {
  const { t, pick, err, date } = useLang(), cat = useCat()
  const { data, error, loading, reload } = useLoad(() => get('/issues'), [])
  return (
    <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-6">
      <h1 className="mb-4 text-[28px]">{t('mine')}</h1>
      {error ? <Problem action={<button className="btn-text text-kumkum" onClick={reload}>{t('retry')}</button>}>{err(error)}</Problem> : loading ? <Loading /> : !data.length ? (
        <div className="border-l-4 border-marigold bg-white p-5"><h2 className="text-[20px]">{t('none_yet')}</h2><p className="mt-1 mb-4 text-mute">{t('none_yet_x')}</p><Link className="btn-main" to="/">{t('report')}</Link></div>
      ) : (
        <ul className="divide-y divide-line border-y border-line bg-white">
          {data.map((i) => (
            <li key={i.id}><Link className="flex gap-4 p-4 hover:bg-peacock-soft" to={i.submission && i.submission.state !== 'ready' ? `/complaints/${i.id}` : `/report/${i.id}`}>
              {i.photo ? <img src={`/api/evidence/${i.photo}`} alt="" loading="lazy" className="size-18 shrink-0 rounded object-cover" /> : <span className="size-18 shrink-0 rounded bg-peacock-soft" />}
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center gap-2"><Status s={i.status} />{i.is_demo && <DemoTag />}</span>
                <span className="mt-1 block text-[18px] font-semibold">{cat(i.category) || t('draft')}</span>
                <span className="block text-mute">{[pick(i, 'locality'), i.authority && pick(i.authority)].filter(Boolean).join(', ')}</span>
                <span className="block text-[15px] text-mute">{i.submission?.reference ? `${t(i.is_demo ? 'demo_ref' : 'ref_no')}: ${i.submission.reference}` : i.submission?.state === 'manual_action_required' && i.status !== 'submitted' ? t('st_manual') : `${t('reported')} ${date(i.created_at)}`}</span>
              </span></Link></li>
          ))}
        </ul>
      )}
    </main>
  )
}
