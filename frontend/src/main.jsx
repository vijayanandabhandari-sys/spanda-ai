import { createRoot } from 'react-dom/client'
import { lazy, Suspense, useEffect } from 'react'
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { Building2, ClipboardList, House, Map as MapIcon, UserRound } from 'lucide-react'
import './index.css'
import { LangProvider, useLang } from './i18n'
import { startSession } from './api'
import { Loading } from './ui/kit'
import Home from './pages/Home'
import Describe from './pages/Describe'

const Report = lazy(() => import('./pages/Report'))
const Complaints = lazy(() => import('./pages/Complaints'))
const Complaint = lazy(() => import('./pages/Complaint'))
const MapPage = lazy(() => import('./pages/MapPage'))
const Departments = lazy(() => import('./pages/Departments'))
const Account = lazy(() => import('./pages/Account'))
const Demo = lazy(() => import('./pages/Demo'))
const Staff = lazy(() => import('./pages/Staff'))

const NAV = [['/', House, 'home'], ['/complaints', ClipboardList, 'complaints'], ['/map', MapIcon, 'map'], ['/departments', Building2, 'departments'], ['/account', UserRound, 'account']]

export function LangSwitch() {
  const { lang, setLang } = useLang()
  return <button className="min-h-11 rounded-lg border border-white/40 px-3 pt-1 font-semibold text-white hover:border-white" onClick={() => setLang(lang === 'hi' ? 'en' : 'hi')} lang={lang === 'hi' ? 'en' : 'hi'}>{lang === 'hi' ? 'English' : 'हिंदी'}</button>
}

function Shell() {
  const { t } = useLang()
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  const wide = pathname.startsWith('/staff')
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="bg-peacock text-white">
        <div className={`mx-auto flex items-center justify-between gap-4 px-4 py-2.5 ${wide ? 'max-w-6xl' : 'max-w-5xl'}`}>
          <Link to="/" className="flex min-h-11 items-center gap-2.5 text-[21px] font-bold"><span className="size-3.5 rounded-full bg-marigold" />SPANDA AI <span className="font-medium text-white/75" lang="hi">स्पन्द</span></Link>
          <div className="flex items-center gap-1">
            <nav className="hidden gap-1 md:flex" aria-label="SPANDA AI">
              {NAV.slice(1).map(([to, , k]) => <NavLink key={to} to={to} className="flex min-h-11 items-center rounded-lg px-3 text-white/85 hover:text-white aria-[current=page]:font-semibold aria-[current=page]:text-marigold">{t(k)}</NavLink>)}
            </nav>
            <LangSwitch />
          </div>
        </div>
      </header>
      <Suspense fallback={<main className="mx-auto w-full max-w-2xl flex-1 px-4"><Loading /></main>}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/describe" element={<Describe />} />
          <Route path="/report/new" element={<Report key="new" />} />
          <Route path="/report/:id" element={<Report key="new" />} />
          <Route path="/complaints" element={<Complaints />} />
          <Route path="/complaints/:id" element={<Complaint />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/departments" element={<Departments />} />
          <Route path="/account" element={<Account />} />
          <Route path="/demo" element={<Demo />} />
          <Route path="/staff" element={<Staff />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </Suspense>
      <nav className="sticky bottom-0 z-10 mt-auto border-t border-line bg-white pb-[env(safe-area-inset-bottom)] md:hidden" aria-label="SPANDA AI">
        <ul className="mx-auto grid max-w-lg grid-cols-5">
          {NAV.map(([to, Icon, k]) => <li key={to}><NavLink to={to} end={to === '/'} className="flex min-h-14 flex-col items-center justify-center text-[13px] text-mute aria-[current=page]:font-semibold aria-[current=page]:text-peacock"><Icon size={21} aria-hidden />{t(k)}</NavLink></li>)}
        </ul>
      </nav>
    </div>
  )
}

startSession().catch(() => {})
createRoot(document.getElementById('root')).render(<LangProvider><BrowserRouter><Shell /></BrowserRouter></LangProvider>)
if ('serviceWorker' in navigator && import.meta.env.PROD) navigator.serviceWorker.register('/sw.js')
