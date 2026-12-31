import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { build } from 'vite'
import vue from '@vitejs/plugin-vue'

export async function loadPanel(t, name) {
  const dir = await mkdtemp(new URL('./.login-', import.meta.url))
  t.after(() => rm(dir, { recursive: true, force: true }))
  const [{ output }] = await build({
    configFile: false,
    logLevel: 'error',
    plugins: [vue()],
    build: {
      write: false,
      lib: { entry: `src/components/${name}.vue`, formats: ['es'] },
      rolldownOptions: { external: ['vue', 'vuex', 'qrcode', 'audiomotion-analyzer'] }
    }
  })
  const file = dir + '/panel.mjs'
  await writeFile(file, output.find(chunk => chunk.isEntry).code)
  return (await import(file)).default
}
