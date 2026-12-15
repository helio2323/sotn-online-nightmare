// Bake the original 16-colour Gardener rig into PS1 texture rows.
// node experiments/cinzas/weave.mjs poses.png poses2.png renascida.png. Only one pose lives in VRAM at a time.
import {readFileSync, writeFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
const file = name => new URL('tiles/'+name, import.meta.url)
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
// Body keys are two original, four-by-four concept sheets (1254px each).
// Anchor each painting at the pelvis. Keep the staff and the whole train
// in the same 160x112 cell, including the airborne and fallen poses.
const inks=['000000','180b20','37112d','59213f','83435a','af6c7d','d39191','f3b891',
            'ffdbc0','fff4df','710e2e','ae1232','e32040','ff5863','b67637','ffcf70']
    .map(hex=>hex.match(/../g).map(n=>parseInt(n,16)))
const cloth=Buffer.alloc(32)
inks.forEach(([r,g,b],i)=>cloth.writeUInt16LE((r>>3)|((g>>3)<<5)|((b>>3)<<10),i*2))
function colour(r,g,b) {
    let best=1,error=Infinity
    for(let i=1;i<16;i++){
        const [a,c,d]=inks[i], loss=(a-r)**2+1.3*(c-g)**2+(d-b)**2
        if(loss<error){best=i;error=loss}
    }
    return best
}
function keys(path,anchors,feet,thorns=false) {
    const raw=execFileSync('ffmpeg',['-v','error','-i',path,'-pix_fmt','rgb24','-f','rawvideo','-'],
                           {maxBuffer:8<<20})
    if(raw.length!==1254*1254*3) throw Error('Expected the full 1254px pose sheet')
    return anchors.map((cx,n)=>{
        const row=n>>2, col=n%4, bounds=row===1 ? [0,286,588,942,1254] : [0,312,627,939,1254]
        if(thorns)bounds.splice(0,5,...(row===3?[0,286,638,937,1254]:[0,312,627,939,1254]))
        const edges=[0,300,615,926,1254]
        const data=page(160)
        for(let j=0;j<112;j++) for(let i=0;i<160;i++) {
            const u=R(cx+(i-78)/.36), v=R(feet[row]+(j-109)/.36)
            let r=0,g=0,b=0,count=0
            for(let y=v-1;y<=v+1;y++) for(let x=u-1;x<=u+1;x++) {
                if(x<bounds[col]||x>=bounds[col+1]||y<edges[row]||y>=edges[row+1])continue
                const p=3*(x+1254*y), red=raw[p], green=raw[p+1], blue=raw[p+2]
                if(green>red*1.22+6 && green>blue*1.2)continue
                r+=red;g+=Math.min(green,(red+blue)*.53);b+=blue;count++
            }
            if(count>=4)dot(i,j,count<6?1:colour(r/count,g/count,b/count))
        }
        return data
    })
}
function existingDrawings() {
    const data=readFileSync(file('jardineira.4bpp'))
    const body=data.subarray(32+128*112,-32)
    if(body.length!==48*160*112/2) throw Error('Incompatible body keys')
    return [body]
}
if(![2,5].includes(process.argv.length))throw Error('Pass three concept sheets or neither')
const drawings=process.argv.length===2 ? existingDrawings() : [
    ...keys(process.argv[2],[130,435,760,1065,135,441,789,1100,135,447,778,1078,141,455,765,1070],[277,591,902,1213]),
    ...keys(process.argv[3],[126,442,756,1060,133,435,753,1101,136,447,778,1093,151,438,756,1083],[278,590,903,1228]),
    ...keys(process.argv[4],[157,458,776,1065,129,435,757,1084,129,445,769,1081,133,435,759,1065],[279,590,903,1214],true)
]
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
// One quadrant of the thorn seal in three 32px cells. The arc is reflected
// four ways in the room. Golden shoots braid around a darker root.
for(let i=0;i<3;i++) {
    const ox=[0,20,24][i], oy=[24,20,0][i]
    for(let x=0;x<32;x++) for(let y=0;y<32;y++){
        const u=ox+x, v=oy+y, angle=Math.atan2(v,u)
        if(Math.min(2,Math.floor(angle*6/PI))!=2-i)continue
        const d=Math.hypot(u,v)-44
        const wind=S(12*angle), tooth=Math.max(0,1-5*Math.abs(S(12*angle)))
        const gold=Math.abs(d-2.5*wind), vine=Math.abs(d+2.5*wind)
        let ink=0
        if(Math.abs(d)<4.5)ink=1
        if(vine<1.8)ink=vine<.7?6:3
        if(gold<1.7)ink=gold<.7?13:11
        if(tooth && d>-3 && d<tooth*10)ink=d<tooth*7?12:8
        if(ink)dot(128+32*i+x,80+31-y,ink)
    }
}
// The crescent connects the end of the lifted crook to the cutting edge.
for(let y=0;y<39;y++){
    const q=y/38, x=R(227+27*(1-Math.sqrt(1-q*q))), w=R(1+5*S(PI*q))
    stroke(x,y,x+w,y,3)
    stroke(x,y,x+R(w*.7),y,5)
    dot(x+1,y,8)
    if(y%6<4)dot(x-3,y,6)
}
writeFileSync(file('jardineira.4bpp'),Buffer.concat([palette,fx,...drawings,cloth]))
