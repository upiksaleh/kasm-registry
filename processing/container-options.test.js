const assert = require('node:assert/strict')
const { test } = require('node:test')
const { applyContainer, appSandbox, readContainer } = require('../site/lib/container-options')

const docker = { run_config: { user: 'root', cap_add: ['SYS_ADMIN'], security_opt: ['apparmor=unconfined'], shm_size: '1g', environment: { TZ: 'UTC' } } }

test('leaves an entry alone until someone chooses an option', () => {
  const firefox = { friendly_name: 'Firefox' }
  assert.equal(applyContainer(firefox, readContainer(firefox)), firefox)
  assert.deepEqual(applyContainer(docker, readContainer(docker)), docker)
  assert.deepEqual(applyContainer(firefox, { seccomp: 'off', shm_size: '2g' }),
    { friendly_name: 'Firefox', run_config: { security_opt: ['seccomp=unconfined'], shm_size: '2g' } })
})

test('changes only the filter for system calls and reads it back', () => {
  for (const [seccomp, option] of [['apps', appSandbox], ['off', 'seccomp=unconfined']]) {
    const result = applyContainer(docker, { seccomp, shm_size: '' })
    assert.deepEqual(result.run_config.security_opt, ['apparmor=unconfined', option])
    assert.equal('shm_size' in result.run_config, false)
    assert.deepEqual(readContainer(result), { seccomp, shm_size: '' })
    assert.deepEqual(applyContainer(result, readContainer(docker)), docker)
  }
  const own = { run_config: { security_opt: ['seccomp={}'] } }
  assert.deepEqual(readContainer(own), { seccomp: 'custom', shm_size: '' })
  assert.deepEqual(applyContainer(own, readContainer(own)), own)
  assert.deepEqual(applyContainer(own, { seccomp: '', shm_size: '' }).run_config, {})
})

test('the filter for app sandboxes only adds namespaces to the one of Docker', () => {
  const { defaultAction, syscalls: [added, ...rest] } = JSON.parse(appSandbox.slice('seccomp='.length))
  assert.equal(defaultAction, 'SCMP_ACT_ERRNO')
  assert.deepEqual(added, { names: ['clone', 'unshare'], action: 'SCMP_ACT_ALLOW' })
  const open = rest.filter(({ action, includes }) => action === 'SCMP_ACT_ALLOW' && !includes?.caps).flatMap(({ names }) => names)
  for (const name of ['mount', 'setns', 'unshare', 'bpf', 'keyctl', 'userfaultfd', 'io_uring_setup']) assert.equal(open.includes(name), false, name)
})
