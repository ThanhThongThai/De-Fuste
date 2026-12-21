// Run with node --test tests/capacity_periods.test.cjs. No browser or network needed.
const test = require('node:test')
const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const vm = require('node:vm')
const source = readFileSync(join(__dirname, '../static/capacity.js'), 'utf8')
const message = 'Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.'

// Execute the production renderer and both button paths with an isolated form and transport.
function setup() {
  const error = { textContent: '' }, calls = [], events = {}
  const dialog = { classList: { add() {} }, open: false }
  const input = {
    type: 'number', name: 'periods', value: '1',
    get valueAsNumber() { return this.value === '' ? NaN : Number(this.value) },
    setCustomValidity(msg) { this.validationMessage = msg },
    setAttribute(name, value) { this[name] = value },
    closest() { return { scrollIntoView() {} } },
    focus() { this.focused = true },
    addEventListener(key, fn) { events[key] = fn }
  }
  const form = input.form = {
    dataset: {}, elements: { periods: input }, isConnected: true,
    addEventListener(key, fn) { events[key] = fn },
    querySelector: key => key === '#cpPeriodsError' ? error : null,
    querySelectorAll: key => key === '.cpGrid [name]' ? [input] : [],
    reportValidity: () => true // Even without native validation, invalid values must never be sent.
  }
  const context = {
    fmtDate: String, cash: String, esc: String, btn: () => '', loading: false,
    S: { c: { id: 'SME0009' } },
    $: key => ({ '#overlay dialog': dialog, '#cpForm': form })[key],
    show: (_, html) => { context.html = html },
    post: async (url, body) => { calls.push({ url, body }); return { id: 'other' } },
    requestError: err => err.message, AbortSignal
  }
  vm.runInNewContext(source, context)
  context.cpRender({ terms: { periods: 1, old: [] }, products: [], plans: [], warnings: [] }, 'schedule')
  const html = context.html
  const tag = html.match(/<input [^>]*name="periods"[^>]*>/)[0]
  for (const attr of ['min', 'max']) input[attr] = tag.match(new RegExp(attr + '="(\\d+)"'))[1]
  return { input, form, html, tag, context, calls, events, error }
}

test('BR-10b connects the required integer field to its accessible inline error', () => {
  const { tag, html } = setup()
  assert.match(html, /<label for="cpPeriods">Số kỳ chia đều gốc<\/label>/)
  for (const attr of ['id="cpPeriods"', 'type="number"', 'min="1"', 'max="6"', 'step="1"', 'required',
                      'aria-describedby="cpPeriodsError"']) assert.ok(tag.includes(attr))
  assert.match(html, /id="cpPeriodsError"[^>]*role="alert"/)
})

for (const action of ['cpRun', 'cpSave']) {
  test(action + ' blocks invalid values, retains edits and accepts both limits', async () => {
    const { context, input, calls, error, events } = setup()
    for (const value of ['0', '7', '', '1.5', '-1']) {
      input.value = value
      input.focused = false
      events.input({ target: input })
      await context.cpAction(action)
      assert.equal(input.value, value)
      assert.equal(calls.length, 0)
      assert.equal(input.focused, true)
      assert.equal(input['aria-invalid'], 'true')
      assert.equal(input.validationMessage, message)
      assert.equal(error.textContent, message)
    }
    for (const value of ['1', '6']) {
      input.value = value
      events.input({ target: input })
      assert.equal(input['aria-invalid'], 'false')
      assert.equal(error.textContent, '')
      assert.equal(input.validationMessage, '')
      await context.cpAction(action)
      const { url, body } = calls.shift()
      assert.equal(url, 'capacity')
      assert.equal(body.terms.periods, Number(value))
      assert.equal(body.save, action === 'cpSave')
    }
  })
}

test('Enter suppresses implicit reset and the native English validation popup', () => {
  const { input, form, events, error, calls } = setup()
  input.value = '7'
  let keyCancelled = false, popupCancelled = false
  form.requestSubmit = () => events.invalid({ preventDefault() { popupCancelled = true } })
  events.keydown({ key: 'Enter', target: input, preventDefault() { keyCancelled = true } })
  assert.ok(keyCancelled && popupCancelled && input.focused)
  assert.equal(error.textContent, message)
  assert.equal(calls.length, 0)
})

test('server field errors attach to the submitted value only', async () => {
  const { input, context, error } = setup()
  const reject = () => { throw Object.assign(Error(message), { status: 422, field: 'terms.periods' }) }
  context.post = reject
  await context.cpAction('cpSave')
  assert.ok(input.focused)
  assert.equal(error.textContent, message)
  context.post = () => { input.value = '6'; reject() }
  await context.cpAction('cpRun')
  assert.equal(error.textContent, '')
})
