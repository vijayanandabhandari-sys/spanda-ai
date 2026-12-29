import { useNavigate } from 'react-router-dom'
import { pending } from '../api'
import { useLang } from '../i18n'
import { DemoStrip, useCat } from '../ui/kit'

const SCENES = [
  { cat: 'garbage', photo: 'garbage', place: { lat: 26.8467, lon: 80.9242 }, en: 'Garbage beside a road in the old city. Photo.', hi: 'पुराने शहर में सड़क किनारे कूड़ा। फोटो।' },
  { cat: 'road_damage', photo: 'pothole', place: { lat: 26.85718, lon: 80.937307 }, en: 'A pothole on a mapped district road, so PWD is suggested. Photo.', hi: 'ज़िला सड़क पर गड्ढा, इसलिए PWD सुझाया जाता है। फोटो।' },
  { cat: 'no_water', place: { lat: 26.8790, lon: 80.9990 }, text: { en: 'No water supply in our lane since yesterday morning', hi: 'कल सुबह से हमारी गली में पानी नहीं आ रहा है' }, en: 'No water in a colony. Words only: a photo cannot show this.', hi: 'कॉलोनी में पानी नहीं। केवल शब्द: फोटो यह नहीं दिखा सकती।' },
  { cat: 'streetlight', photo: 'streetlight', place: { lat: 26.8720, lon: 80.9430 }, en: 'A streetlight. SPANDA asks you to confirm it is not working.', hi: 'स्ट्रीटलाइट। SPANDA पूछता है कि क्या यह सच में खराब है।' },
  { cat: 'power_outage', place: { lat: 26.7920, lon: 80.9080 }, text: { en: 'Power cut in our area since 4 hours, transformer was sparking', hi: '4 घंटे से बिजली नहीं है, ट्रांसफार्मर से चिंगारी निकल रही थी' }, en: 'Power cut with a sparking transformer. Words only.', hi: 'बिजली गुल, ट्रांसफार्मर से चिंगारी। केवल शब्द।' },
]

export default function Demo() {
  const { t, lang } = useLang(), cat = useCat(), go = useNavigate()
  const start = async (s) => {
    const file = s.photo && new File([await (await fetch(`/demo/${s.photo}.jpg`)).blob()], 'demo.jpg', { type: 'image/jpeg' })
    pending.current = { file, text: s.text?.[lang], origin: 'demo', demo: true, place: s.place }
    go('/report/new')
  }
  return (
    <>
      <DemoStrip />
      <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-6">
        <h1 className="text-[28px]">{t('demo_title')}</h1><p className="mt-1 mb-5 text-mute">{t('demo_x')}</p>
        <ul className="divide-y divide-line border-y border-line bg-white">{SCENES.map((s) => (
          <li key={s.cat} className="flex items-center gap-4 p-4">{s.photo ? <img src={`/demo/${s.photo}.jpg`} alt="" className="size-20 shrink-0 rounded object-cover" /> : <span className="flex size-20 shrink-0 items-center rounded bg-peacock-soft p-2 text-[13px] leading-tight">{s.text[lang].slice(0, 40)}…</span>}
            <div className="flex-1"><h2 className="text-[18px]">{cat(s.cat)}</h2><p className="text-[15px] text-mute">{s[lang]}</p></div><button className="btn-main" onClick={() => start(s)} aria-label={`${t('demo_start')}: ${cat(s.cat)}`}>{t('demo_start')}</button></li>))}</ul>
        <p className="mt-4 text-[14px] text-mute">{t('photo_credit', { x: 'Aafi (CC BY-SA 4.0), Editor5807 (CC BY 3.0), Harshanh (CC BY-SA 3.0), Wikimedia Commons' })}</p>
      </main>
    </>
  )
}
