// Validate handoff data without installing dependencies or loading any hardware tools.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const root = path.dirname(__dirname)
const read = file => fs.readFileSync(path.resolve(__dirname, file), 'utf8')
const spec = JSON.parse(read('spec.json'))
function near(a,b) { assert.ok(Math.abs(a-b)<1e-6,`${a} != ${b}`) }
const sum = obj => Object.values(obj).reduce((a,b)=>a+b,0)
const {layoutAssumptionsMm:m, targetsMm:t, previewChecksMm:p} = spec
const boardTop=m.supportPad+m.floor+m.underBoard+m.board[2]
near(m.transmitter.topY-m.transmitter.thickness-boardTop-m.correctionCoil.height,p.axial)
near(m.correctionCoil.radiusToCenter-(m.correctionCoil.od+m.transmitter.od)/2,p.radial)
near(m.transmitter.topY+m.lid+m.landingPad,t.base[2])
near(t.base[2],p.deck)
near(m.lid,p.top)
near(t.air,p.air)
near(t.podBottomY-t.base[2],t.air)
near(t.podBottomY-m.transmitter.topY,7.8)
near(sum(spec.payloadBudgetG),spec.massTargetG)
near(sum(spec.powerBudgetW),spec.receiverTargetW)
const costs = read('bom.csv').trim().split(/\r?\n/).slice(1).map(s=>s.split(','))
for(const row of costs) assert.equal(row.length,5)
for(const i of [0,1]) near(costs.reduce((s,r)=>s+Number(r[2+i]),0),spec.prototypeBudgetCny[i])
console.log(`R2: deck ${p.deck} mm, air ${p.air} mm, payload ${spec.massTargetG} g, receiver ${spec.receiverTargetW} W, CNY ${spec.prototypeBudgetCny.join('–')}`)
let checked=0
for(const file of ['../README.md','../AGENTS.md','HANDOFF.md','ACCEPTANCE.md','../docs/00-比赛要点与报名清单.md']){
  for(const [,target] of read(file).matchAll(/\]\(([^)]+)\)/g)){
    if(/^https?:\/\//.test(target))continue
    const local=path.resolve(__dirname,path.dirname(file),decodeURIComponent(target.split('#')[0]))
    assert.ok(local.startsWith(root+path.sep),target)
    assert.ok(fs.statSync(local).size>0,target)
    checked++
  }
}
const html=read('R2.html')
assert.ok(html.includes(read('scene.js').replaceAll('\r\n','\n')))
assert.ok(!html.includes('SCENE_SRC') && !html.includes('IMPORT_MAP'))
assert.ok(read('../README.md').includes('#嘉立创EDA AI生态热身赛'))
console.log(`OK: ${checked} local links, scene source and budgets. No physical or EDA test performed.`)
