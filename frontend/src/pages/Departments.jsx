import { get } from '../api'
import { useLang } from '../i18n'
import { Loading, Problem, useCat, useLoad } from '../ui/kit'

const link = (c) => (c.type === 'phone' ? `tel:${c.value}` : c.type === 'whatsapp' ? `https://wa.me/${c.value}` : c.type === 'email' ? `mailto:${c.value}` : c.value)
const show = (c) => (c.type === 'whatsapp' ? `+${c.value}` : c.value.replace(/^https:\/\/|\/$/g, '').slice(0, 40))

export default function Departments() {
  const { t, pick, err, date } = useLang(), cat = useCat()
  const { data, error } = useLoad(() => get('/registry'), [])
  return (
    <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-6">
      <h1 className="text-[28px]">{t('dep_title')}</h1><p className="mt-1 mb-6 max-w-[60ch] text-mute">{t('dep_x')}</p>
      {error ? <Problem>{err(error)}</Problem> : !data ? <Loading /> : data.map((a) => (
        <section key={a.id} className="border-t border-line py-5">
          <h2 className="text-[21px]">{pick(a)}</h2>
          <p className="mb-2 text-mute">{a.categories.map(cat).join(', ')}</p>
          <ul>{a.channels.map((c) => <li key={c.id} className="flex flex-wrap items-baseline justify-between gap-x-4 py-1.5"><span>{pick(c, 'label')}: <a className="font-semibold text-peacock-mid underline underline-offset-4" href={link(c)}>{show(c)}</a></span>
            <a className={`text-[15px] underline decoration-line underline-offset-4 ${c.verification === 'official_source' ? 'text-leaf' : 'text-kumkum'}`} href={c.source_url} target="_blank" rel="noreferrer">{t(c.verification === 'official_source' ? 'official' : 'unofficial')}, {t('checked', { d: date(c.last_verified) })}</a></li>)}</ul>
        </section>
      ))}
    </main>
  )
}
