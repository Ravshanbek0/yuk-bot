// A small SVG map for the design directions: Mercator projection, country outlines,
// route arcs and place labels. It draws what the real map (MapLibre, Phase 4B) will draw,
// close enough to judge composition, colour and type. Styling is left to each page's CSS.
(function () {
  const SVG = 'http://www.w3.org/2000/svg'
  const rad = Math.PI / 180
  const mercY = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * rad) / 2))

  function el(name, attrs, parent) {
    const node = document.createElementNS(SVG, name)
    for (const key in attrs || {}) node.setAttribute(key, attrs[key])
    if (parent) parent.appendChild(node)
    return node
  }

  // Fit a lon/lat box into the free part of a width x height canvas (panels may cover the rest).
  function makeView({ width, height, box, free }) {
    const f = Object.assign({ left: 0, right: 0, top: 0, bottom: 0 }, free)
    const w = width - f.left - f.right
    const h = height - f.top - f.bottom
    const mx = (box.east - box.west) * rad
    const my = mercY(box.north) - mercY(box.south)
    const k = Math.min(w / mx, h / my)
    const ox = f.left + (w - mx * k) / 2
    const oy = f.top + (h - my * k) / 2
    return {
      width,
      height,
      k,
      project: (lon, lat) => [ox + (lon - box.west) * rad * k, oy + (mercY(box.north) - mercY(lat)) * k],
    }
  }

  const fmt = (n) => Math.round(n * 10) / 10
  const ringPath = (view, ring) =>
    ring.map(([lon, lat], i) => {
      const [x, y] = view.project(lon, lat)
      return `${i ? 'L' : 'M'}${fmt(x)},${fmt(y)}`
    }).join('') + 'Z'

  function drawLand(parent, view) {
    const g = el('g', { class: 'land' }, parent)
    for (const code of Object.keys(window.GEO.countries)) {
      const d = window.GEO.countries[code]
        .map((polygon) => polygon.map((ring) => ringPath(view, ring)).join(''))
        .join('')
      el('path', { d, class: code === 'UZ' ? 'land-uz' : 'land-other', 'fill-rule': 'evenodd', 'data-country': code }, g)
    }
    return g
  }

  // Where an arc from a to b bends: to the left of travel, so the way back bends the other way
  // and the two directions of one corridor never lie on top of each other.
  function control(a, b, bend) {
    const dx = b[0] - a[0]
    const dy = b[1] - a[1]
    return [(a[0] + b[0]) / 2 + dy * bend, (a[1] + b[1]) / 2 - dx * bend]
  }
  const bezier = (a, c, b, t) => {
    const u = 1 - t
    return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]]
  }
  const tangent = (a, c, b, t) => [
    2 * (1 - t) * (c[0] - a[0]) + 2 * t * (b[0] - c[0]),
    2 * (1 - t) * (c[1] - a[1]) + 2 * t * (b[1] - c[1]),
  ]

  function arcPath(a, b, bend) {
    const c = control(a, b, bend)
    return `M${fmt(a[0])},${fmt(a[1])}Q${fmt(c[0])},${fmt(c[1])} ${fmt(b[0])},${fmt(b[1])}`
  }

  // A ribbon that is thin at the origin and wide at the destination: direction without arrowheads.
  function ribbonPath(a, b, bend, w0, w1) {
    const c = control(a, b, bend)
    const steps = 24
    const left = []
    const right = []
    for (let i = 0; i <= steps; i++) {
      const t = i / steps
      const [x, y] = bezier(a, c, b, t)
      const [tx, ty] = tangent(a, c, b, t)
      const len = Math.hypot(tx, ty) || 1
      const half = (w0 + (w1 - w0) * t) / 2
      left.push([x + (ty / len) * half, y - (tx / len) * half])
      right.push([x - (ty / len) * half, y + (tx / len) * half])
    }
    const pts = left.concat(right.reverse())
    return pts.map(([x, y], i) => `${i ? 'L' : 'M'}${fmt(x)},${fmt(y)}`).join('') + 'Z'
  }

  const sqrtScale = (count, max, lo, hi) => lo + (hi - lo) * Math.sqrt(Math.min(count, max) / max)

  // routes: [[originSlug, destinationSlug, count], ...]. Busy routes are drawn last (on top).
  function drawRoutes(parent, view, routes, opts) {
    const o = Object.assign({ mode: 'line', bend: 0.16, minW: 0.8, maxW: 7, max: 250, minOpacity: 0.3, maxOpacity: 0.85 }, opts)
    const places = window.FREIGHT.places
    const g = el('g', { class: 'routes' }, parent)
    const sorted = routes.slice().sort((x, y) => x[2] - y[2])
    for (const [from, to, count] of sorted) {
      const a = view.project(places[from].lon, places[from].lat)
      const b = view.project(places[to].lon, places[to].lat)
      if ([a, b].some(([x, y]) => x < -80 || y < -80 || x > view.width + 80 || y > view.height + 80)) continue
      const w = sqrtScale(count, o.max, o.minW, o.maxW)
      const opacity = sqrtScale(count, o.max, o.minOpacity, o.maxOpacity)
      const attrs = { 'data-o': from, 'data-d': to, 'data-n': count, class: 'route', opacity: fmt(opacity * 100) / 100 }
      if (o.mode === 'taper') {
        el('path', Object.assign({ d: ribbonPath(a, b, o.bend, Math.max(0.5, w * 0.25), w) }, attrs), g)
      } else {
        el('path', Object.assign({ d: arcPath(a, b, o.bend), 'stroke-width': fmt(w), fill: 'none' }, attrs), g)
      }
    }
    return g
  }

  // Label placement per place: where the text sits relative to the dot.
  const SIDE = {
    e: { dx: 8, dy: 4, anchor: 'start' },
    w: { dx: -8, dy: 4, anchor: 'end' },
    n: { dx: 0, dy: -9, anchor: 'middle' },
    s: { dx: 0, dy: 16, anchor: 'middle' },
    ne: { dx: 7, dy: -6, anchor: 'start' },
    nw: { dx: -7, dy: -6, anchor: 'end' },
    se: { dx: 7, dy: 14, anchor: 'start' },
    sw: { dx: -7, dy: 14, anchor: 'end' },
  }

  // items: [{ slug, side, r, label, className }]
  function drawPlaces(parent, view, items) {
    const places = window.FREIGHT.places
    const g = el('g', { class: 'places' }, parent)
    for (const item of items) {
      const p = places[item.slug]
      if (!p) continue
      const [x, y] = view.project(p.lon, p.lat)
      const side = SIDE[item.side || 'e']
      const group = el('g', { class: 'place ' + (item.className || ''), 'data-slug': item.slug, transform: `translate(${fmt(x)},${fmt(y)})` }, g)
      el('circle', { r: item.r || 3, class: 'place-dot' }, group)
      if (item.label !== false) {
        const text = el('text', { x: side.dx, y: side.dy, 'text-anchor': side.anchor, class: 'place-label' }, group)
        text.textContent = item.label || window.F.place(item.slug)
      }
    }
    return g
  }

  // Redraw whenever the host changes size, so strokes and type stay in screen pixels.
  function mount(host, svg, draw) {
    const render = () => {
      const width = host.clientWidth
      const height = host.clientHeight
      if (!width || !height) return
      svg.setAttribute('viewBox', `0 0 ${width} ${height}`)
      svg.setAttribute('width', width)
      svg.setAttribute('height', height)
      svg.replaceChildren()
      draw(svg, width, height)
    }
    new ResizeObserver(render).observe(host)
    render()
    return render
  }

  window.FMap = { SVG, el, makeView, drawLand, drawRoutes, drawPlaces, arcPath, ribbonPath, control, bezier, tangent, mount }
})()
