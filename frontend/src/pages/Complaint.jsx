import { useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { Copy, Download, ExternalLink, Share2 } from 'lucide-react'
import { api, get, post } from '../api'
import { useLang } from '../i18n'
import { DemoStrip, Loading, Problem, Status, useCat, useLoad } from '../ui/kit'

export default function Complaint() {
  const { id } = useParams(), { t, err } = useLang()
  const { data: issue, error, loading, set, reload } = useLoad(() => get(`/issues/${id}`), [id])
  if (error) return <main className="mx-auto w-full max-w-xl flex-1 px-4 py-8"><Problem action={<button className="btn-text text-kumkum" onClick={reload}>{t('retry')}</button>}>{err(error)}</Problem></main>
  if (loading && !issue) return <main className="mx-auto w-full max-w-xl flex-1 px-4"><Loading /></main>
  return <View issue={issue} set={set} />
}

function View({ issue, set }) {
  const { t, pick, err, date, lang } = useLang(), cat = useCat(), go = useNavigate(), { state } = useLocation()
  const [action, setAction] = useState(state?.action), [cl] = useState(state?.lang || 'hi')
  const [ref, setRef] = useState(''), [error, setError] = useState(state?.mailFailed ? { code: 'mail_failed' } : null), [copied, setCopied] = useState(false)
  const s = issue.submission || { state: 'ready' }
  const channels = issue.authority?.channels || []
  const used = channels.find((c) => c.id === s.channel_id)
  const letter = issue.complaint?.[cl]
  const text = letter && `${letter.subject}\n\n${letter.body}`
  const act = (p) => p.then((r) => { set(r); setError(null); return r }, setError)
  const again = (ch) => act(post(`/issues/${issue.id}/confirm`, { consent: true, channel_id: ch, lang: cl })).then((r) => r && setAction(r.action))
  const copy = () => navigator.clipboard.writeText(text).then(() => { setCopied(true); setTimeout(() => setCopied(false), 2500) }, () => setError({ code: 'generic' }))
  const share = async () => {
    try {
      const b = await (await fetch(`/api/evidence/${issue.photo}`)).blob()
      const files = [new File([b], `${issue.code}.jpg`, { type: 'image/jpeg' })]
      await navigator.share(navigator.canShare?.({ files }) ? { files, text } : { text })
    } catch (e) { if (e.name !== 'AbortError') setError({ code: 'generic' }) }
  }
  const [title, note, tone] = s.simulated ? ['st_sim', 'st_sim_x', 'bg-marigold-soft border-marigold'] : s.state === 'successful' ? ['st_ok', s.reference_source === 'official_api' ? 'st_ok_api' : 'st_ok_citizen', 'bg-leaf-soft border-leaf'] : s.emailed ? ['st_mailed', 'st_mailed_x', 'bg-peacock-soft border-peacock'] : s.state === 'manual_action_required' ? ['st_manual', 'st_manual_x', 'bg-marigold-soft border-marigold'] : s.state === 'failed' ? ['st_failed', 'e_generic', 'bg-kumkum-soft border-kumkum'] : ['st_ready', 'st_ready_x', 'bg-peacock-soft border-peacock']
  const manual = s.state === 'manual_action_required'
  const live = ['submitted', 'acknowledged', 'in_progress', 'needs_attention', 'resolved', 'rejected'].includes(issue.status)

  return (
    <>
      {issue.is_demo && <DemoStrip />}
      <main className="mx-auto w-full max-w-xl flex-1 space-y-7 px-4 py-6">
        <div><div className="mb-2"><Status s={issue.status} /></div><h1 className="text-[28px]">{cat(issue.category)}</h1><p className="text-mute">{[issue.location?.road, pick(issue, 'locality')].filter(Boolean).join(', ')}</p></div>

        {error && <Problem>{err(error)}</Problem>}
        <section className={`border-l-4 p-5 ${tone}`} aria-live="polite">
          <h2 className="text-[22px]">{t(title)}</h2>
          <p className="mt-1">{t(note, { x: used?.value })}</p>
          {s.reference && <p className="mt-3">{t(s.simulated ? 'demo_ref' : 'ref_no')}<b className="block text-[24px] font-bold break-all">{s.reference}</b></p>}
          {manual && used && (
            <div className="mt-4 space-y-3">
              {!s.emailed && <>
              {pick(used, 'note') && <p>{pick(used, 'note')}</p>}
              {used.type === 'email' && <p>{t('draft_help')}</p>}
              <a className="btn-main w-full" href={action?.url || (used.type === 'phone' ? `tel:${used.value}` : used.type === 'web_portal' ? used.value : undefined)} onClick={(e) => { if (!e.currentTarget.getAttribute('href')) { e.preventDefault(); again(used.id) } }} target={used.type === 'web_portal' || used.type === 'whatsapp' ? '_blank' : undefined} rel="noreferrer">
                <ExternalLink size={19} aria-hidden />{t(`open_${used.type}`, { x: used.value })}</a>
              <div className="flex flex-wrap gap-2">
                <button className="btn-line flex-1" onClick={copy}><Copy size={18} aria-hidden />{t(copied ? 'copied' : 'copy')}</button>
                {issue.photo && (navigator.share ? <button className="btn-line flex-1" onClick={share}><Share2 size={18} aria-hidden />{t('share_photo')}</button> : <a className="btn-line flex-1" href={`/api/evidence/${issue.photo}`} download={`${issue.code}.jpg`}><Download size={18} aria-hidden />{t('save_photo')}</a>)}
              </div></>}
              <form className="pt-2" onSubmit={(e) => { e.preventDefault(); act(post(`/issues/${issue.id}/sent`, { reference: ref })) }}>
                <label htmlFor="ref" className="font-semibold">{t(s.emailed ? 'when_reply' : 'then_ref')}</label>
                <div className="mt-2 flex gap-2"><input id="ref" className="field min-w-0" value={ref} onChange={(e) => setRef(e.target.value)} minLength={3} maxLength={80} required autoComplete="off" /><button className="btn-main shrink-0">{t('save_ref')}</button></div>
              </form>
              {issue.status === 'awaiting_confirmation' ? <button className="btn-text" onClick={() => act(post(`/issues/${issue.id}/sent`))}>{t('sent_noref')}</button> : !s.emailed && <p className="font-semibold">{t('sent_noref_done')}</p>}
            </div>
          )}
        </section>

        {!issue.is_demo && manual && channels.length > 1 && <details><summary className="btn-text">{t('other_way')}</summary><div className="mt-2 space-y-2">{channels.filter((c) => c.id !== s.channel_id).map((c) => <button key={c.id} className="choice" onClick={() => again(c.id)}>{pick(c, 'label')}</button>)}</div></details>}

        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2.5">
          {[[t('spanda_id'), issue.code], [t('d3'), pick(issue.authority)], used && [t('sent_via'), pick(used, 'label')], [t('severity'), t(issue.severity)], [t('reported'), date(issue.created_at, true)], [t('updated'), date(issue.updated_at, true)]].filter(Boolean).map(([k, v]) => <div key={k} className="contents"><dt className="text-mute">{k}</dt><dd className="font-semibold">{v}</dd></div>)}
        </dl>
        {issue.photo && <img src={`/api/evidence/${issue.photo}`} alt={cat(issue.category)} className="w-full rounded-lg" />}
        {letter && <article className="border border-line bg-white p-5" lang={cl}><h3 className="mb-3 text-[19px]">{letter.subject}</h3><p className="whitespace-pre-line break-words">{letter.body}</p></article>}

        <section><h2 className="mb-3 text-[22px]">{t('progress')}</h2>
          <ol>{issue.history.map((h, n) => <li key={n} className="relative flex gap-4 pb-5">{n < issue.history.length - 1 && <span className="absolute top-3 -bottom-2 left-[5px] w-0.5 bg-line" />}<span className="relative mt-1.5 size-3 shrink-0 rounded-full bg-peacock" /><span><b className="font-semibold">{t(h.status)}</b> <span className="text-mute">{t(`by_${h.source}`)}</span><span className="block text-[15px] text-mute">{date(h.at, true)}</span>{h.note && <span className="block">{h.note}</span>}</span></li>)}</ol>
          {live && <Update issue={issue} act={act} />}
        </section>

        {live && !issue.is_demo && issue.authority?.id !== 'igrs' && <p><a className="btn-text" href="https://jansunwai.up.nic.in/" target="_blank" rel="noreferrer">{t('escalate')}<ExternalLink size={16} aria-hidden /></a></p>}
        <p><button className="btn-text text-kumkum" lang={lang} onClick={() => confirm(t('delete_sure')) && api('DELETE', `/issues/${issue.id}`).then(() => go('/complaints'), setError)}>{t('delete_report')}</button></p>
      </main>
    </>
  )
}

function Update({ issue, act }) {
  const { t } = useLang()
  const [st, setSt] = useState(null), [note, setNote] = useState('')
  return <div className="mt-2 bg-white p-5"><h3 className="text-[18px]">{t('update_q')}</h3><p className="mt-1 text-[15px] text-mute">{t('update_help')}</p>
    <div className="mt-3 flex flex-wrap gap-2">{['acknowledged', 'in_progress', 'resolved', 'rejected', 'needs_attention'].filter((x) => x !== issue.status).map((x) => <button key={x} aria-pressed={st === x} onClick={() => setSt(x)} className="min-h-11 rounded-full border border-line px-4 py-1.5 aria-pressed:border-peacock aria-pressed:bg-peacock aria-pressed:text-white">{t(x)}</button>)}</div>
    {st && <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); act(post(`/issues/${issue.id}/status`, { status: st, note: note || null })).then((r) => r && (setSt(null), setNote(''))) }}><input className="field min-w-0" aria-label={t('note_ph')} placeholder={t('note_ph')} value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} /><button className="btn-main shrink-0">{t('save')}</button></form>}</div>
}
