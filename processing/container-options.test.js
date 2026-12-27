const assert = require('node:assert/strict')
const { test } = require('node:test')
const { applyContainer, readContainer } = require('../site/lib/container-options')

const docker = { run_config: { user: 'root', cap_add: ['SYS_ADMIN'], security_opt: ['apparmor=unconfined'], shm_size: '1g', environment: { TZ: 'UTC' } } }

test('leaves an entry alone until someone chooses an option', () => {
  const firefox = { friendly_name: 'Firefox' }
  assert.equal(applyContainer(firefox, readContainer(firefox)), firefox)
  assert.deepEqual(applyContainer(docker, readContainer(docker)), docker)
  assert.deepEqual(applyContainer(firefox, { seccomp: 'off', shm_size: '2g' }),
    { friendly_name: 'Firefox', run_config: { security_opt: ['seccomp=unconfined'], shm_size: '2g' } })
})

test('changes only the filter for system calls and reads it back', () => {
  const result = applyContainer(docker, { seccomp: 'off', shm_size: '' })
  assert.deepEqual(result.run_config.security_opt, ['apparmor=unconfined', 'seccomp=unconfined'])
  assert.equal('shm_size' in result.run_config, false)
  assert.deepEqual(readContainer(result), { seccomp: 'off', shm_size: '' })
  assert.deepEqual(applyContainer(result, readContainer(docker)), docker)
  const own = { run_config: { security_opt: ['seccomp={}'] } }
  assert.deepEqual(readContainer(own), { seccomp: 'custom', shm_size: '' })
  assert.deepEqual(applyContainer(own, readContainer(own)), own)
  assert.deepEqual(applyContainer(own, { seccomp: '', shm_size: '' }).run_config, {})
})
