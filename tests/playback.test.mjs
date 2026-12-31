import assert from 'node:assert/strict'
import { test, mock, before } from 'node:test'
import { loadPanel } from './load-panel.mjs'

// Exercise the panel's playback controls without a browser, audio device or account.
let panel
before(async t => { panel = await loadPanel(t, 'Panel') })

function fixture() {
  const player = { paused: true, load: mock.fn(), pause: mock.fn(), play: mock.fn(async () => {}) }
  return {
    ...panel.data(), ...panel.methods,
    $refs: { player }, $nextTick: cb => queueMicrotask(cb)
  }
}

test('play during an uncached selection cannot restart the previous track', async () => {
  const vm = fixture()
  vm.playAudioSource('file:///previous.mp3')
  vm.playAudioSource(undefined)
  vm.togglePlayStatus()
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(vm.$refs.player.play.mock.callCount(), 0)
  assert.equal(vm.playIcon, 'play-circle')
  vm.cloudUpdateTrackAudioSource('file:///cached.mp3')
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(vm.$refs.player.play.mock.callCount(), 1)
  assert.equal(vm.playIcon, 'pause-circle')
})

test('a blocked start returns to a playable state and permits manual retry', async () => {
  const vm = fixture()
  vm.$refs.player.play.mock.mockImplementationOnce(async () => { throw new Error('blocked') })
  vm.cloudUpdateTrackAudioSource('file:///cached.mp3')
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(vm.playIcon, 'play-circle')
  vm.togglePlayStatus()
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(vm.playIcon, 'pause-circle')
})

test('a late rejection cannot pause a new selection', async () => {
  const vm = fixture()
  const first = Promise.withResolvers()
  vm.$refs.player.play.mock.mockImplementationOnce(() => first.promise)
  vm.playAudioSource('file:///old.mp3')
  await new Promise(resolve => setImmediate(resolve))
  vm.playAudioSource('file:///new.mp3')
  await new Promise(resolve => setImmediate(resolve))
  first.reject(new Error('old source'))
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(vm.playIcon, 'pause-circle')
})
