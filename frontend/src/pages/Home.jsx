import { useRef } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Camera, ChevronRight, ClipboardList, Image, Mic } from 'lucide-react'
import { pending } from '../api'
import { useLang } from '../i18n'
import { useMeta } from '../ui/kit'

export default function Home() {
  const { t } = useLang()
  const go = useNavigate(), cam = useRef(), up = useRef(), meta = useMeta()
  const take = (origin) => (e) => {
    const file = e.target.files[0]
    e.target.value = ''
    if (file) { pending.current = { file, origin }; go('/report/new') }
  }
  const row = 'flex min-h-16 w-full items-center gap-4 px-4 py-3 text-left text-[18px] font-semibold hover:bg-peacock-soft'
  const Row = ({ Icon, k, hint }) => <><Icon className="shrink-0 text-peacock-mid" size={24} aria-hidden /><span className="flex-1">{t(k)}{hint && <span className="block text-[15px] font-normal text-mute">{t(hint)}</span>}</span><ChevronRight className="text-mute" size={20} aria-hidden /></>
  return (
    <main className="flex-1">
      <section className="overflow-hidden bg-peacock px-4 pt-6 pb-14 text-center text-white md:pt-10 md:pb-20">
        <h1 className="mx-auto max-w-[13ch] text-[38px] font-bold tracking-[-0.01em] md:max-w-none md:text-[56px]">{t('hero')}</h1>
        <p className="mt-2 text-white/80">{t('hero_sub')}</p>
        <div className="relative mx-auto mt-14 mb-6 size-48 md:mt-20 md:mb-10 md:size-56">
          <span className="pulse-ring" /><span className="pulse-ring" /><span className="pulse-ring" />
          <button onClick={() => cam.current.click()} className="relative flex size-full flex-col items-center justify-center gap-2 rounded-full bg-marigold px-6 text-[22px] leading-tight font-bold text-ink transition-transform hover:bg-[#ffc23d] active:scale-95 md:text-[25px]">
            <Camera size={38} strokeWidth={1.9} aria-hidden />{t('report')}
          </button>
        </div>
      </section>
      <section className="mx-auto -mt-6 max-w-xl px-4 pb-8">
        <ul className="relative divide-y divide-line overflow-hidden rounded-lg border border-line bg-white">
          <li><button className={row} onClick={() => cam.current.click()}><Row Icon={Camera} k="take_photo" /></button></li>
          <li><button className={row} onClick={() => up.current.click()}><Row Icon={Image} k="upload" /></button></li>
          <li><Link className={row} to="/describe"><Row Icon={Mic} k="describe" hint="describe_hint" /></Link></li>
          <li><Link className={row} to="/complaints"><Row Icon={ClipboardList} k="mine" /></Link></li>
        </ul>
        {meta?.demo_mode && <p className="mt-5 text-center"><Link className="btn-text" to="/demo">{t('try_demo')}</Link></p>}
      </section>
      <input ref={cam} type="file" accept="image/jpeg,image/png,image/webp" capture="environment" hidden onChange={take('camera')} aria-label={t('take_photo')} />
      <input ref={up} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={take('upload')} aria-label={t('upload')} />
    </main>
  )
}
