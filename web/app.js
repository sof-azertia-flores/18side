import { battlefield } from './board.js'
const $ = (id) => document.getElementById(id)
const paths = {
  cube: 'M12 2 3 7v10l9 5 9-5V7z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5',
  book: 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
  plus: 'M12 5v14M5 12h14',
  minus: 'M5 12h14',
  close: 'M6 6l12 12M18 6 6 18',
  eye: 'M2 12Q12-4 22 12 12 28 2 12ZM15 12a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
  down: 'M6 9l6 6 6-6',
  layers: 'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  mouse: 'M5 9a7 7 0 0 1 14 0v6a7 7 0 0 1-14 0zM12 6v4',
  focus: 'M3 9V4h5m8 0h5v5m0 6v5h-5M8 20H3v-5M16 12a4 4 0 1 0-8 0 4 4 0 0 0 8 0',
  full: 'M3 9V3h6m6 0h6v6m0 6v6h-6M9 21H3v-6',
  prev: 'M15 6l-6 6 6 6',
  next: 'M9 6l6 6-6 6',
  first: 'M6 5v14M18 5l-9 7 9 7z',
  last: 'M18 5v14M6 5l9 7-9 7z',
  play: 'M7 4v16l13-8z',
  pause: 'M7 5h3v14H7zM14 5h3v14h-3z',
  record: 'M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1',
  download: 'M12 3v12M7 10l5 5 5-5M4 15v5h16v-5',
  upload: 'M12 15V3M7 8l5-5 5 5M4 15v5h16v-5',
  bolt: 'M14 2 4 14h7l-1 8 10-13h-7z',
}
const icon = (k) =>
  '<svg viewBox="0 0 24 24" fill="' +
  (['play', 'pause'].includes(k) ? 'currentColor' : 'none') +
  '" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  paths[k] +
  '"/></svg>'
document.querySelectorAll('[data-i]').forEach((i) => (i.innerHTML = icon(i.dataset.i)))
const colors = ['#4bc1ff', '#ff8465', '#54dfab', '#b191ff', '#ffc459', '#f47ab5']
const names = [
  '空',
  '工兵',
  '排长',
  '连长',
  '营长',
  '团长',
  '旅长',
  '师长',
  '军长',
  '司令',
  '炸弹',
  '地雷',
  '军旗',
]
const modes = {
  face: ['6 阵营 × 3 国', '同面联军'],
  cross: ['6 阵营 × 3 国', '跨面交错联军'],
  axis: ['3 阵营 × 6 国', '三轴循环'],
  inverse: ['2 阵营 × 9 国', '中心反演'],
}
const labels = ['', '行军', '攻胜', '守胜', '同灭', '困毙', '违规']
const endText = { quiet: '连续 180 手无战斗', limit: '达到手数上限', empty: '全员出局' }
const fmt = (n) => String(n).padStart(2, '0')
const team = (t) => 'ABCDEF'[t] + ' 阵营'
const botName = (n) => (n === 'weak' ? '初级陪练' : n === 'strong' ? '高级陪练' : n)
const pos = (s) => map.faces[Math.floor(s / 3)] + ' ' + ['负侧', '中路', '正侧'][s % 3]
let g,
  map,
  board,
  state,
  turn = 0,
  pick = -1,
  timer = null,
  cache = []
const rankName = (i) => {
  const who = state.owner[i],
    v = Number($('view').value)
  return who === -1 ||
    v < 0 ||
    g.teams[v] === g.teams[who] ||
    (state.rank[i] === 12 && state.reveal & (1 << who))
    ? names[state.rank[i]]
    : '暗棋'
}
function initial() {
  const rank = g.setup.flat().concat(Array(27).fill(0))
  return {
    rank,
    owner: rank.map((k, i) => (k ? Math.floor(i / 30) : -1)),
    alive: g.players.map((p) => !p.error),
    reveal: 0,
  }
}
function snapshot(n) {
  const k = Math.floor(n / 40)
  if (!cache[k]) cache[k] = advance(structuredClone(snapshot((k - 1) * 40)), (k - 1) * 40, k * 40)
  return advance(structuredClone(cache[k]), k * 40, n)
}
function advance(st, start, end) {
  for (let j = start; j < end; ++j) {
    const { s, src, dst, out, reveal, result } = g.events[j]
    const { owner, rank } = st
    if (src >= 0) {
      if (result <= 2) {
        owner[dst] = s
        rank[dst] = rank[src]
      }
      if (result === 4) {
        owner[dst] = -1
        rank[dst] = 0
      }
      owner[src] = -1
      rank[src] = 0
    }
    if (out >= 0) {
      st.alive[out] = false
      owner.forEach((v, i) => {
        if (v === out) {
          owner[i] = -1
          rank[i] = 0
        }
      })
    }
    st.reveal |= reveal
  }
  return st
}
function detail(s) {
  pick = s
  const d = $('detail')
  d.hidden = s < 0
  if (s < 0) return
  d.innerHTML =
    '<h2><span></span><button title="上一个国家">' +
    icon('prev') +
    '</button><button title="下一个国家">' +
    icon('next') +
    '</button><button title="关闭">' +
    icon('close') +
    '</button></h2><p></p><div class="grid"></div><p></p>'
  d.querySelector('span').textContent = fmt(s) + ' 国 · ' + pos(s)
  const [prev, next, close] = d.querySelectorAll('button')
  prev.onclick = () => detail((s + 17) % 18)
  next.onclick = () => detail((s + 1) % 18)
  close.onclick = () => detail(-1)
  const p = g.players[s]
  d.querySelector('p').textContent =
    team(g.teams[s]) + '　' + botName(p.name) + (state.alive[s] ? '' : ' · 已出局')
  for (let j = 0; j < 30; j++) {
    const i = s * 30 + j,
      owner = state.owner[i],
      cell = document.createElement('div')
    cell.className = 'cell' + (owner >= 0 ? ' piece' : '')
    cell.style.setProperty('--c', colors[g.teams[owner]])
    cell.textContent = owner < 0 ? ['·', '行营', '本营'][map.kind[i]] : rankName(i)
    cell.title = '#' + i + '　(' + map.xyz[i].join(', ') + ') ' + (owner >= 0 ? fmt(owner) + ' 国' : '')
    d.querySelector('.grid').append(cell)
  }
  d.lastChild.textContent = p.error || '上方为前线 · 布阵 Fuel ' + p.fuel.toLocaleString()
}
function roster() {
  $('survivors').textContent = state.alive.filter(Boolean).length + ' / 18 国存活'
  const groups = []
  for (let s = 0; s < 18; s++) (groups[g.teams[s]] ??= []).push(s)
  $('teams').replaceChildren()
  groups.forEach((seats, t) => {
    const row = document.createElement('div')
    row.className = 'team'
    row.style.setProperty('--c', colors[t])
    const n = state.owner.filter((s) => g.teams[s] === t).length
    row.innerHTML =
      '<div class="teamName"><span class="swatch"></span>' +
      team(t) +
      '</div><div class="chairs"></div><div class="count" title="剩余棋子 / 初始棋子">' +
      n +
      '<span>/' +
      seats.length * 25 +
      '</span></div>'
    for (const s of seats) {
      const b = document.createElement('button')
      b.className = 'badge' + (state.alive[s] ? '' : ' dead')
      b.textContent = fmt(s)
      b.title = pos(s) + ' · ' + botName(g.players[s].name)
      b.onclick = (e) => {
        e.stopPropagation()
        detail(s)
      }
      row.children[1].append(b)
    }
    row.onmouseenter = () => board.focus(t)
    row.onmouseleave = () => board.focus(-1)
    row.onclick = () => detail(seats[0])
    $('teams').append(row)
  })
}
function log() {
  const list = $('log')
  list.replaceChildren()
  function insert(n, e) {
    const b = document.createElement('button')
    b.className = 'entry' + (n === turn ? ' selected' : '')
    const act = e.out >= 0 && e.dst >= 0 ? '夺旗' : labels[e.result]
    b.style.setProperty('--c', colors[g.teams[e.s]])
    b.style.setProperty('--a', ['', '', '#5be0bc', '#ff947c', '#ffc46e', '#ff947c', '#ff947c'][e.result])
    b.innerHTML = '<span></span><strong></strong><span class="turn"></span><span class="action"></span>'
    const [num, who, move, res] = b.children
    num.textContent = String(n).padStart(3, '0')
    who.textContent = fmt(e.s) + ' 国'
    move.textContent = e.src < 0 ? e.error || '无棋可走' : '#' + e.src + ' → #' + e.dst
    res.textContent = act
    b.title = e.error || '途经 ' + e.path.join(' → ') + '　' + e.fuel.toLocaleString() + ' Fuel'
    b.onclick = () => go(n)
    list.append(b)
  }
  if (!turn) {
    g.players.forEach((p, s) =>
      insert(0, { s, src: -1, result: p.error ? 6 : 1, error: p.error || '布阵完成' }),
    )
    for (const b of list.children) {
      b.classList.remove('selected')
      if (b.lastChild.textContent === '行军') b.lastChild.textContent = '布阵'
    }
  } else for (let i = turn; i > Math.max(0, turn - 150); i--) insert(i, g.events[i - 1])
  list.scrollTop = 0
}
function show(n) {
  turn = Math.max(0, Math.min(g.events.length, n))
  state = snapshot(turn)
  const e = g.events[turn - 1]
  $('step').textContent = turn
  $('scrub').value = turn
  $('scrub').style.setProperty('--p', (100 * turn) / Math.max(1, g.events.length) + '%')
  $('fuel').textContent = e ? e.fuel.toLocaleString() : '—'
  $('finish').hidden = turn < g.events.length
  $('finish').textContent = g.winner >= 0 ? team(g.winner) + ' 获胜' : '和局 · ' + endText[g.reason]
  if (turn === g.events.length) stop()
  $('first').disabled = $('prev').disabled = !turn
  $('next').disabled = $('last').disabled = turn === g.events.length
  roster()
  log()
  detail(pick)
  board.draw()
}
function stop() {
  clearInterval(timer)
  timer = null
  $('play').innerHTML = icon('play')
}
function go(t) {
  stop()
  show(t)
}
function toggle() {
  if (timer) return stop()
  if (!g.events.length) return
  if (turn === g.events.length) show(0)
  $('play').innerHTML = icon('pause')
  timer = setInterval(() => show(turn + 1), 800 / parseFloat($('speed').value))
}
function load(r, tag, n) {
  if (
    !r ||
    r.version !== 1 ||
    !Object.hasOwn(modes, r.mode) ||
    !Number.isInteger(r.seed) ||
    !Array.isArray(r.events) ||
    r.events.length > 10000 ||
    !Array.isArray(r.players) ||
    r.players.length !== 18 ||
    r.players.some((p) => !p || typeof p.name !== 'string' || !Number.isInteger(p.fuel)) ||
    !Array.isArray(r.setup) ||
    r.setup.length !== 18 ||
    r.setup.some(
      (row) =>
        !Array.isArray(row) ||
        row.length !== 30 ||
        row.some((k) => !Number.isInteger(k) || k < 0 || k > 12),
    ) ||
    JSON.stringify(r.teams) !== JSON.stringify(map.teams[r.mode]) ||
    r.events.some(
      (e) =>
        !e ||
        ![e.s, e.src, e.dst, e.out, e.fuel, e.result].every(Number.isInteger) ||
        e.s < 0 ||
        e.s > 17 ||
        e.src < -1 ||
        e.src >= 567 ||
        e.dst < -1 ||
        e.dst >= 567 ||
        !Array.isArray(e.path) ||
        e.path.length > 567 ||
        e.path.some((i) => !Number.isInteger(i) || i < 0 || i >= 567),
    )
  )
    throw Error('回放格式有误，需要 ABI v1 对局 JSON')
  g = r
  cache = [initial()]
  pick = -1
  $('matchTag').textContent = tag
  $('seed').textContent = g.seed
  $('mode').textContent = modes[r.mode][0]
  $('variant').textContent = modes[r.mode][1]
  $('total').textContent = $('scrub').max = g.events.length
  $('view').value = '-1'
  board.focus(-1)
  board.reset()
  go(n)
}
const custom = [],
  seats = Array(18).fill('weak')
function configure(reset = false) {
  const teams = map.teams[$('format').value]
  const choices = [
    ['初级陪练', 'weak'],
    ['高级陪练', 'strong'],
    ...custom.map((m, i) => [m.name, String(i)]),
  ]
  function dropdown(key, onchange, mixed = false) {
    const sel = document.createElement('select')
    if (mixed) {
      sel.add(new Option('混合策略', 'mix'))
      sel.options[0].disabled = true
    }
    choices.forEach(([name, id]) => sel.add(new Option(name, id)))
    sel.value = key
    sel.onchange = () => onchange(sel.value)
    return sel
  }
  $('lineup').replaceChildren()
  for (let t = 0; t <= Math.max(...teams); t++) {
    const row = document.createElement('details'),
      head = document.createElement('summary')
    head.style.setProperty('--c', colors[t])
    const ids = teams.flatMap((a, i) => (a === t ? [i] : []))
    if (reset) ids.forEach((s) => (seats[s] = t === 0 ? 'strong' : 'weak'))
    const key = ids.every((s) => seats[s] === seats[ids[0]]) ? seats[ids[0]] : 'mix'
    const select = dropdown(
      key,
      (k) => {
        ids.forEach((s) => (seats[s] = k))
        configure()
      },
      true,
    )
    head.innerHTML = '<span>' + team(t) + '</span>　' + ids.length + ' 国'
    head.append(select)
    row.append(head)
    ids.forEach((s) => {
      const sub = document.createElement('div')
      sub.className = 'seat'
      sub.textContent = fmt(s) + ' 国　' + pos(s)
      sub.append(
        dropdown(seats[s], (k) => {
          seats[s] = k
          select.value = ids.every((i) => seats[i] === k) ? k : 'mix'
        }),
      )
      row.append(sub)
    })
    $('lineup').append(row)
  }
}
$('files').onchange = async (e) => {
  try {
    for (const f of e.target.files) {
      if (f.size > 4194304 || custom.length >= 18) throw Error('每个模块上限 4 MiB，最多加载 18 个模块')
      const bytes = new Uint8Array(await f.arrayBuffer())
      if (bytes[0] !== 0 || bytes[1] !== 97 || bytes[2] !== 115 || bytes[3] !== 109)
        throw Error('请选择 .wasm 二进制文件')
      let str = ''
      for (let i = 0; i < bytes.length; i += 8192)
        str += String.fromCharCode(...bytes.subarray(i, i + 8192))
      custom.push({ name: f.name, data: btoa(str) })
    }
    $('msg').textContent = '已加载，可从各阵营的策略下拉框中选择。'
  } catch (err) {
    $('msg').textContent = err.message
  }
  configure()
  e.target.value = ''
}
$('form').onsubmit = async (e) => {
  e.preventDefault()
  $('msg').textContent = ''
  $('start').disabled = true
  $('start').textContent = '对战中…'
  try {
    const res = await fetch('/api/play', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        custom,
        seats,
        mode: $('format').value,
        seed: Number($('seedIn').value),
        limit: Number($('limit').value),
      }),
    })
    const r = await res.json()
    if (!res.ok) throw Error(r.error || '无法完成对局')
    load(r, '测试对局', 0)
    $('config').close()
  } catch (err) {
    $('msg').textContent = err.message
  } finally {
    $('start').disabled = false
    $('start').innerHTML = icon('play') + '运行对局'
  }
}
$('new').onclick = () => {
  stop()
  $('config').showModal()
}
$('docs').onclick = () => {
  stop()
  $('guide').showModal()
}
$('home').onclick = () => {
  board.reset()
  detail(-1)
}
document.querySelectorAll('.close').forEach((b) => (b.onclick = () => b.closest('dialog').close()))
$('format').onchange = () => configure(true)
$('add').onclick = () => $('files').click()
$('view').add(new Option('全知视角', '-1'))
for (let s = 0; s < 18; s++) $('view').add(new Option(fmt(s) + ' 国视角', s))
$('view').onchange = () => {
  detail(pick)
  board.draw()
}
for (const [k, v] of Object.entries(modes)) $('format').add(new Option(v.join(' · '), k))
$('zoomIn').onclick = () => board.scale(1.22)
$('zoomOut').onclick = () => board.scale(1 / 1.22)
$('reset').onclick = () => board.reset()
$('full').onclick = () =>
  document.fullscreenElement ? document.exitFullscreen() : $('stage').requestFullscreen()
$('first').onclick = () => go(0)
$('last').onclick = () => go(g.events.length)
$('next').onclick = () => go(turn + 1)
$('prev').onclick = () => go(turn - 1)
$('scrub').oninput = (e) => go(+e.target.value)
$('play').onclick = toggle
$('speed').onchange = () => {
  if (timer) {
    stop()
    toggle()
  }
}
$('save').onclick = () => {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([JSON.stringify(g)], { type: 'application/json' }))
  a.download = 'junqi-' + g.mode + '-' + g.seed + '.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}
$('import').onclick = () => $('replay').click()
$('replay').onchange = async (e) => {
  try {
    load(JSON.parse(await e.target.files[0].text()), '导入回放', 0)
  } catch (err) {
    alert(err.message)
  }
  e.target.value = ''
}
document.onkeydown = (e) => {
  if (!g || document.querySelector('dialog[open]') || e.target.matches('select,input,button')) return
  if (e.code === 'Space') {
    e.preventDefault()
    toggle()
  }
  if (e.key === 'ArrowRight') go(turn + 1)
  if (e.key === 'ArrowLeft') go(turn - 1)
}
try {
  const json = (url) => fetch(url).then((r) => r.json())
  const [m, r] = await Promise.all([json('/api/map'), json('/api/demo')])
  map = m
  board = battlefield(
    $('board'),
    map,
    () => ({ g, state, colors, event: g.events[turn - 1], rankName }),
    detail,
  )
  configure(true)
  load(r, '示例对局', 18)
  $('loading').hidden = true
} catch (err) {
  $('loading').textContent = '对局加载失败，请刷新重试'
  console.error(err)
}
