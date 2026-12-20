const fs=require('node:fs')
process.chdir(__dirname)
const T='node_modules/three/'
const text=p=>fs.readFileSync(p,'utf8').replaceAll('\r\n','\n')
const uri=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64')
const mod=text(T+'build/three.module.min.js').replaceAll('./three.core.min.js','core')
const imports={'core':uri(text(T+'build/three.core.min.js')),'three':uri(mod),'box':uri(text(T+'examples/jsm/geometries/RoundedBoxGeometry.js')),'orbit':uri(text(T+'examples/jsm/controls/OrbitControls.js'))}
const html=text('layout.html').replace('IMPORT_MAP',JSON.stringify({imports})).replace('SCENE_SRC',()=>text('scene.js')).replace('LICENSE_TXT',text(T+'LICENSE'))
if(process.argv.includes('--check')){
  if(text('R2.html')!==html)throw Error('R2.html 与源码不一致，请重新运行 npm run build')
}else fs.writeFileSync('R2.html',html,'utf8')
