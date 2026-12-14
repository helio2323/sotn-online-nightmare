// Bake the original 16-colour Gardener rig into PS1 texture rows.
// node experiments/cinzas/weave.mjs. Only one pose lives in VRAM at a time.
import {readFileSync, writeFileSync} from 'node:fs'
const file = name => new URL('tiles/'+name, import.meta.url)
const source = readFileSync(file('actors.4bpp'))
const {round:R, sin:S, cos:C, PI} = Math
let width, pixels
function page(w) {
    width=w
    pixels=Buffer.alloc(w*112/2)
    return pixels
}
function dot(x,y,k) {
    x=R(x); y=R(y)
    if (x<0 || y<0 || x>=width || y>=112) return
    const i=(x+y*width)>>1
    pixels[i]=(x&1) ? (pixels[i]&15)|(k<<4) : (pixels[i]&240)|k
}
function stroke(x,y,X,Y,k,r=0) {
    const n=Math.ceil(Math.max(1,Math.abs(X-x),Math.abs(Y-y)))
    for(let i=0;i<=n;i++)
        for(let a=-r;a<=r;a++) for(let b=-r;b<=r;b++)
            if(a*a+b*b<=r*r) dot(x+(X-x)*i/n+a,y+(Y-y)*i/n+b,k)
}
function path(points,k,r) {
    for(let i=2;i<points.length;i+=2)
        stroke(...points.slice(i-2,i+2),k,r)
}
// Shoulder lean, crouch, hand relative to feet, crook angle, wind, veil beat.
const poses=[
    [0,0,-23,58, 0,0,0], [1,-1,-23,59, 2,1,1], [2,-2,-22,60, 4,0,2], [1,-1,-22,59, 2,0,3],
    [-4,1,-28,54, 14,5,0], [-6,-2,-30,57, 17,8,1], [-4,-4,-26,59, 10,6,2], [-2,-2,-23,60, 3,4,3],
    // Cast: draw the rod up behind the head, then cut down to the floor.
    [3,1,-15,56,-20,3,2], [7,3,-9,60,-44,7,3], [9,5,-6,65,-74,10,0],
    [4,3,-15,69,-22,12,1], [-6,2,-29,60,45,14,2], [-12,5,-35,47,86,17,3],
    [-16,10,-37,29,132,19,1], [-13,9,-34,31,126,16,2], [-10,7,-29,39,100,11,3],
    // Pillar: raise the hand, hold overhead, drive the staff into the ground.
    [2,1,-21,63,17,1,0], [5,2,-17,69,28,4,1], [7,3,-15,76,39,8,2],
    [2,2,-23,64,22,11,3], [-8,7,-29,46,4,12,1], [-12,13,-32,32,0,12,2],
    // Stagger, kneel, stand.
    [-8,9,-22,45,7,4,1], [-14,16,-22,37,13,0,2], [-17,19,-26,32,17,0,3],
    // Glide: gather, extend, brake.
    [7,8,-11,46,49,3,2], [10,11,-8,42,72,6,3], [-8,6,-28,45,88,14,0],
    [-15,7,-33,43,90,22,1], [-16,6,-34,43,92,24,2], [-14,5,-33,44,88,21,3],
    [-10,9,-30,44,74,14,0], [-5,7,-26,48,56,7,1],
    // Bloom: wind up against the chest, open the sleeve, recoil.
    [2,4,-15,51,6,3,2], [6,7,-9,47,19,5,0], [8,8,-9,49,20,9,1],
    [-4,3,-29,48,76,14,2], [-9,3,-32,45,109,16,3], [4,2,-20,55,36,10,0],
    // Phase transition.
    [-7,12,-24,43,5,0,0], [0,1,-24,60,25,8,1], [7,-7,-20,76,41,13,2], [9,-8,-18,80,45,17,3]
]
function pose([lean,bow,hx,hy,angle,wind,beat]) {
    const data=page(160), foot=109, root=78
    const shoulder=root-9+lean, top=foot-66+bow
    // Assemble the gown from the train upwards. The hem lags the torso.
    for(let v=93;v>=0;v--) for(let u=0;u<105;u++) {
        const b=source[128+v*128+48+(u>>1)]
        const k=(b>>((u&1)*4))&15
        if (!k || (v<23 && u<26) || (v<75 && u<20) || (v<79 && u<17)) continue
        const t=Math.min(1,(93-v)/61), wave=beat*PI/2+v/9
        const hair=u>43 && v<49, ribbon=u>47 && v<26
        const trail=Math.max(0,(u-44)/60)
        const dx=R(lean*t*t + wind*trail + (hair?S(wave)*2:0) + (v>48?S(wave)*1.6:0))
        const lift=ribbon?S(u/9+beat)*4:hair?S(u/8+beat)*2:trail*wind*(-.45+S(wave)*.18)
        const x=root-40+u+dx, y=foot-93+v+R(bow*t+lift)
        if(!ribbon && !hair && v<92) dot(x,y+1,k)
        if(u>42 && v>26) dot(x+1,y,k)
        dot(x,y,k)
    }
    const x=root+hx,y=foot-hy, rad=angle*PI/180
    // Carved crook, thorn collar and ruby. Rotation is around the gripping hand.
    const at=(a,b)=>[x-a*S(rad)+b*C(rad),y-a*C(rad)-b*S(rad)]
    const cane=[]
    for(let i=-Math.min(58,hy);i<=24;i+=2) cane.push(...at(i,1.45*S(i/6)))
    for(let i=0;i<28;i++){
        const a=PI+i/5, r=8-i*.21
        cane.push(...at(24-r*S(a),8+r*C(a)))
    }
    path(cane,13,2);path(cane,1,1);path(cane,9)
    for(let i=-27;i<24;i+=9) {
        const dir=i%2?1:-1
        path([...at(i,0),...at(i+4,4*dir),...at(i+3,dir)],5)
        stroke(...at(i+1,0),...at(i+2,dir),11)
    }
    for(const [k,r] of [[13,4],[10,3],[4,2],[12,1],[8,0]]) stroke(...at(24,8),...at(24,8),k,r)
    // Jointed bell sleeve. The falling folds stay vertical while the arm turns.
    const ex=R((x+shoulder)/2+4),ey=R((y+top)/2+7)
    const arm=[shoulder,top,ex,ey,x,y]
    path(arm,1,5);path(arm,5,4);path(arm,7,3)
    for(let j=0;j<=10;j++) {
        const a=j/10,xx=ex+(x-ex)*a,yy=ey+(y-ey)*a
        const len=(1-a)*17+S(PI*a)*10
        stroke(xx,yy,xx+len*.28+wind*.22,yy+len,[5,3,7,8,2,7,5,7,2,8,3][j],1)
    }
    path(arm.map((v,i)=>i%2?v-2:v),8,2)
    path(arm.map((v,i)=>i%2?v-3:v),2,1)
    for(let i=0;i<3;i++) stroke(x-2,y-2+2*i,x+2,y-1+2*i,i?7:2)
    return data
}
const palette=Buffer.alloc(32)
;['000000','170d25','421137','77123b','b31243','e72755','ff6380','ffaca4',
  'ffe7cc','fffbea','301932','794452','bd8355','ffcb7c','904b74','e1acbf'].forEach((hex,i)=>{
    const [r,g,b]=hex.match(/../g).map(x=>parseInt(x,16)>>3)
    palette.writeUInt16LE(r | (g<<5) | (b<<10),2*i)
})
const fx=page(256)
// Six-frame rose. Alternating shaded petals curl around a golden spiral.
function bloom(x,y,size,t) {
    for(let ring=3;ring>=1;ring--) for(let j=0;j<ring*2+1;j++){
        const angle=2*PI*j/(ring*2+1)+ring*2.4+t
        for(let i=0;i<12;i++){
            const q=i/11, a=angle+(q-.5)*2.5/ring
            const radius=size*(ring/4+.22*S(q*PI))
            const p=(l,d)=>[x+radius*l*C(a+d),y+radius*l*S(a+d)]
            stroke(...p(.12,-.7),...p(1,0),2+ring%2)
            stroke(...p(.60,-.35),...p(.96,0),4+(j%2))
            stroke(...p(.96,0),...p(1,0),q<.5?6:7)
            if(i==3)dot(...p(1,0),8)
        }
    }
    dot(x,y,9);dot(x+1,y,13)
}
for(let f=0;f<6;f++) bloom(16+32*f,16,15,f*PI/18)
for(let f=0;f<4;f++){
    const x=16+f*32
    for(let b of [-1,1]){
        const points=[]
        for(let j=0;j<=69;j++) {
            const r=j/69
            const stem=x + R(b*(3+5*r)*S(j*.14+f*.54)) + R((f-1.5)*(1-r)*4)
            points.push(stem,37+j)
            if(j%13==8) {
                const dx=stem+b*8
                path([stem,37+j,dx,26+j,stem+3*b,35+j],1,1)
                stroke(stem,36+j,dx,26+j,5)
                dot(dx,26+j,8)
            }
        }
        path(points,1,3);path(points,3,2);path(points,5,1)
        path(points.map((v,i)=>i%2?v:v-b),7)
        path(points.slice(0,22),9)
    }
    // Ground spike emerging from a tangled root.
    const X=128+24*f
    for(let j=0;j<24;j++){
        const h=21-j
        if(h<0) continue
        const y=60-h
        const stem=X+10+R(6*S(j*.15+f))
        stroke(stem-j*.23,y,stem+j*.23,y,2)
        stroke(stem-j*.1,y,stem+j*.12,y,5)
        dot(stem-j*.14,y,7)
        if(j<6)dot(stem,y,9)
    }
    path([X,59,X+9,54,X+17,58,X+23,50],3,2)
    path([X,58,X+9,53,X+17,57,X+23,49],7)
}
// Falling petals, glints, tracing lines, and directional thorns.
for(let i=0;i<4;i++){
    const x=134+i*12
    stroke(x-3,72+i,x+2,74-i,3,2)
    stroke(x-3,71+i,x+2,73-i,5,1)
    stroke(x-2,70+i,x+2,72-i,7)
}
for(let i=-8;i<=8;i++){
    stroke(200,16,200+i,16,Math.abs(i)<4?9:13)
    stroke(200,16,200,16+i,Math.abs(i)<4?9:13)
}
stroke(200,16,200,16,9,2)
for(let j=0;j<24;j++) {
    const h=R(j*.24)
    stroke(226+j,48-h,226+j,48+h,3)
    dot(226+j,48-h,7);dot(226+j,48+h,5);dot(226+j,48,9)
}
stroke(192,72,223,72,7);stroke(192,73,223,73,3)
writeFileSync(file('jardineira.4bpp'),Buffer.concat([palette,fx,...poses.map(pose)]))
