// Display helpers shared by the three design directions. The pages show one fixed moment
// (FREIGHT.generatedAt), so a screenshot looks the same every time it is taken.
(function () {
  const D = window.FREIGHT
  const MONTHS = ['yan', 'fev', 'mar', 'apr', 'may', 'iyn', 'iyl', 'avg', 'sen', 'okt', 'noy', 'dek']
  const NBSP = '\u00a0'
  const NNBSP = '\u202f'

  const CARGO = {
    cement: 'Sement',
    building_materials: 'Qurilish mollari',
    grain_flour: 'Don va un',
    fruit_vegetables: 'Meva-sabzavot',
    food: 'Oziq-ovqat',
    textiles: 'Matolar',
    cotton: 'Paxta',
    furniture: 'Mebel',
    appliances: 'Maishiy texnika',
    household: 'Uy-ro\u02bbzg\u02bbor buyumlari',
    metal: 'Metall',
    chemicals: 'Kimyoviy moddalar',
    fertilizer: 'O\u02bbg\u02bbit',
    fuel: 'Yoqilg\u02bbi',
    vehicles_parts: 'Avto ehtiyot qismlar',
    machinery: 'Uskuna',
    packaging: 'Qadoqlash',
    other: 'Boshqa yuk',
  }
  const TRUCK = {
    fura: 'Fura',
    refrigerator: 'Refrijerator',
    isuzu: 'Isuzu',
    gazel: 'Gazel',
    flatbed: 'Ploshadka',
    tanker: 'Sisterna',
    container: 'Konteyner',
    dump: 'Samosval',
    van: 'Furgon',
  }

  // The data writes o' and g' with a plain apostrophe; the Uzbek letters are o\u02bb and g\u02bb (U+02BB).
  const letters = (text) => text.replace(/([oOgG])'/g, '$1\u02bb')
  const tashkent = (iso) => new Date(Date.parse(iso) + 5 * 3600 * 1000)
  const two = (n) => String(n).padStart(2, '0')
  const now = Date.parse(D.generatedAt)
  const group = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, NNBSP)

  window.F = {
    NBSP,
    now,
    letters,
    place: (slug) => letters(D.places[slug].uz),
    cargo: (code) => CARGO[code],
    truck: (code) => (code ? TRUCK[code] : null),
    clock(iso) {
      const t = tashkent(iso)
      return `${two(t.getUTCHours())}:${two(t.getUTCMinutes())}`
    },
    ago(iso) {
      const s = Math.max(0, Math.round((now - Date.parse(iso)) / 1000))
      if (s < 45) return 'hozir'
      const m = Math.round(s / 60)
      if (m < 60) return `${m}${NBSP}daq oldin`
      const hours = Math.round(m / 60)
      return hours < 24 ? `${hours}${NBSP}soat oldin` : `${Math.round(hours / 24)}${NBSP}kun oldin`
    },
    // Weight is a decimal string; "14.00" becomes "14 t", "4.40" becomes "4,4 t". Missing stays missing.
    weight(value) {
      if (value === null) return null
      const n = Number(value)
      const text = Number.isInteger(n) ? String(n) : String(Math.round(n * 10) / 10).replace('.', ',')
      return `${text}${NBSP}t`
    },
    price(amount, currency) {
      if (amount === null) return null
      const n = Math.round(Number(amount))
      return currency === 'USD' ? `$${group(n)}` : `${group(n)}${NBSP}so\u02bbm`
    },
    pickup(date) {
      if (!date) return null
      const today = tashkent(D.generatedAt).toISOString().slice(0, 10)
      const diff = Math.round((Date.parse(date) - Date.parse(today)) / 86400000)
      if (diff === 0) return 'bugun'
      if (diff === 1) return 'ertaga'
      const [, m, d] = date.split('-').map(Number)
      return `${d}-${MONTHS[m - 1]}`
    },
    pickupDate(date) {
      if (!date) return null
      const [, m, d] = date.split('-').map(Number)
      return `${d}-${MONTHS[m - 1]}`
    },
    number: group,
    serial: (id) => id.slice(0, 4).toUpperCase() + '-' + id.slice(4, 8).toUpperCase(),
  }
})()
