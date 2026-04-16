'use strict'

const $ = id => document.getElementById(id)
const rupees = amount => `₹${amount.toLocaleString('en-IN')}`

// Lists and answers stay in this browser. If storage is blocked, they last until the page is closed.
const memory = {}
function load (name, fallback) {
  try { return JSON.parse(localStorage.getItem(`vastra-${name}`)) ?? fallback } catch { return memory[name] ?? fallback }
}
function store (name, value) {
  memory[name] = value
  try { localStorage.setItem(`vastra-${name}`, JSON.stringify(value)) } catch { /* kept in memory above */ }
}
const has = (list, item) => load(list, []).some(other => other.id === item.id)

let shown = []
let ticket = 0
let toastTimer

function toast (message) {
  $('toast').textContent = message
  $('toast').classList.add('show')
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => $('toast').classList.remove('show'), 3000)
}

function element (tag, attributes = {}, ...children) {
  const node = Object.assign(document.createElement(tag), attributes)
  node.append(...children)
  return node
}

function toggle (list, item, added, removed) {
  const items = load(list, [])
  const without = items.filter(other => other.id !== item.id)
  const adding = without.length === items.length
  const { score, reasons, ...kept } = item
  store(list, adding ? [{ ...kept, on: new Date().toLocaleDateString('en-CA') }, ...items] : without)
  toast(adding ? added : removed)
  drawLists()
  draw($('results'), shown, item => item.reasons)
}

function card (item, notes = []) {
  const saved = has('saved', item)
  const bought = has('bought', item)
  const picture = element('img', { src: item.image, alt: '', loading: 'lazy', referrerPolicy: 'no-referrer' })
  picture.addEventListener('error', () => picture.remove())
  return element('article', { className: 'item' },
    element('div', { className: 'mirror' }, picture),
    element('h3', {}, item.name),
    element('p', { className: 'price' }, rupees(item.price)),
    element('p', { className: 'facts' }, `${item.shop}, rated ${item.rating} of 5, about ${item.days} days`),
    element('ul', { className: 'why' }, ...notes.map(note => element('li', {}, note))),
    element('div', { className: 'actions' },
      element('a', { href: item.link, target: '_blank', rel: 'noopener noreferrer' }, `See it on ${item.shop}`),
      element('button', { type: 'button', onclick: () => toggle('saved', item, 'Saved', 'No longer saved') }, saved ? 'Unsave' : 'Save'),
      element('button', { type: 'button', onclick: () => toggle('bought', item, 'Added to what you bought', 'Removed from what you bought') }, bought ? 'Not bought' : 'I bought this')))
}

function draw (place, items, notes, empty) {
  place.replaceChildren(...(items.length ? items.map(item => card(item, notes?.(item))) : [element('p', { className: 'empty' }, empty ?? '')]))
}

function drawLists () {
  const saved = load('saved', [])
  const bought = load('bought', [])
  $('saved-count').textContent = saved.length || ''
  $('bought-count').textContent = bought.length || ''
  draw($('saved'), saved, null, 'Nothing saved yet. Use “Save” under an outfit to keep it here.')
  draw($('bought'), bought, item => [`Added on ${new Date(`${item.on}T00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}`],
    'Nothing here yet. Use “I bought this” under an outfit to keep track of what you spend.')

  const byShop = {}
  for (const item of bought) byShop[item.shop] = (byShop[item.shop] ?? 0) + item.price
  const total = bought.reduce((sum, item) => sum + item.price, 0)
  $('spent').textContent = bought.length ? `${rupees(total)} on ${bought.length} ${bought.length === 1 ? 'item' : 'items'}, at the prices listed here.` : ''
  const most = Math.max(...Object.values(byShop), 1)
  $('by-shop').replaceChildren(...Object.entries(byShop).sort((a, b) => b[1] - a[1]).map(([shop, amount]) => {
    const bar = element('i')
    bar.style.width = `${amount / most * 100}%`
    return element('dd', {}, element('span', {}, shop), bar, element('b', {}, rupees(amount)))
  }))
}

function answers () {
  const form = new FormData($('ask'))
  return {
    occasion: form.get('occasion'),
    wearer: form.get('wearer'),
    budget: Number(form.get('budget')),
    colours: form.getAll('colours'),
    garments: form.getAll('garments'),
    sort: $('sort').value
  }
}

async function ask (url, options) {
  const mine = ++ticket
  try {
    const response = await fetch(url, options)
    const answer = await response.json()
    if (mine !== ticket) return null // a newer question is on its way
    if (response.ok) return answer
    $('find-title').textContent = answer.error
  } catch {
    if (mine === ticket) $('find-title').textContent = 'The server is not answering. Try again in a moment.'
  }
  return null
}

async function find () {
  const question = answers()
  store('answers', question)
  $('search').reset()
  const answer = await ask('/api/recommend', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(question) })
  if (!answer) return
  shown = answer.items
  $('find-title').textContent = answer.within_budget
    ? `${shown.length} ${shown.length === 1 ? 'idea' : 'ideas'} within ${rupees(question.budget)}`
    : `Nothing within ${rupees(question.budget)}. These come closest.`
  draw($('results'), shown, item => item.reasons)
}

async function search () {
  const text = new FormData($('search')).get('q').trim()
  if (!text) return find()
  const answer = await ask(`/api/search?q=${encodeURIComponent(text)}`)
  if (!answer) return
  shown = answer.items
  $('find-title').textContent = shown.length ? `${shown.length} for “${text}”` : `Nothing for “${text}”`
  draw($('results'), shown, null, 'Try a colour, a garment or a shop, such as “blue kurta”.')
}

function openPage () {
  const page = ['saved', 'bought'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'find'
  for (const part of document.querySelectorAll('[data-page]')) part.hidden = part.dataset.page !== page
  for (const link of document.querySelectorAll('nav a')) link.toggleAttribute('aria-current', link.hash === `#${page}`)
}

function restore () {
  const saved = load('answers', null)
  if (!saved) return
  const form = $('ask')
  for (const name of ['occasion', 'wearer', 'budget']) if (saved[name]) form.elements[name].value = saved[name]
  for (const box of form.querySelectorAll('[type=checkbox]')) box.checked = Boolean(saved[box.name]?.includes(box.value))
  $('sort').value = saved.sort ?? 'match'
}

let timer
const soon = action => { clearTimeout(timer); timer = setTimeout(action, 250) }
$('ask').addEventListener('input', () => soon(find))
$('ask').addEventListener('submit', event => { event.preventDefault(); find() })
$('sort').addEventListener('change', find)
$('search').addEventListener('input', () => soon(search))
$('search').addEventListener('submit', event => { event.preventDefault(); search() })
addEventListener('hashchange', openPage)

restore()
openPage()
drawLists()
find()
