import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, forgetSession, post } from '../api'
import { useLang } from '../i18n'
import { Loading, Problem, useLoad } from '../ui/kit'

export function SignIn({ onDone, only }) {
  const { t, err } = useLang()
  const [neu, setNeu] = useState(!only), [f, setF] = useState({ email: '', password: '', name: '' }), [error, setError] = useState(null), [busy, setBusy] = useState(false)
  const bind = (k) => ({ value: f[k], onChange: (e) => setF({ ...f, [k]: e.target.value }), className: 'field mt-1' })
  const go = async (e) => {
    e.preventDefault(); setBusy(true); setError(null)
    try { onDone(await post(neu ? '/auth/register' : '/auth/login', { ...f, name: f.name || null })) } catch (x) { setError(x) } finally { setBusy(false) }
  }
  return (
    <form onSubmit={go} className="max-w-md space-y-4">
      {neu && <label className="block">{t('name_opt')}<input {...bind('name')} autoComplete="name" maxLength={80} /></label>}
      <label className="block">{t('email')}<input {...bind('email')} type="email" required autoComplete="email" /></label>
      <label className="block">{t('password')}<input {...bind('password')} type="password" required minLength={10} autoComplete={neu ? 'new-password' : 'current-password'} /></label>
      {error && <Problem>{err(error)}</Problem>}
      <button className="btn-main w-full" disabled={busy}>{t(neu ? 'create_acc' : 'sign_in')}</button>
      {!only && <button type="button" className="btn-text" onClick={() => { setNeu(!neu); setError(null) }}>{t(neu ? 'have_acc' : 'need_acc')}</button>}
    </form>
  )
}

export default function Account() {
  const { t, err } = useLang()
  const { data: me, error, set, reload } = useLoad(() => post('/session'), [])
  const leave = (p) => p.then(() => { forgetSession(); reload() })
  return (
    <main className="mx-auto w-full max-w-xl flex-1 px-4 py-6">
      <h1 className="mb-4 text-[28px]">{t('account')}</h1>
      {error ? <Problem>{err(error)}</Problem> : !me ? <Loading /> : me.role === 'guest' ? <><p className="mb-5 text-mute">{t('acc_guest')}</p><SignIn onDone={set} /></>
        : <div className="space-y-4"><p>{t('signed_as', { x: me.name || me.email })}</p><div className="flex flex-wrap gap-2">{me.role !== 'citizen' && <Link className="btn-main" to="/staff">{t('dashboard')}</Link>}<button className="btn-line" onClick={() => leave(post('/auth/logout'))}>{t('sign_out')}</button></div></div>}
      <section className="mt-10 border-t border-line pt-6"><h2 className="text-[21px]">{t('privacy')}</h2><p className="mt-2 text-mute">{t('loc_why')}</p><p className="mt-2 text-mute">{t('privacy_1')}</p><p className="mt-2 text-mute">{t('privacy_2')}</p>
        <button className="btn-text mt-3 text-kumkum" onClick={() => confirm(t('erase_sure')) && leave(api('DELETE', '/me'))}>{t('erase')}</button></section>
    </main>
  )
}
