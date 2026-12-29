import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Check, LocateFixed, MapPin } from 'lucide-react'
import { api, get, pending, post, shrink } from '../api'
import { useLang } from '../i18n'
import { DemoStrip, Loading, Problem, useCat, useMeta } from '../ui/kit'
import { PinMap } from '../ui/Maps'
import VoiceField from '../ui/Voice'

const position = () => new Promise((ok, no) => {
  if (!navigator.geolocation) return no(new Error('none'))
  navigator.geolocation.getCurrentPosition((p) => ok({ lat: p.coords.latitude, lon: p.coords.longitude, accuracy_m: Math.round(p.coords.accuracy), source: 'gps' }), no, { enableHighAccuracy: true, timeout: 20000, maximumAge: 15000 })
})

function Step({ state, doing, title, children, onChange, last }) {
  const { t } = useLang()
  return (
    <li className="relative flex gap-4 pb-6">
      {!last && <span className={`absolute top-8 bottom-0 left-[13px] w-0.5 ${state === 'done' ? 'bg-peacock' : 'bg-line'}`} />}
      <span className={`relative mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full ${state === 'done' ? 'bg-peacock text-white' : state === 'wait' ? 'border-2 border-line bg-white' : 'bg-marigold'} ${state === 'busy' ? 'beat' : ''}`}>{state === 'done' && <Check size={17} strokeWidth={3} aria-hidden />}</span>
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-3">
          <h2 className={`pt-0.5 text-[18px] ${state === 'wait' ? 'font-normal text-mute' : ''}`} role={state === 'busy' ? 'status' : undefined}>{state === 'done' ? title : doing}{state === 'busy' && '…'}</h2>
          {onChange && state === 'done' && <button className="btn-text -my-2" onClick={onChange}>{t('change')}</button>}
        </div>
        {children && <div className="mt-1.5">{children}</div>}
      </div>
    </li>
  )
}

export default function Report() {
  const { t, lang, pick, err } = useLang()
  const { id } = useParams(), go = useNavigate(), meta = useMeta(), cat = useCat()
  const [issue, setIssue] = useState(null)
  const [busy, setBusy] = useState(null) // 1..4: the step whose request is actually in flight
  const [error, setError] = useState(null)
  const [ask, setAsk] = useState(null) // step reopened by the citizen
  const [origin, setOrigin] = useState(null)
  const [locMode, setLocMode] = useState(null) // null | wait | map
  const [locNote, setLocNote] = useState(null)
  const [draftPin, setDraftPin] = useState(null)
  const started = useRef(false), job = useRef(null), sure = useRef(false), previewUrl = useRef(null)

  async function run(step, fn) {
    setBusy(step); setError(null)
    try { return await fn() } catch (e) { setError({ e, step }); return null } finally { setBusy(null) }
  }
  async function create() {
    const j = job.current
    const made = await run(1, async () => {
      const f = new FormData()
      if (j.file) f.append('photo', j.origin === 'camera' ? await shrink(j.file) : j.file)
      if (j.text) f.append('text', j.text)
      if (j.demo) f.append('demo', 'true')
      return api('POST', '/issues', f)
    })
    if (!made) return
    setIssue(made)
    go(`/report/${made.id}`, { replace: true })
    if (j.place) place(made, { ...j.place, source: 'map' })
    else if (j.origin === 'camera') here(made) // the camera was just used, so the phone is where the problem is
  }
  useEffect(() => {
    if (started.current) return
    started.current = true
    const j = pending.current
    pending.current = null
    if (j) { job.current = j; setOrigin(j.origin); if (j.file) previewUrl.current = URL.createObjectURL(j.file); create() }
    else if (id) get(`/issues/${id}`).then((i) => (i.submission && i.submission.state !== 'ready' ? go(`/complaints/${id}`, { replace: true }) : (sure.current = Boolean(i.location), setIssue(i))), (e) => setError({ e, step: 0 }))
    else go('/', { replace: true })
  }, []) // eslint-disable-line

  async function place(i, p) {
    const r = await run(2, () => api('PUT', `/issues/${i.id}/location`, p))
    if (r) { setIssue(r); setLocMode(null); setAsk(null); setLocNote(null) } else { setDraftPin(p); setLocMode('map') }
  }
  async function here(i) {
    setLocMode('wait'); setLocNote(null); setError(null)
    try {
      const p = await position()
      if (p.accuracy_m > 100) { setDraftPin(p); setLocNote(t('loc_rough', { m: p.accuracy_m })); setLocMode('map') } else await place(i, p)
    } catch { setLocNote(t('loc_denied')); setLocMode('map') }
  }
  const edit = async (step, body) => { const r = await run(step, () => api('PATCH', `/issues/${issue.id}`, body)); if (r) { setIssue(r); setAsk(null) } return r }

  const a = issue?.analysis
  const catKnown = issue?.category && (issue.category_source === 'citizen' || sure.current || (a.certainty === 'clear' && !a.conflict))
  const catOk = catKnown && ask !== 1
  const locOk = issue?.location && ask !== 2
  const depOk = catOk && locOk && issue.routing && !issue.routing.needs_confirmation && ask !== 3
  const ready = depOk && issue.complaint

  useEffect(() => { // everything needed is known: prepare the complaint without another tap
    if (depOk && !issue.complaint && !busy && !(error?.step === 4)) run(4, () => post(`/issues/${issue.id}/prepare`)).then((r) => r && setIssue(r))
  }, [depOk, issue, busy, error]) // eslint-disable-line

  if (error?.step === 0) return <main className="mx-auto w-full max-w-xl flex-1 px-4 py-8"><Problem>{err(error.e)}</Problem></main>
  if (!issue && !job.current) return <main className="mx-auto w-full max-w-xl flex-1 px-4"><Loading /></main>

  const st = (n, ok, before) => (busy === n ? 'busy' : ok ? 'done' : before ? 'ask' : 'wait')
  const photo = issue?.photo ? `/api/evidence/${issue.photo}` : previewUrl.current
  const Fail = ({ n, again }) => error?.step === n && <Problem action={again && <button className="btn-text text-kumkum" onClick={again}>{t('retry')}</button>}>{err(error.e)}</Problem>
  const setCat = (c) => { sure.current = true; edit(1, { category: c }) }

  return (
    <>
      {issue?.is_demo && <DemoStrip />}
      <main className="mx-auto w-full max-w-xl flex-1 px-4 py-6">
        <h1 className="mb-4 text-[28px]">{t('your_report')}</h1>
        {photo && <img src={photo} alt="" className="mb-6 max-h-64 w-full rounded-lg object-cover" />}
        <ol>
          <Step state={st(1, catOk, true)} doing={t(issue && busy !== 1 ? 'd1' : 's1')} title={issue && cat(issue.category)} onChange={() => setAsk(1)}>
            <Fail n={1} again={!issue && create} />
            {catOk && busy !== 1 && <p className="text-mute">{t(issue.category_source === 'citizen' ? 'you_chose' : a.basis === 'text' ? 'ai_text' : 'ai_clear')}</p>}
            {issue && !catOk && busy !== 1 && <CategoryAsk issue={issue} cat={cat} cats={meta?.categories || []} all={ask === 1} onPick={setCat} />}
          </Step>

          <Step state={busy === 2 || locMode === 'wait' ? 'busy' : st(2, locOk, issue)} doing={t(issue && busy !== 2 && locMode !== 'wait' ? 'd2' : 's2')} last={false}
            title={issue?.location && [issue.location.road, pick(issue, 'locality')].filter(Boolean).join(', ')} onChange={() => { setAsk(2); setLocMode('map'); setDraftPin(issue.location) }}>
            {locMode === 'wait' && <p className="text-mute">{t('loc_wait')}</p>}
            {locOk && busy !== 2 && <WardPick issue={issue} onPick={(w) => edit(3, { ward_id: w })} />}
            {issue && !locOk && busy !== 2 && locMode !== 'wait' && (
              <div className="space-y-3">
                <Fail n={2} />
                {locNote && <p>{locNote}</p>}
                {locMode !== 'map' ? <>
                  <p className="font-semibold">{t('where')}</p>
                  {a.photo_location && <button className="choice" onClick={() => place(issue, { ...a.photo_location, source: 'photo' })}><MapPin size={20} aria-hidden />{t('use_photo_loc')}</button>}
                  <button className="choice" onClick={() => here(issue)}><LocateFixed size={20} aria-hidden />{t('use_here')}</button>
                  <button className="choice" onClick={() => setLocMode('map')}><MapPin size={20} aria-hidden />{t('pick_map')}</button>
                  <p className="text-[15px] text-mute">{t('loc_why')}</p>
                </> : <>
                  <p className="text-mute">{t('map_help')}</p>
                  {meta && <PinMap value={draftPin} center={meta.city.center} label={t('map_help')} onChange={(p) => { setDraftPin(p); setError(null) }} />}
                  <div className="flex flex-wrap gap-2">
                    <button className="btn-main" disabled={!draftPin} onClick={() => place(issue, { lat: draftPin.lat, lon: draftPin.lon, source: draftPin.source === 'gps' ? 'gps' : 'map', accuracy_m: draftPin.accuracy_m ?? null })}>{t('use_pin')}</button>
                    {issue.location ? <button className="btn-line" onClick={() => { setAsk(null); setLocMode(null); setError(null) }}>{t('cancel')}</button> : <button className="btn-line" onClick={() => here(issue)}><LocateFixed size={19} aria-hidden />{t('use_here')}</button>}
                  </div>
                </>}
              </div>
            )}
          </Step>

          <Step state={st(3, depOk, catOk && locOk)} doing={t(catOk && locOk && busy !== 3 ? 'd3' : 's3')} title={issue && pick(issue.authority)} onChange={() => setAsk(3)}>
            <Fail n={3} />
            {depOk && busy !== 3 && <p className="text-mute">{pick(issue.routing.candidates[0], 'reason')}</p>}
            {catOk && locOk && !depOk && busy !== 3 && issue.routing && <AuthorityAsk issue={issue} reopened={ask === 3} onAnswer={(ans) => edit(3, { answers: ans })} />}
          </Step>

          <Step last state={st(4, ready, depOk)} doing={t('s4')} title={t('d4')}>
            <Fail n={4} again={() => setError(null)} />
          </Step>
        </ol>
        {ready && !busy && <Review key={issue.updated_at + lang} issue={issue} setIssue={setIssue} edit={edit} />}
      </main>
    </>
  )
}

function CategoryAsk({ issue, cat, cats, all, onPick }) {
  const { t, pick } = useLang()
  const a = issue.analysis
  const [open, setOpen] = useState(all || !issue.category)
  const light = issue.category === 'streetlight' && a.basis === 'photo'
  const guesses = [...new Set([issue.category, a.conflict && a.photo_result.category, ...(light ? [] : a.alternatives)])].filter(Boolean).slice(0, 3)
  if (open) return <div className="space-y-2">{!issue.category && <p>{t(a.certainty === 'unavailable' ? 'no_model' : 'ask_unsure')}</p>}
    <div className="grid gap-2 sm:grid-cols-2">{cats.map((c) => <button key={c.id} className="choice" aria-pressed={c.id === issue.category} onClick={() => onPick(c.id)}>{pick(c)}</button>)}</div></div>
  return <div className="space-y-2"><p>{t(a.conflict ? 'ask_conflict' : light ? 'ask_light' : 'ask_possible')}</p>
    {guesses.map((g, i) => <button key={g} className="choice" onClick={() => onPick(g)}>{i === 0 && !a.conflict ? t('yes_is', { x: cat(g) }) : cat(g)}</button>)}
    <button className="choice" onClick={() => setOpen(true)}>{t('something_else')}</button></div>
}

function WardPick({ issue, onPick }) {
  const { t } = useLang()
  const [wards, set] = useState(null)
  const w = wards?.find((x) => x.id === issue.location.ward_id)
  return <div className="text-[15px] text-mute">{!w && <p>{t('no_ward')}</p>}
    {wards ? <select className="field mt-2" aria-label={t('add_ward')} value={issue.location.ward_id || ''} onChange={(e) => onPick(+e.target.value)}><option value="" disabled>{t('add_ward')}</option>{wards.map((x) => <option key={x.id} value={x.id}>{x.number} {x.name}</option>)}</select>
      : <button className="btn-text" onClick={() => get('/wards').then((d) => set(d.wards)).catch(() => {})}>{t('add_ward')}</button>}</div>
}

function AuthorityAsk({ issue, reopened, onAnswer }) {
  const { t, pick } = useLang()
  const r = issue.routing
  return <div className="space-y-2">
    {!reopened && <p>{t(r.warning === 'cantonment' ? 'in_cantt' : r.warning ? 'outside_limits' : 'uncertain')}</p>}
    {r.question && !r.warning ? <>
      <p className="font-semibold">{pick(r.question, 'text')}</p>
      {r.question.options.map((o) => <button key={o.id} className="choice" onClick={() => onAnswer({ [r.question.id]: o.id, authority: '' })}>{pick(o, 'label')}</button>)}
      {!reopened && <details className="text-[15px] text-mute"><summary className="min-h-11 py-2">{pick(r.candidates[0])}</summary>{pick(r.candidates[0], 'reason')}</details>}
    </> : <>
      <p className="font-semibold">{t('choose_dept')}</p>
      {r.candidates.map((c) => <button key={c.authority} className="choice" onClick={() => onAnswer({ authority: c.authority })}><span>{pick(c)}<span className="block text-[15px] text-mute">{pick(c, 'reason')}</span></span></button>)}
    </>}
  </div>
}

function Review({ issue, setIssue, edit }) {
  const { t, lang, pick, err, date } = useLang()
  const go = useNavigate(), meta = useMeta()
  const [reply, setReply] = useState('')
  const [cl, setCl] = useState('hi')
  const [body, setBody] = useState(null)
  const [words, setWords] = useState(null)
  const [ch, setCh] = useState(issue.authority.channels[0].id)
  const [ok, setOk] = useState(false)
  const [pub, setPub] = useState(issue.share_publicly)
  const [busy, setBusy] = useState(false), [error, setError] = useState(null), [thanks, setThanks] = useState(false)
  const dups = (issue.duplicates || []).filter((d) => !d.mine)
  const byEmail = !issue.is_demo && issue.authority.channels.find((c) => c.id === ch)?.type === 'email'
  const direct = byEmail && meta?.can_email && reply.trim()
  const send = async (e) => {
    e.preventDefault()
    setBusy(true); setError(null)
    try {
      if (pub !== issue.share_publicly) { const wasBody = body; await api('PATCH', `/issues/${issue.id}`, { share_publicly: pub }); await post(`/issues/${issue.id}/prepare`); if (wasBody) setBody(wasBody) }
      const r = await post(`/issues/${issue.id}/confirm`, { consent: true, channel_id: ch, lang: cl, ...(body ? { body } : {}), ...(direct ? { reply_email: reply.trim() } : {}) })
      setIssue(r); go(`/complaints/${issue.id}`, { state: { action: r.action, lang: cl, mailFailed: r.email_failed } })
    } catch (e) { setError(e); setBusy(false) }
  }
  return (
    <section className="space-y-6 border-t border-line pt-6">
      <div><h2 className="text-[25px]">{t('check')}</h2><p className="text-mute">{t('check_sub')}</p></div>

      {dups.length > 0 && <div className="rounded-lg bg-marigold-soft p-4"><h3 className="text-[18px]">{t('dup_title')}</h3>
        <ul className="mt-1">{dups.map((d) => <li key={d.code} className="flex flex-wrap items-center justify-between gap-x-3"><span>{t('dup_item', { m: d.distance_m, d: date(d.reported_at) })}{d.looks_similar && `, ${t('dup_similar')}`}</span>
          {!thanks && <button className="btn-text" onClick={() => post(`/support/${d.code}`).then(() => setThanks(true), setError)}>{t('me_too')}</button>}</li>)}</ul>{thanks && <p role="status" className="mt-1 font-semibold">{t('supported')}</p>}</div>}

      <div>
        <p><b className="font-semibold">{t('severity')}: {t(issue.severity)}</b>, {t('because')} {issue.severity_factors.map((f) => t(f)).join(', ')}</p>
        <p className="mt-3 text-[15px] text-mute">{t('details_help')}</p>
        <div className="mt-2 flex flex-wrap gap-2">{['danger', 'sensitive_place', 'blocking', 'long_running'].map((f) => <button key={f} aria-pressed={Boolean(issue.answers[f])} onClick={() => edit(4, { answers: { [f]: !issue.answers[f] } })} className="min-h-11 rounded-full border border-line bg-white px-4 py-1.5 aria-pressed:border-peacock aria-pressed:bg-peacock aria-pressed:text-white">{t(f)}</button>)}</div>
        {words === null ? <button className="btn-text mt-2" onClick={() => setWords(issue.description)}>{t('add_words')}</button>
          : <div className="mt-3"><VoiceField value={words} onChange={setWords} rows={3} /><div className="mt-3 flex gap-2"><button className="btn-main" onClick={() => edit(4, { description: words })}>{t('save')}</button><button className="btn-line" onClick={() => setWords(null)}>{t('cancel')}</button></div></div>}
      </div>

      <article className="border border-line bg-white">
        <div className="flex border-b border-line" role="group">{[['hi', 'हिंदी'], ['en', 'English']].map(([l, n]) => <button key={l} aria-pressed={cl === l} onClick={() => { setCl(l); setBody(null) }} className="min-h-12 flex-1 font-semibold text-mute aria-pressed:text-peacock aria-pressed:shadow-[inset_0_-3px_0_var(--color-marigold)]">{n}</button>)}</div>
        <div className="p-5" lang={cl}>
          <h3 className="mb-3 text-[19px]">{issue.complaint[cl].subject}</h3>
          {body === null ? <p className="whitespace-pre-line break-words">{issue.complaint[cl].body}</p> : <textarea className="field" rows={16} value={body} maxLength={4000} aria-label={t('edit_text')} onChange={(e) => setBody(e.target.value)} />}
          {body === null && <button className="btn-text mt-3" lang={lang} onClick={() => setBody(issue.complaint[cl].body)}>{t('edit_text')}</button>}
        </div>
      </article>

      <fieldset><legend className="mb-2 text-[19px] font-semibold">{t('how_send')}</legend>
        <div className="space-y-2" role="radiogroup">{issue.authority.channels.map((c) => <button key={c.id} role="radio" aria-checked={ch === c.id} className="choice" onClick={() => setCh(c.id)}>
          <span className={`size-5 shrink-0 rounded-full border-2 ${ch === c.id ? 'border-[6px] border-peacock' : 'border-mute'}`} />
          <span><b className="font-semibold">{pick(c, 'label')}</b>{c.requires?.includes('mobile_otp') && `, ${t('needs_otp')}`}{pick(c, 'note') && ch === c.id && <span className="block text-[15px] text-mute">{pick(c, 'note')}</span>}{c.verification !== 'official_source' && <span className="block text-[15px] text-kumkum">{t('second_src')}</span>}</span></button>)}</div></fieldset>

      <form className="space-y-6" onSubmit={send}>
      {byEmail && meta && !meta.can_email && <p className="text-mute">{t('draft_help')}</p>}
      {byEmail && meta?.can_email && <label className="block font-semibold">{t('reply_email')}<input type="email" className="field mt-1 font-normal" autoComplete="email" value={reply} maxLength={200} onChange={(e) => setReply(e.target.value)} /><span className="mt-1 block text-[15px] font-normal text-mute">{t('reply_help')}</span></label>}
      <div className="space-y-1">
        <label className="flex min-h-12 items-start gap-3 py-2"><input type="checkbox" className="mt-1 size-5 shrink-0 accent-peacock" checked={ok} onChange={(e) => setOk(e.target.checked)} /><span>{t('consent')}</span></label>
        <label className="flex min-h-12 items-start gap-3 py-2 text-mute"><input type="checkbox" className="mt-1 size-5 shrink-0 accent-peacock" checked={pub} onChange={(e) => setPub(e.target.checked)} /><span>{t('share_pub')}</span></label>
      </div>
      {error && <Problem>{err(error)}</Problem>}
      <button className="btn-go w-full text-[19px]" disabled={!ok || busy || (body !== null && body.trim().length < 20)}>{t(issue.is_demo ? 'confirm_demo' : direct ? 'send_email' : byEmail ? 'open_draft' : 'confirm')}</button>
      </form>
    </section>
  )
}
