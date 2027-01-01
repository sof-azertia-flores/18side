// Orthographic 3D projection. Pull the six faces apart to make the hub legible.
// All routes, node IDs and legal topology come directly from the referee.
const TAU = 2 * Math.PI
const rgba = (c, a) =>
  c +
  Math.round(255 * a)
    .toString(16)
    .padStart(2, '0')
const add = (v, w, t = 1) => v.map((x, i) => x + w[i] * t)
const mul = (v, t) => v.map((x) => x * t)
const axis = (i, v) => [0, 1, 2].map((j) => (j === i ? v : 0))
const norm = (x, y) => Math.hypot(x, y)
const round = (c, x, y, w, h, r) => {
  c.beginPath()
  c.roundRect(x, y, w, h, r)
}
export function battlefield(canvas, map, get, inspect) {
  const c = canvas.getContext('2d')
  let az,
    el,
    zoom,
    w,
    h,
    ratio,
    unit,
    panX,
    panY,
    hit = [],
    labels = [],
    focus = -1,
    hover = -1,
    ticket = 0
  const tips = document.querySelector('#tooltip')
  const geom = map.xyz.map((p, i) => {
    if (i >= 540) return mul(p, 0.91)
    const a = Math.floor(i / 90) % 3
    return p.map((v, k) =>
      k === a ? Math.sign(v) * (7.55 + (Math.abs(v) - 3) * 1.04) : v * (k === (a + 2) % 3 ? 0.89 : 1),
    )
  })
  function reset() {
    az = 0.72
    el = 0.605
    zoom = 1
    panX = panY = 0
    draw()
  }
  function resize() {
    const box = canvas.getBoundingClientRect()
    w = box.width
    h = box.height
    ratio = Math.min(2, devicePixelRatio || 1)
    canvas.width = w * ratio
    canvas.height = h * ratio
    c.setTransform(ratio, 0, 0, ratio, 0, 0)
    draw()
  }
  function draw() {
    if (!ticket) ticket = requestAnimationFrame(paint)
  }
  function paint() {
    ticket = 0
    const { g, state, colors, event, rankName } = get()
    if (!g || !w) return
    const ca = Math.cos(az),
      sa = Math.sin(az),
      ce = Math.cos(el),
      se = Math.sin(el)
    const roll = -0.32,
      cr = Math.cos(roll),
      sr = Math.sin(roll)
    const vec = ([x, y, z]) => {
      const u = x * ca - y * sa,
        v = (x * sa + y * ca) * se - z * ce
      return [u * cr - v * sr, u * sr + v * cr, (x * sa + y * ca) * ce + z * se]
    }
    const vs = geom.map(vec)
    const hx = Math.max(...vs.map((p) => Math.abs(p[0]))),
      hy = Math.max(...vs.map((p) => Math.abs(p[1])))
    unit = zoom * Math.min((w - 32) / (2 * hx + 1.7), (h - (w < 620 ? 98 : 87)) / (2 * hy + 1.5))
    const ox = w / 2 + panX,
      oy = h / 2 + panY + (w < 620 ? 17 : -6)
    const project = (v) => [v[0] * unit + ox, v[1] * unit + oy, v[2]]
    const pos = vs.map(project)
    const screen = (p) => project(vec(p))
    const line = (a, b, col, l = 1) => {
      c.beginPath()
      c.moveTo(a[0], a[1])
      c.lineTo(b[0], b[1])
      c.strokeStyle = col
      c.lineWidth = l
      c.stroke()
    }
    const poly = (pts, fill, edge, l = 1) => {
      c.beginPath()
      for (const p of pts) c.lineTo(p[0], p[1])
      c.closePath()
      if (fill) {
        c.fillStyle = fill
        c.fill()
      }
      if (edge) {
        c.lineWidth = l
        c.strokeStyle = edge
        c.stroke()
      }
    }
    const disc = (p, r, col) => {
      c.fillStyle = col
      c.beginPath()
      c.arc(p[0], p[1], r, 0, TAU)
      c.fill()
    }
    const glow = (p, r, col, amt) => {
      const bg = c.createRadialGradient(p[0], p[1], 0, p[0], p[1], r)
      bg.addColorStop(0, rgba(col, amt))
      bg.addColorStop(1, rgba(col, 0))
      c.fillStyle = bg
      c.fillRect(p[0] - r, p[1] - r, 2 * r, 2 * r)
    }
    const quad = (v, a, b) => [
      add(add(v, a), b),
      add(add(v, a, -1), b),
      add(add(v, a, -1), b, -1),
      add(add(v, a), b, -1),
    ]
    const tile = (v, a, b, n, clr, opacity = 1) => {
      const points = quad(v, a, b),
        top = points.map((p) => screen(add(p, n))),
        bottom = points.map(screen)
      c.globalAlpha = opacity
      poly(bottom, '#08111d', '#020b1499')
      for (let j = 0; j < 4; j++) {
        const k = (j + 1) % 4
        poly([top[j], top[k], bottom[k], bottom[j]], rgba(clr, 0.52), '#090e1844', 0.55)
      }
      const fill = c.createLinearGradient(top[0][0], top[0][1], top[2][0], top[2][1])
      fill.addColorStop(0, clr)
      fill.addColorStop(1, rgba(clr, 0.64))
      poly(top, fill, '#ffffff70', 0.75)
      if (unit > 12)
        poly(quad(add(v, n), mul(a, 0.73), mul(b, 0.73)).map(screen), null, '#09142450', 0.8)
      c.globalAlpha = 1
    }
    c.clearRect(0, 0, w, h)
    // Sparse ground plane and a fine technical drawing grid.
    c.fillStyle = '#a2c6ec1a'
    for (let x = (w % 27) / 2; x < w; x += 27)
      for (let y = (h % 27) / 2; y < h; y += 27) c.fillRect(x, y, 1, 1)
    for (let j = -23; j <= 23; j++) {
      const col = j % 5 ? '#7099c20b' : '#7099c214'
      line(screen([-30, j * 2, -9]), screen([30, j * 2, -9]), col)
      line(screen([j * 2, -30, -9]), screen([j * 2, 30, -9]), col)
    }
    const color = (s) => colors[g.teams[s]]
    const dim = (s) => (focus >= 0 && g.teams[s] !== focus) || (hover >= 0 && s !== hover)
    for (let f = 0; f < 6; f++) glow(pos[f * 90 + 42], unit * 5.3, color(f * 3 + 1), 0.085)
    glow([ox, oy], unit * 4, '#79caff', 0.15)
    hit = []
    labels = []
    const drawlist = []
    for (const [i, j] of map.edges) {
      if (j < 540) continue
      const a = pos[i],
        b = pos[j],
        hub = i >= 540
      const col = hub ? '#bce4fc' : color(Math.floor(i / 30))
      line(a, b, rgba(col, hub ? 0.48 : 0.34), hub ? 1.25 : 1.1)
      if (!hub) line(a, b, rgba(col, 0.07), 4)
    }
    for (let i = 540; i < 567; i++) {
      const p = pos[i]
      drawlist.push([
        p[2],
        () => {
          glow(p, unit * 0.5, '#7ecbff', 0.5)
          disc(p, Math.max(2, unit * 0.13), '#92cce9')
          disc(p, Math.max(1.3, unit * 0.08), '#f7ffff')
          if (state.owner[i] >= 0) {
            const s = state.owner[i]
            disc(p, unit * 0.32, '#081221')
            disc(p, unit * 0.26, color(s))
            hit.push([p, s, i])
          }
        },
      ])
    }
    for (let s = 0; s < 18; s++) {
      const f = Math.floor(s / 3),
        a = f % 3,
        b = (a + 1) % 3,
        n = (a + 2) % 3
      const d = axis(a, 1),
        u = axis(b, 1),
        normal = axis(n, vec(axis(n, 1))[2] < 0 ? -1 : 1)
      const middle = add(geom[s * 30 + 2], d, (f < 3 ? 1 : -1) * 2.6)
      const base = screen(middle),
        clr = color(s),
        muted = dim(s)
      const alpha = muted ? 0.19 : 1
      const pts = quad(middle, mul(d, 3.14), mul(u, 2.5)).map(screen)
      drawlist.push([
        base[2] - 0.12,
        () => {
          c.globalAlpha = alpha
          poly(pts, '#07111ec7', rgba(clr, 0.84), hover === s ? 2.4 : 1.35)
          poly(pts, rgba(clr, 0.105))
          const tail = add(middle, d, (f < 3 ? 1 : -1) * 3.12)
          line(screen(add(tail, u, -2.44)), screen(add(tail, u, 2.44)), clr, 2.8)
          for (let i = s * 30; i < s * 30 + 30; i++) {
            for (let k = 0; k < 2; k++) {
              const j = i + (k ? 5 : 1)
              if ((!k && i % 5 === 4) || (k && i % 30 >= 25)) continue
              const rail = k
                ? (i % 5 === 0 || i % 5 === 4) && i % 30 < 20
                : i % 30 < 5 || Math.floor((i % 30) / 5) === 4
              line(pos[i], pos[j], rgba(clr, rail ? 0.82 : 0.34), rail ? 1.75 : 1)
            }
            if (map.kind[i] === 1) {
              for (let t of [-6, -4, 4, 6]) line(pos[i], pos[i + t], rgba(clr, 0.38), 0.8)
              const corners = [
                add(geom[i], d, 0.34),
                add(geom[i], u, 0.32),
                add(geom[i], d, -0.34),
                add(geom[i], u, -0.32),
              ]
              poly(corners.map(screen), '#111f2d', rgba(clr, 0.9))
            } else disc(pos[i], 1.6, clr)
            hit.push([pos[i], s, i])
          }
          c.globalAlpha = 1
          const cells = Array.from({ length: 30 }, (_, k) => s * 30 + k).sort(
            (i, j) => vs[i][2] - vs[j][2],
          )
          for (let i of cells) {
            const owner = state.owner[i]
            if (owner < 0) continue
            const tileColor = color(owner)
            tile(geom[i], mul(d, 0.325), mul(u, 0.36), mul(normal, 0.19), tileColor, alpha)
            if (unit > 44 && !muted) {
              const p = screen(add(geom[i], normal, 0.18))
              c.font = 'bold 11px system-ui'
              c.textAlign = 'center'
              c.fillStyle = '#071522'
              c.fillText(rankName(i).slice(0, 1), p[0], p[1] + 4)
            }
          }
        },
      ])
    }
    drawlist.sort((a, b) => a[0] - b[0])
    drawlist.forEach((t) => t[1]())
    if (event?.path?.length) {
      const route = event.path.map((i) => pos[i])
      c.shadowColor = '#ffe9ad'
      c.shadowBlur = 8
      for (let i = 1; i < route.length; i++) line(route[i - 1], route[i], '#fff2bd', 2.5)
      for (const p of [route[0], route.at(-1)]) {
        disc(p, 5, '#ffec99')
        c.beginPath()
        c.arc(p[0], p[1], 9, 0, TAU)
        c.strokeStyle = '#fff5cbe0'
        c.lineWidth = 1.5
        c.stroke()
      }
      c.shadowBlur = 0
    }
    for (let f = 0; f < 6; f++) {
      const p = pos[f * 90 + 42],
        a = Math.atan2(p[1] - oy, p[0] - ox)
      const mobile = w < 620,
        wide = mobile ? 42 : 78
      let x = p[0] + Math.cos(a) * unit * 5.55,
        y = p[1] + Math.sin(a) * unit * 5.55
      if (zoom > 1.1) continue
      const cluster = pos.slice(f * 90, f * 90 + 90)
      const sign = p[0] < ox ? -1 : 1
      const edge = ox + sign * Math.max(...cluster.map((q) => sign * (q[0] - ox)))
      if (Math.abs(Math.cos(a)) > 0.85) {
        x = edge + sign * (wide / 2 + 13)
        if (x < wide / 2 + 8 || x > w - wide / 2 - 8) {
          y =
            p[1] < oy
              ? Math.min(...cluster.map((q) => q[1])) - 21
              : Math.max(...cluster.map((q) => q[1])) + 21
          x = p[0]
        }
      } else {
        x = edge + sign * (wide / 2 + 7)
        y = p[1] + Math.sin(a) * unit * 2.65
      }
      x = Math.min(w - wide / 2 - 8, Math.max(wide / 2 + 8, x))
      y = Math.min(h - 20, Math.max(18, y))
      const clr = color(f * 3 + 1)
      round(c, x - wide / 2, y - 12, wide, 24, 5)
      c.fillStyle = '#0c1723f5'
      c.fill()
      c.strokeStyle = rgba(clr, 0.52)
      c.lineWidth = 1
      c.stroke()
      c.font = '600 12px monospace'
      c.fillStyle = clr
      c.textAlign = 'center'
      const fmt = (n) => String(n).padStart(2, '0')
      c.fillText(map.faces[f] + (mobile ? '' : ' ' + fmt(3 * f) + '–' + fmt(3 * f + 2)), x, y + 4)
      labels.push([x, y, wide, f * 3 + 1])
    }
    if (w > 520)
      for (let i = 0; i < 3; i++) {
        const v = vec(axis(i, 1)),
          n = norm(v[0], v[1]) || 1
        const col = ['#ff8076', '#5ed9b1', '#73b6ff'][i],
          a = [60, h - 58],
          p = add(a, v, 28)
        line(a, p, col, 1.6)
        disc(p, 2.3, col)
        c.fillStyle = col
        c.font = '12px monospace'
        c.fillText('XYZ'[i], p[0] + (v[0] * 10) / n, p[1] + (v[1] * 10) / n + 4)
      }
  }
  let drag = null
  function find(x, y) {
    for (const [px, py, width, s] of labels)
      if (Math.abs(px - x) <= width / 2 && Math.abs(py - y) <= 12) return [s, -1]
    let result = null,
      best = Math.max(8, unit * 0.69)
    for (const [[px, py], s, i] of hit) {
      const dist = norm(px - x, py - y)
      if (dist < best) {
        best = dist
        result = [s, i]
      }
    }
    return result
  }
  const clear = () => {
    hover = -1
    tips.hidden = true
    draw()
  }
  canvas.onpointerdown = (e) => {
    drag = [e.clientX, e.clientY, az, el, panX, panY, e.shiftKey || e.button === 2]
    canvas.setPointerCapture(e.pointerId)
    clear()
  }
  canvas.onpointermove = (e) => {
    if (drag) {
      const [x, y, a, b, px, py, move] = drag
      if (move) {
        panX = px + e.clientX - x
        panY = py + e.clientY - y
      } else {
        az = a + (e.clientX - x) * 0.008
        el = Math.min(1.55, Math.max(-1.55, b + (e.clientY - y) * 0.008))
      }
      draw()
      return
    }
    const p = find(e.offsetX, e.offsetY)
    if (!p) {
      if (hover >= 0) clear()
      return
    }
    const [s, i] = p,
      { rankName, state } = get()
    if (hover !== s) {
      hover = s
      draw()
    }
    tips.textContent =
      String(s).padStart(2, '0') +
      ' 国 · ' +
      (i < 0 ? '点击查看中路' : '#' + i + ' ' + (state.owner[i] < 0 ? '空位' : rankName(i)))
    tips.hidden = false
    tips.style.left = Math.min(w - 175, e.offsetX + 14) + 'px'
    tips.style.top = Math.max(4, e.offsetY - 43) + 'px'
  }
  canvas.onpointerup = (e) => {
    if (drag && norm(e.clientX - drag[0], e.clientY - drag[1]) < 5) {
      const p = find(e.offsetX, e.offsetY)
      inspect(p ? p[0] : -1)
    }
    drag = null
  }
  canvas.onpointercancel = () => {
    drag = null
  }
  canvas.oncontextmenu = (e) => e.preventDefault()
  canvas.onpointerleave = clear
  const scale = (k) => {
    zoom = Math.max(0.55, Math.min(4.5, zoom * k))
    draw()
  }
  canvas.onwheel = (e) => {
    e.preventDefault()
    scale(Math.exp(-e.deltaY * 0.001))
    clear()
  }
  new ResizeObserver(resize).observe(canvas)
  reset()
  return {
    draw,
    reset,
    scale,
    focus: (t) => {
      focus = t
      draw()
    },
  }
}
