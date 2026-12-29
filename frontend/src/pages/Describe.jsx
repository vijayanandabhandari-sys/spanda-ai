import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { pending } from '../api'
import { useLang } from '../i18n'
import VoiceField from '../ui/Voice'

export default function Describe() {
  const { t } = useLang(), go = useNavigate()
  const [text, set] = useState('')
  const send = (e) => { e.preventDefault(); pending.current = { text: text.trim(), origin: 'text' }; go('/report/new') }
  return (
    <main className="mx-auto w-full max-w-xl flex-1 px-4 py-6">
      <form onSubmit={send}>
        <h1 className="mb-4 text-[28px]"><label htmlFor="what">{t('what_happened')}</label></h1>
        <VoiceField id="what" value={text} onChange={set} />
        <button className="btn-main mt-5 w-full" disabled={text.trim().length < 4}>{t('continue')}</button>
      </form>
    </main>
  )
}
