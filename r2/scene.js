import * as T from 'three'
import {OrbitControls} from 'orbit'
import {RoundedBoxGeometry} from 'box'
const $=id=>document.getElementById(id),pane=document.querySelector('main'),q=new URLSearchParams(location.search),photo=q.has('photo')
if(photo)document.body.className='photo'
const r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
r.setPixelRatio(Math.min(devicePixelRatio,2));pane.append(r.domElement)
const scene=new T.Scene(),cam=new T.PerspectiveCamera(23,1,.5,1000),orbit=new OrbitControls(cam,r.domElement)
orbit.enablePan=false;orbit.minDistance=42;orbit.maxDistance=480
const pi=Math.PI,V=T.Vector3, groups=['透明棱镜舱','显示屏','悬浮舱体','磁悬浮底座'].map(name=>{let g=new T.Group();g.name=name;scene.add(g);return g}),[glass,oled,pod,base]=groups
function canvas(w,h,draw){let c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));let t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;return t}
const studio=canvas(1024,512,c=>{
 c.fillStyle='#273244';c.fillRect(0,0,1024,512)
 for(let [x,y,w,h,color] of [[0,0,1024,142,'#e6f2ff'],[240,120,175,200,'#fff'],[585,80,34,270,'#ffc79c'],[790,70,157,210,'#dfedff'],[70,215,52,125,'#afeaff'],[0,375,1024,137,'#606877']]){c.fillStyle=color;c.fillRect(x,y,w,h)}
})
studio.mapping=T.EquirectangularReflectionMapping;scene.environment=studio;scene.environmentIntensity=.83
scene.add(new T.HemisphereLight(0xe1f1ff,0x8c9aaa,.55))
for(let [x,y,z,i,col] of [[-40,70,48,2.15,0xfff4e5],[48,42,-30,3.2,0xc6e2ff],[10,8,60,.55,0xdaecff]]){
 let l=new T.DirectionalLight(col,i);l.position.set(x,y,z);scene.add(l)}
const mat=(color,metalness=.1,roughness=.42)=>new T.MeshStandardMaterial({color,metalness,roughness})
const ink=mat(0x1c2531,.52),shale=mat(0x48515b,.67,.33),silver=mat(0x9aa6ac,.74,.28),pearl=mat(0xd9d7ce,.24,.33),black=mat(0x0d141c,.24),flame=mat(0xff792b,.13,.29),flat=color=>new T.MeshBasicMaterial({color})
const put=(g,geo,m,x,y,z)=>{let o=new T.Mesh(geo,m);o.position.set(x,y,z);g.add(o);return o}
const box=(g,m,x,y,z,w,h,d,b=.3)=>put(g,b?new RoundedBoxGeometry(w,h,d,5,b):new T.BoxGeometry(w,h,d),m,x,y,z)
const disk=(g,m,x,y,z,r,h,n=64)=>put(g,new T.CylinderGeometry(r,r,h,n),m,x,y,z)
function pin(g,m,x,y,z,rad,len,n=60){let a=disk(g,m,x,y,z,rad,len,n);a.rotation.x=pi/2;return a}
function shadow(g,y,w,d,opacity){
 let map=canvas(256,256,c=>{let u=c.createRadialGradient(128,128,0,128,128,128);u.addColorStop(0,'#000');u.addColorStop(.55,'#000b');u.addColorStop(1,'#0000');c.fillStyle=u;c.fillRect(0,0,256,256)})
 let s=put(g,new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map,transparent:true,opacity,depthWrite:false}),0,y,0);s.rotation.x=-pi/2;return s
}
shadow(base,0,108,98,.85)
function slab(g,m,y,w,h,d,rad,bev){
 const a=w/2-bev,b=d/2-bev,t=rad-bev,s=new T.Shape()
 s.moveTo(-a+t,-b);s.lineTo(a-t,-b);s.absarc(a-t,-b+t,t,-pi/2,0);s.lineTo(a,b-t);s.absarc(a-t,b-t,t,0,pi/2);s.lineTo(-a+t,b);s.absarc(-a+t,b-t,t,pi/2,pi);s.lineTo(-a,-b+t);s.absarc(-a+t,-b+t,t,pi,1.5*pi)
 let o=put(g,new T.ExtrudeGeometry(s,{depth:h-2*bev,bevelThickness:bev,bevelSize:bev,bevelSegments:32,curveSegments:26}),m,0,y+bev,0);o.rotation.x=-pi/2;return o
}
const outer=new T.Group(),inner=new T.Group()
base.add(outer,inner)
const floorHeight=2.1,pcbBottom=2.4,pcbTop=3.4,coilTop=9.4,txBottom=9.7,txTop=10.7,lidTop=12,deck=12.5
const poleRadius=3.9,polePitch=15.6
const shift=deck-16
slab(base,black,0,49,.7,45,7,.25)
slab(outer,pearl,.7,58,10.95,54,10,2.25)
slab(outer,shale,10.7,52,1.3,48,8,.41)
slab(outer,ink,lidTop,50.5,.5,46.5,7,.19)
const shade=shadow(outer,deck+.025,51,46,.81)
for(let i=0;i<4;i++){
 let s=new T.Group();outer.add(s);s.rotation.y=i*pi/2
 box(s,silver,0,deck-.01,20,4,.03,.24,.01)
}
box(outer,ink,0,5.5,26.95,10.4,3.2,.45,.22)
box(outer,flame,0,5.5,27.1,9.5,2.55,.8,.38)
box(outer,flat(0xffe8af),0,5.5,27.51,3,.45,.06,.03)
box(outer,black,0,5.2,-27,9.5,3.65,.12,.05)
box(outer,silver,0,5.2,-27.1,6.6,.7,.12,.05)
for(let s of [-1,1])for(let i=0;i<5;i++)box(outer,ink,s*(10+i*1.8),5.2,-27,.78,4.2,.08,.04)
slab(inner,pearl,.7,58,floorHeight-.7,54,10,.48)
slab(inner,mat(0x548884),pcbBottom,52,pcbTop-pcbBottom,48,7,.12)
for(let i of [-1,1])for(let j of [-1,1]) {
 disk(inner,shale,i*18,(pcbBottom+floorHeight)/2,j*18,1.6,pcbBottom-floorHeight)
 disk(inner,silver,i*13,6.4,j*13,5,6)
}
const copper=mat(0xde813b,.55,.31),poles=[]
for(let i=0;i<4;i++){
 const a=i*pi/2,x=polePitch*Math.cos(a),z=polePitch*Math.sin(a)
 poles.push(disk(inner,copper,x,(coilTop+pcbTop)/2,z,poleRadius,coilTop-pcbTop))
 disk(inner,ink,x,coilTop+.01,z,1.8,.03)
}
disk(inner,shale,0,6.55,0,2,6.3)
disk(inner,ink,0,txBottom+.32,0,11,.64)
for(let k=0;k<15;k++)put(inner,new T.TorusGeometry(4.1+.47*k,.18,8,80),copper,0,10.52,0).rotation.x=pi/2
const socket=box(inner,silver,0,5.2,-23.8,9.5,3.6,6.4,.44)
const key=box(inner,flame,0,5.5,24.2,9.5,4.2,5.6,.48)
if(photo){
 const bounds=m=>new T.Box3().setFromObject(m)
 const limits={usb:bounds(poles[3]).min.z-bounds(socket).max.z,key:bounds(key).min.z-bounds(poles[1]).max.z,deck,air:22+shift-deck,radial:polePitch-poleRadius-11,axial:txBottom-coilTop,top:lidTop-txTop}
 if(limits.usb<1||limits.key<1||limits.air!==6)throw Error(JSON.stringify(limits))
 document.body.dataset.dimensions=JSON.stringify(limits)
}
slab(pod,black,22,30,2.35,29,4,.95)
slab(pod,ink,23.5,31,11.8,30,3,1)
slab(pod,shale,34.3,36,1.7,34,3.1,.55)
slab(pod,shale,23.05,36,2.05,34,3.1,.65)
for(let s of [-1,1]){
 for(let k of [-1,1])box(pod,shale,16.25*s,29.5,13.8*k,3.5,12.65,3.7,1.2)
 for(let k of [-1,1]){
 let brace=box(pod,shale,s*16.6,29.7,k*7.4,2.8,2.6,16,.78);brace.rotation.x=-k*.72
 }
 let a=disk(pod,black,s*17,29.3,0,3.65,2,8);a.rotation.z=pi/2
 let b=disk(pod,silver,s*18,29.3,0,2.8,.36,8);b.rotation.z=pi/2
 let c=disk(pod,flame,s*18.2,29.3,0,1.28,.3,8);c.rotation.z=pi/2
 box(pod,shale,s*13.4,36.45,0,2.5,2.4,11,.65)
 box(pod,flame,s*13.4,37.61,0,1.05,.2,6,.08)
}
box(pod,shale,0,29.62,15.16,31.8,11.6,3.1,1.3)
box(pod,ink,0,29.62,16.71,28.1,8.45,.55,.26)
for(let s of [-1,1]){
 pin(pod,silver,s*12,29.62,17, .89,.26)
 pin(pod,black,s*12,29.62,17.15,.45,.07,6)
 for(let i=0;i<3;i++)box(pod,shale,s*(7.2+i*1.26),29.6,17.02,.55,2.65,.26,.12).rotation.z=-.34
}
const badge=canvas(500,230,c=>{
 c.fillStyle='#fb9555';c.beginPath();c.moveTo(72,125);c.bezierCurveTo(147,8,320,28,364,115);c.bezierCurveTo(265,219,124,195,72,125);c.fill()
 c.beginPath();c.moveTo(339,115);c.lineTo(441,42);c.lineTo(441,189);c.fill()
 c.fillStyle='#222e3a';c.beginPath();c.arc(162,102,22,0,pi*2);c.fill()
 c.strokeStyle='#222e3a';c.lineWidth=18;c.beginPath();c.arc(85,117,159,-.6,.6);c.stroke()
})
put(pod,new T.PlaneGeometry(11.5,5.3),new T.MeshBasicMaterial({map:badge,transparent:true}),0,29.65,17.04)
for(let i=0;i<7;i++)box(pod,black,(i-3)*2.6,29.6,-15,.96,5,.15,.06)
slab(oled,black,35.95,25.4,.42,24.8,1.15,.16)
box(oled,mat(0x071017,.59,.15),0,36.39,0,20,.08,13.3,.034)
const y0=36.43
const panel=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,
vertexShader:`varying vec3 wp; varying vec3 wn;
void main(){wp=(modelMatrix*vec4(position,1.)).xyz;wn=mat3(modelMatrix)*normal;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}`,
fragmentShader:`varying vec3 wp; varying vec3 wn;
void main(){
vec3 v=normalize(cameraPosition-wp),n=normalize(wn);
float fr=pow(1.-abs(dot(v,n)),2.);
float a=(wp.x+wp.z*.5-wp.y*.275+13.)*.045;
float streak=smoothstep(.28,.305,a)*(1.-smoothstep(.31,.6,a))+.75*smoothstep(-.71,-.70,a)*(1.-smoothstep(-.7,-.62,a));
float side=abs(n.x);
float t=(wp.y-36.)/24.;
float bar=.28*side+.20*streak+.18*abs(n.y)+.15*fr;
vec3 hue=mix(vec3(.05,.2,.27),vec3(.93,.98,1.),min(1.,bar*1.65+t*.22));
gl_FragColor=vec4(hue,.014+bar*.42);
}`})
const mirror=new T.MeshBasicMaterial({color:0x406576,transparent:true,opacity:.11,depthWrite:false,side:T.DoubleSide})
const edge=new T.MeshBasicMaterial({color:0xcbf5ff,transparent:true,opacity:.56,depthWrite:false})
for(let s of [-1,1]){
 box(glass,panel,s*12,y0+12,0,.18,24,24,.07)
 box(glass,panel,0,y0+12,s*12,24,24,.18,.07)
 for(let k of [-1,1])box(glass,edge,12*s,y0+12,12*k,.105,24,.105,0)
 box(glass,edge,12*s,y0+24,0,.12,.12,24,0)
 box(glass,edge,0,y0+24,12*s,24,.12,.12,0)
 box(glass,edge,11.9*s,y0+12,0,.09,.105,33.6,0).rotation.x=-pi/4
}
box(glass,panel,0,y0+24,0,24,.18,24,.06)
box(glass,mirror,0,y0+12,0,23.8,.12,33.62,.04).rotation.x=-pi/4
const pic=canvas(576,384,()=>{}),ctx=pic.image.getContext('2d')
const fish=put(glass,new T.PlaneGeometry(20,13.3),new T.MeshBasicMaterial({map:pic,transparent:true,depthWrite:false}),0,y0+12,-11.82)
fish.renderOrder=6
const bitmap=['        aa     ','       aaaa    ','a    oowoooow  ','aa  oowwoooowo ','oaa oowwooowooo','oaaaoowwooowoko','oaaooowwooowooo','aa  oowwooowww ','a    oowwwwww  ','       aa      ']
let jelly=false,paused=photo,clock=0,view='hero'
function paint(t){
 let c=ctx;c.clearRect(0,0,576,384)
 c.save();c.scale(6,6)
 for(let i=0;i<13;i++){
  let x=21+(i*19)%55,y=55-((t*5+i*17)%47);c.fillStyle='#80efff';c.globalAlpha=.25+i%3*.26;c.fillRect(x,y,1,1)
 }
 c.globalAlpha=1
 if(!jelly){
 function swim(x,y,s,p,dir){
 c.save();c.translate(x,y);c.scale(s*dir,s);c.translate(-7.5,-5);c.shadowColor=p.o;c.shadowBlur=9
 bitmap.forEach((row,i)=>[...row].forEach((v,j)=>{if(p[v]){c.fillStyle=p[v];c.fillRect(j,i+(j<4?Math.round(Math.sin(t*6)):0),1.03,1.03)}}));c.restore()}
 swim(43+6*Math.sin(t*.8),37+2*Math.sin(t*1.6),2.88,{a:'#ff5341',o:'#ff9c2e',w:'#fffae1',k:'#371c4d'},1)
 swim(55+5*Math.cos(t),16+2*Math.cos(t*1.7),1.37,{a:'#377afb',o:'#35e7f1',w:'#bdfffa',k:'#132540'},-1)
 }else{
 c.translate(48,28+4*Math.sin(t));c.shadowColor='#66eeff';c.shadowBlur=12
 for(let x=-14;x<=14;x++){let h=Math.round(Math.sqrt(196-x*x));c.fillStyle=`hsl(${181+x},95%,${77+x}%)`;c.fillRect(x,-h,1.1,h+2)}
 for(let k=-3;k<4;k++)for(let y=2;y<21-Math.abs(k)*2;y++){c.fillStyle=`hsl(${186+y*4},100%,80%)`;c.fillRect(k*3.6+Math.sin(y/3+t*3+k)*1.5,y,1.3,1.1)}
 }
 c.restore();pic.needsUpdate=true
}
const poses={hero:[13,5,29,82],front:[0,2,30,79],side:[90,5,30,78],rear:[152,17,28,92],split:[28,16,42,116],detail:[3,6,42.5,42],inside:[19,52,4,76]}
function setview(v){
 view=v
 let [a,b,y,size]=poses[v];a*=pi/180;b*=pi/180
 let d=Math.max(size,(v==='detail'?48:v==='split'?86:84)/cam.aspect)/(.4069)
 orbit.target.set(0,y,0);cam.position.set(d*Math.sin(a)*Math.cos(b),y+d*Math.sin(b),d*Math.cos(a)*Math.cos(b));orbit.update()
 pod.position.y=shift;glass.position.y=shift+(v==='split'?26:0);oled.position.y=shift+(v==='split'?13:0)
 outer.visible=v!=='inside';inner.visible=!outer.visible
 groups.forEach(g=>g.visible=v!=='inside'||g===base);count()
 Object.keys(poses).forEach(k=>$(k).classList.toggle('on',k===v))
 $('note').textContent=({hero:'底座厚 12.5 mm　·　空气缝 6 mm　·　总高约 57 mm',front:'主观看面　/　黑底像素动画经斜片反射成像。',side:'侧视　/　内置 45° 半反片，侧面不显示正面虚像。',rear:'后侧　/　电源线从底座后方接入，上舱无线供电。',split:'从上到下　/　透明光学舱、裸屏、悬浮舱体、底座。仅示意层次。',detail:'画面示意　/　正面观看，实际亮度、重影和视角待测。',inside:'空间估算 · 中心送电线圈，四边纠偏线圈，银色为磁体。未布板，支承与走线待设计。'})[v]
}
Object.keys(poses).forEach(k=>$(k).onclick=()=>setview(k))
function count(){$('reset').textContent=`显示全部（${groups.filter(g=>!g.visible).length}）`}
$('only').onclick=()=>{groups.forEach((g,i)=>g.visible=i===$('part').selectedIndex);count()}
$('hide').onclick=()=>{groups[$('part').selectedIndex].visible=false;count()}
$('reset').onclick=()=>{groups.forEach(g=>g.visible=true);outer.visible=true;inner.visible=false;if(view==='inside'){$('note').textContent='已恢复整机，保留当前视角。点「整体」回到初始位置。';$('inside').classList.remove('on');view='hero'}count()}
$('image').onclick=()=>{jelly=!jelly;$('image').textContent=jelly?'切换至小鱼':'切换至水母';paint(clock)}
$('pause').onclick=()=>{paused=!paused;$('pause').textContent=paused?'继续播放':'暂停画面'}
function resize(){let w=pane.clientWidth,h=pane.clientHeight;cam.aspect=w/h;cam.updateProjectionMatrix();r.setSize(w,h);if(!r.domElement.dataset.ready){setview(view);r.domElement.dataset.ready='1'}}
window.onresize=resize;resize();paint(0)
let last=performance.now()
function draw(tm){
 if(!paused&&tm-last>50){clock+=Math.min(.1,(tm-last)/1000);paint(clock);last=tm}
 let v=cam.position.clone().sub(new V(0,y0+12+shift,-12)).normalize()
 fish.visible=oled.visible&&pod.visible&&view!=='split'
 fish.material.opacity=T.MathUtils.clamp((v.z-.82)*9,0,1)*T.MathUtils.clamp((.47-Math.abs(v.y))*7,0,1)
 shade.visible=pod.visible
 r.render(scene,cam);requestAnimationFrame(draw)
}
draw(0)
