import { useCallback, useState } from 'react'
import { get, post } from '../api'
import { useLang } from '../i18n'
import { DemoTag, Loading, Problem, Status, useCat, useLoad, useMeta } from '../ui/kit'
import { CellMap } from '../ui/Maps'
import { SignIn } from './Account'

const S = {
  title: ['Complaints dashboard', 'शिकायत डैशबोर्ड'], real: ['Real reports', 'असली रिपोर्ट'], sim: ['Simulated data', 'डेमो डेटा'],
  note_real: ['Reports made by citizens through SPANDA. These are not government records.', 'SPANDA से नागरिकों की रिपोर्टें। ये सरकारी रिकॉर्ड नहीं हैं।'], note_sim: ['Generated for demonstration. No citizen or office is behind these numbers.', 'डेमो के लिए बनाया गया। इन संख्याओं के पीछे कोई नागरिक या दफ़्तर नहीं है।'],
  total: ['reports', 'रिपोर्ट'], reg: ['have an official number', 'के पास सरकारी संख्या है'], reg_sim: ['have a demo number', 'के पास डेमो संख्या है'], res: ['resolved', 'हल हुईं'], med: ['days, typical time to resolve', 'दिन, हल होने का सामान्य समय'],
  by_cat: ['By issue', 'समस्या के अनुसार'], by_status: ['By status', 'स्थिति के अनुसार'], by_dep: ['By department', 'विभाग के अनुसार'], by_loc: ['Busiest localities', 'सबसे ज़्यादा रिपोर्ट वाले इलाके'], where: ['Where reports come from', 'रिपोर्ट कहाँ से आती हैं'], all: ['All reports', 'सभी रिपोर्ट'],
  any: ['Any status', 'कोई भी स्थिति'], basis: ['What is this update based on?', 'यह बदलाव किस आधार पर है?'], none: ['No reports match.', 'कोई रिपोर्ट नहीं मिली।'], more: ['Next 25', 'अगली 25'], prev: ['Previous 25', 'पिछली 25'], update: ['Update', 'बदलें'], issue: ['Issue', 'समस्या'], status: ['Status', 'स्थिति'], ref: ['Reference', 'संदर्भ'],
}

export default function Staff() {
  const { lang, t, err } = useLang(), s = (k) => S[k][lang === 'hi' ? 1 : 0]
  const cat = useCat(), meta = useMeta()
  const [demo, setDemo] = useState(false)
  const o = useLoad(() => get(`/admin/overview?demo=${demo}`), [demo])
  const reg = useLoad(() => get('/registry'), [])
  const label = useCallback((c) => t('n_reports', { n: c.count }), [t])
  if (o.error?.code === 'staff_only') return <main className="mx-auto w-full max-w-xl flex-1 px-4 py-6"><h1 className="text-[28px]">{s('title')}</h1><p className="mt-1 mb-5 text-mute">{err(o.error)}</p><SignIn only onDone={o.reload} /></main>
  const d = o.data
  const dep = (id) => { const a = reg.data?.find((x) => x.id === id); return a ? a[`name_${lang}`] : id }
  return (
    <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-4"><h1 className="text-[28px]">{s('title')}</h1>
        <div className="flex rounded-lg border border-peacock" role="group">{[[false, 'real'], [true, 'sim']].map(([v, k]) => <button key={k} aria-pressed={demo === v} onClick={() => setDemo(v)} className={`min-h-11 px-4 font-semibold first:rounded-l-[7px] last:rounded-r-[7px] ${v ? 'aria-pressed:bg-marigold' : 'aria-pressed:bg-peacock aria-pressed:text-white'}`}>{s(k)}</button>)}</div></div>
      <p className={`mt-3 px-4 py-2.5 ${demo ? 'bg-marigold font-semibold' : 'bg-peacock-soft'}`}>{s(demo ? 'note_sim' : 'note_real')}</p>
      {o.error ? <div className="mt-4"><Problem action={<button className="btn-text text-kumkum" onClick={o.reload}>{t('retry')}</button>}>{err(o.error)}</Problem></div> : !d || !meta ? <Loading /> : <>
        <p className="mt-6 flex flex-wrap gap-x-10 gap-y-3 text-mute">{[[d.total, 'total'], [d.registered, demo ? 'reg_sim' : 'reg'], [d.resolved_count, 'res'], d.median_resolution_days != null && [d.median_resolution_days, 'med']].filter(Boolean).map(([n, k]) => <span key={k}><b className="mr-1.5 text-[30px] font-bold text-ink tabular-nums">{n}</b>{s(k)}</span>)}</p>
        <div className="mt-6 grid gap-x-10 gap-y-8 lg:grid-cols-2">
          <Bars title={s('by_cat')} rows={Object.entries(d.by_category).map(([k, n]) => [cat(k), n])} />
          <Bars title={s('by_status')} rows={Object.entries(d.by_status).map(([k, n]) => [t(k), n])} />
          <Bars title={s('by_dep')} rows={Object.entries(d.by_authority).map(([k, n]) => [dep(k), n])} />
          <Bars title={s('by_loc')} rows={d.localities} />
        </div>
        <h2 className="mt-10 mb-3 text-[21px]">{s('where')}</h2>
        <CellMap center={meta.city.center} cells={d.cells} grid={d.grid} label={label} className="h-96" />
        <Table demo={demo} s={s} cat={cat} meta={meta} onChanged={o.reload} />
      </>}
    </main>
  )
}

function Bars({ title, rows }) {
  const sorted = [...rows].sort((a, b) => b[1] - a[1]), top = Math.max(1, ...sorted.map((r) => r[1]))
  return <section><h2 className="mb-2 text-[21px]">{title}</h2>{sorted.length ? <table className="w-full"><tbody>{sorted.map(([k, n]) => <tr key={k}><th scope="row" className="w-[42%] py-1 pr-3 text-left align-middle leading-tight font-normal">{k}</th><td className="align-middle"><span className="flex items-center gap-2"><span className="h-4 rounded-r bg-peacock-mid" style={{ width: `${(n / top) * 82}%` }} /><span className="tabular-nums">{n}</span></span></td></tr>)}</tbody></table> : <p className="text-mute">0</p>}</section>
}

function Table({ demo, s, cat, meta, onChanged }) {
  const { t, pick, err, date } = useLang()
  const [f, setF] = useState({ category: '', status: '', offset: 0 }), [open, setOpen] = useState(null), [form, setForm] = useState({ status: 'in_progress', note: '' }), [bad, setBad] = useState(null)
  const q = `/admin/issues?demo=${demo}&offset=${f.offset}${f.category && `&category=${f.category}`}${f.status && `&status=${f.status}`}`
  const { data, error, reload } = useLoad(() => get(q), [q])
  const save = (e) => { e.preventDefault(); post(`/admin/issues/${open}/status`, form).then(() => { setOpen(null); setBad(null); setForm({ status: 'in_progress', note: '' }); reload(); onChanged() }, setBad) }
  const STATUSES = ['submitted', 'acknowledged', 'in_progress', 'resolved', 'rejected', 'needs_attention', 'awaiting_confirmation']
  return <section className="mt-10"><h2 className="mb-3 text-[21px]">{s('all')}</h2>
    <div className="mb-3 flex flex-wrap gap-2"><select className="field w-auto" aria-label={t('all_issues')} value={f.category} onChange={(e) => setF({ ...f, category: e.target.value, offset: 0 })}><option value="">{t('all_issues')}</option>{meta.categories.map((c) => <option key={c.id} value={c.id}>{pick(c)}</option>)}</select>
      <select className="field w-auto" aria-label={s('any')} value={f.status} onChange={(e) => setF({ ...f, status: e.target.value, offset: 0 })}><option value="">{s('any')}</option>{STATUSES.map((x) => <option key={x} value={x}>{t(x)}</option>)}</select></div>
    {error ? <Problem>{err(error)}</Problem> : !data ? <Loading /> : !data.issues.length ? <p className="text-mute">{s('none')}</p> : <>
      <ul className="divide-y divide-line border-y border-line bg-white">{data.issues.map((i) => <li key={i.id} className="px-4 py-3">
        <div className="grid items-center gap-x-4 gap-y-1 md:grid-cols-[1.4fr_1.6fr_1.2fr_auto]">
          <span><b className="font-semibold">{cat(i.category)}</b><span className="block text-[15px] text-mute">{pick(i, 'locality')}, {date(i.created_at)}</span></span>
          <span>{pick(i.authority)}</span>
          <span className="flex flex-wrap items-center gap-2"><Status s={i.status} />{i.is_demo && <DemoTag />}{i.submission?.reference && <span className="w-full text-[15px] text-mute">{i.submission.reference}</span>}</span>
          <button className="btn-text justify-self-start" disabled={i.status === 'awaiting_confirmation'} onClick={() => { setOpen(open === i.id ? null : i.id); setBad(null) }}>{i.status !== 'awaiting_confirmation' && s('update')}</button></div>
        {open === i.id && <form onSubmit={save} className="mt-3 flex flex-wrap gap-2"><select className="field w-auto" aria-label={s('status')} value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>{STATUSES.slice(1, 6).map((x) => <option key={x} value={x}>{t(x)}</option>)}</select><input className="field min-w-48 flex-1" required minLength={5} maxLength={500} aria-label={s('basis')} placeholder={s('basis')} value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} /><button className="btn-main">{t('save')}</button>{bad && <div className="w-full"><Problem>{err(bad)}</Problem></div>}</form>}
      </li>)}</ul>
      <div className="mt-3 flex items-center gap-3"><span className="text-mute tabular-nums">{f.offset + 1}–{f.offset + data.issues.length} / {data.total}</span>{f.offset > 0 && <button className="btn-text" onClick={() => setF({ ...f, offset: f.offset - 25 })}>{s('prev')}</button>}{f.offset + 25 < data.total && <button className="btn-text" onClick={() => setF({ ...f, offset: f.offset + 25 })}>{s('more')}</button>}</div></>}
  </section>
}
