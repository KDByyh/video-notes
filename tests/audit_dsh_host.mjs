// Opt-in integration test with an installed DSH package and an isolated user skill root.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { createRequire } from 'node:module'
import os from 'node:os'
import path from 'node:path'
import { setTimeout as pause } from 'node:timers/promises'
import { pathToFileURL } from 'node:url'

if (process.argv.length !== 4) throw Error('Expected DSH_PACKAGE_ROOT VERIFIED_SKILL_DIR')
const req = createRequire(path.resolve(process.argv[2], 'package.json'))
const load = name => import(pathToFileURL(req.resolve('@deepseek-ai/' + name)))
const skill = path.resolve(process.argv[3])
delete process.env.DSH_BUNDLED_SKILL_DIR
const { Context } = await load('cordis')
const { SkillRegistry } = await load('dsh-skill')
const plugin = await load('dsh-skill-filesystem')
const ctx = new Context()
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'video-notes-dsh-'))
const skills = path.join(home, '.dsh', 'skills')
const target = path.join(skills, 'video-notes')
const dirs = ['学员 一', '学员 二'].map(name => path.join(home, name))

async function check(cwd, state) {
  const found = (await ctx.skills.list({cwd})).filter(s => s.name === 'video-notes')
  console.log(state, cwd, found.map(s => [s.name, s.source]))
  assert.equal(found.length, state === 'install' ? 1 : 0)
  if (!found.length) return
  const item = await ctx.skills.get('video-notes', {cwd})
  assert.equal(item.source, 'user-dsh')
  assert.equal(item.resourceBase.path, target)
  assert(item.content.includes('references/queue.md'))
  assert(fs.existsSync(path.join(item.resourceBase.path, 'scripts/runtime.sh')))
}

try {
  for (const dir of [skills, ...dirs]) fs.mkdirSync(dir, {recursive: true})
  ctx.plugin(SkillRegistry)
  ctx.plugin(plugin, {
    dshHome: path.dirname(skills),
    agentsHome: path.join(home, '.agents'),
    watch: true,
  })
  // Keep the same registry across changes to exercise its watcher and catalog cache.
  for (const state of ['before', 'install', 'remove']) {
    if (state === 'install') fs.cpSync(skill, target, {recursive: true})
    if (state === 'remove') fs.renameSync(target, path.join(home, 'inactive'))
    await pause(1600)
    for (const cwd of dirs) await check(cwd, state)
  }
} finally {
  await ctx.fiber.dispose()
  fs.rmSync(home, {recursive: true})
}
console.log('DSH PASS')
