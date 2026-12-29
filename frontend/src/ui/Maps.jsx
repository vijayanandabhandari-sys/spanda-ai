import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const TILES = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
const CREDIT = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
const pin = L.divIcon({ className: '', html: '<div class="pin"></div>', iconSize: [30, 30], iconAnchor: [15, 36] })

function base(el, center, zoom) {
  const m = L.map(el, { center, zoom, scrollWheelZoom: true })
  L.tileLayer(TILES, { attribution: CREDIT, maxZoom: 19 }).addTo(m)
  return m
}

export function PinMap({ value, center, onChange, label }) {
  const el = useRef(), ref = useRef(), cb = useRef(onChange)
  cb.current = onChange
  useEffect(() => {
    const start = value ? [value.lat, value.lon] : center
    const m = base(el.current, start, value ? 17 : 13)
    const mk = L.marker(start, { icon: pin, draggable: true, alt: label, autoPan: true }).addTo(m)
    const tell = () => { const p = mk.getLatLng(); cb.current({ lat: +p.lat.toFixed(6), lon: +p.lng.toFixed(6) }) }
    mk.on('dragend', tell)
    m.on('click', (e) => { mk.setLatLng(e.latlng); tell() })
    ref.current = { m }
    return () => m.remove()
  }, []) // eslint-disable-line
  return <div ref={el} className="h-72 w-full overflow-hidden rounded-lg border border-line" role="application" aria-label={label} />
}

export function CellMap({ center, cells, grid, label, className = 'h-[60vh]' }) {
  const el = useRef(), map = useRef(), layer = useRef()
  useEffect(() => {
    map.current = base(el.current, center, 12)
    fetch('/api/boundary').then((r) => r.json()).then((g) => map.current && L.geoJSON(g, { interactive: false, style: { color: '#0b4a4f', weight: 2, dashArray: '6 5', fill: false } }).addTo(map.current)).catch(() => {})
    layer.current = L.layerGroup().addTo(map.current)
    return () => { map.current.remove(); map.current = null }
  }, []) // eslint-disable-line
  useEffect(() => {
    layer.current.clearLayers()
    const top = Math.max(1, ...cells.map((c) => c.count))
    for (const c of cells) {
      const h = grid / 2
      L.rectangle([[c.lat - h, c.lon - h], [c.lat + h, c.lon + h]], { stroke: true, color: '#7a2a00', weight: 1, fillColor: '#d95f02', fillOpacity: 0.25 + 0.6 * (c.count / top) })
        .bindTooltip(label(c)).addTo(layer.current)
    }
  }, [cells, grid, label])
  return <div ref={el} className={`w-full overflow-hidden rounded-lg border border-line ${className}`} />
}
