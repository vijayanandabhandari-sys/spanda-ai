import { useEffect, useRef, useState } from 'react'
import { Mic, Square } from 'lucide-react'
import { useLang } from '../i18n'

const Rec = window.SpeechRecognition || window.webkitSpeechRecognition

export default function VoiceField({ value, onChange, rows = 5, id }) {
  const { t, lang } = useLang()
  const [on, setOn] = useState(false)
  const rec = useRef()
  useEffect(() => () => rec.current?.abort(), [])
  const toggle = () => {
    if (on) return rec.current.stop()
    const r = (rec.current = new Rec())
    const before = value ? value.trim() + ' ' : ''
    Object.assign(r, { lang: lang === 'hi' ? 'hi-IN' : 'en-IN', interimResults: true, continuous: true })
    r.onresult = (e) => onChange((before + [...e.results].map((x) => x[0].transcript).join('')).slice(0, 1500))
    r.onend = r.onerror = () => setOn(false)
    r.start(); setOn(true)
  }
  return (
    <div>
      <textarea id={id} className="field" rows={rows} maxLength={1500} value={value} onChange={(e) => onChange(e.target.value)} placeholder={t('desc_ph')} />
      {Rec ? <>
        <button type="button" onClick={toggle} aria-pressed={on} className={`${on ? 'btn bg-kumkum text-white' : 'btn-line'} mt-2`}>{on ? <Square size={18} aria-hidden /> : <Mic size={20} aria-hidden />}{t(on ? 'stop' : 'speak')}</button>
        <p className="mt-2 text-[15px] text-mute" role="status">{t(on ? 'listening' : 'voice_note')}</p>
      </> : <p className="mt-2 text-[15px] text-mute">{t('voice_none')}</p>}
    </div>
  )
}
