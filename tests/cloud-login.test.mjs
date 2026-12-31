// Run with node --test tests/cloud-login.test.mjs. No Qt, browser or network.
import assert from 'node:assert/strict'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { test } from 'node:test'
import { build } from 'vite'
import vue from '@vitejs/plugin-vue'
import { createRenderer, nextTick } from 'vue'
import { createStore } from 'vuex'

async function loadPanel(t) {
  const dir = await mkdtemp(new URL('./.login-', import.meta.url))
  t.after(() => rm(dir, { recursive: true, force: true }))
  const [{ output }] = await build({
    configFile: false,
    logLevel: 'error',
    plugins: [vue()],
    build: {
      write: false,
      lib: { entry: 'src/components/CloudLogin.vue', formats: ['es'] },
      rolldownOptions: { external: ['vue', 'vuex', 'qrcode'] }
    }
  })
  const file = dir + '/panel.mjs'
  await writeFile(file, output.find(chunk => chunk.isEntry).code)
  return (await import(file)).default
}

// Render Vue's actual click handlers into plain objects.
function element(type) {
  return { type, children: [], props: {}, style: {} }
}
const renderer = createRenderer({
  createElement: element,
  createText: element,
  createComment: element,
  setElementText(node, text) { node.text = text },
  setText(node, text) { node.text = text },
  patchProp(node, key, prev, value) { node.props[key] = value },
  insert(node, parent) { node.parent = parent; parent.children.push(node) },
  remove(node) { node.parent.children = node.parent.children.filter(n => n !== node) },
  parentNode: node => node.parent,
  nextSibling: node => node.parent.children[node.parent.children.indexOf(node) + 1]
})

test('8821 stops automatic retries and lets the user request a new code', async t => {
  const panel = await loadPanel(t)
  const calls = []
  globalThis.window = { pyobject: {
    vue_start_cloud_login: () => calls.push('retry'),
    vue_cancel_cloud_login: () => calls.push('cancel')
  } }
  t.after(() => { delete globalThis.window })
  const store = createStore({
    state: { cloudLoginError: '拒绝（8821）', cloudLoginQr: '', cloudLoginStatus: '' },
    mutations: { updateCloudLoginQr(state, val) { state.cloudLoginError = val.error } }
  })
  const root = element('root')
  const app = renderer.createApp(panel).use(store)
  app.mount(root)
  const card = root.children[0].children[0]
  const button = text => card.children.find(n => n.type === 'button' && n.text === text)
  assert.deepEqual(calls, [])
  assert.ok(card.children.some(n => n.props.role === 'alert' && n.text.includes('8821')))
  assert.ok(store.state.cloudLoginError)
  button('重新扫码').props.onClick()
  assert.equal(calls.at(-1), 'retry')
  store.state.cloudLoginError = ''
  for (const [status, prompt] of [['loading', '获取'], ['waiting', '扫码'],
    ['confirm', '手机'], ['verifying', '确认登录结果']]) {
    store.state.cloudLoginStatus = status
    await nextTick()
    assert.ok(card.children.flatMap(n => n.children).some(n => n.props.role === 'status' && n.text.includes(prompt)))
    assert.equal(button('重新扫码'), undefined)
  }
  app.unmount()
  assert.equal(calls.at(-1), 'cancel')
})
