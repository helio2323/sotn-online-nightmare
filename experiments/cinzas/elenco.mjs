// Pack twelve original 4x4 concept sheets into PS1 CLUTs and eight keys per actor.
// Run from any directory with the external art directory as the argument.
import {execFileSync} from 'node:child_process'
import {readFileSync, writeFileSync} from 'node:fs'
import {join} from 'node:path'

const sheets=['jardim','guardas','arquivo','rio','coral','igreja','astro','engrenagem','chefes','eclipse','retorno1','retorno2']
// Source pair order -> bestiary index. #3 has its own streaming sheet.
const ids=[0,1,2,4,5,6,8,9,10,12,13,14,16,17,18,7,11,15,19,19,20,21,22,23]
const sizes=[[64,56],[48,40],[56,64],[0,0],[48,40],[56,64],[48,48],[80,80]]
const tile=name=>new URL('tiles/'+name,import.meta.url)
const distance=(a,b)=>a.reduce((s,c,i)=>s+(b[i]-c)**2,0)
const mix=list=>[0,1,2].map(i=>Math.round(list.reduce((s,c)=>s+c[i],0)/list.length))
function nearest(pal,c) {
    let best=0,dist=Infinity
    for(let i=0;i<pal.length;i++) {
        const d=distance(pal[i],c)
        if(d<dist){dist=d;best=i}
    }
    return best
}
function indexed(frames,seed=[]) {
    const pixels=frames.flat().filter(Boolean)
    if(pixels.length<300)throw Error('Empty sprite')
    // Start with the silhouette, force bright tips into the palette, then
    // fit the inner shades together across all keys to avoid colour flicker.
    let pal=[[20,9,26],[255,237,206],...seed]
    const error=pixels.map(()=>Infinity)
    while(pal.length<15) {
        let best=0
        for(let i=0;i<pixels.length;i++) {
            error[i]=Math.min(error[i],distance(pal.at(-1),pixels[i]))
            if(error[i]>error[best])best=i
        }
        pal.push(pixels[best])
    }
    for(let n=0;n<8;n++) {
        const groups=pal.map(()=>[])
        for(const c of pixels)groups[nearest(pal,c)].push(c)
        pal=groups.map((g,i)=>g.length?mix(g):pal[i])
    }
    const clut=Buffer.alloc(32)
    pal.forEach(([r,g,b],i)=>clut.writeUInt16LE(Math.max(1,(r>>3)|((g>>3)<<5)|((b>>3)<<10)),2+2*i))
    const keys=frames.map(f=>{
        const data=Buffer.alloc(f.length/2)
        f.forEach((c,i)=>{if(c)data[i>>1]|=(1+nearest(pal,c))<<((i%2)*4)})
        return data
    })
    return Buffer.concat([clut,...keys])
}
function split(path) {
    const header=readFileSync(path)
    const w=header.readUInt32BE(16), h=header.readUInt32BE(20)
    const raw=execFileSync('ffmpeg',['-v','error','-i',path,'-pix_fmt','rgb24','-f','rawvideo','-'],{maxBuffer:24<<20})
    const mask=new Uint8Array(w*h)
    for(let i=0;i<w*h;i++){
        const r=raw[3*i],g=raw[3*i+1],b=raw[3*i+2]
        mask[i]=Number(!(g>r*1.19+7 && g>b*1.12))
    }
    // Find the actual gutters, not assumed multiples of 25%.
    function cuts(totals) {
        const size=totals.length
        return [0,...[1,2,3].map(k=>{
            const mid=Math.round(size*k/4)
            let best=Infinity,cut=mid
            for(let i=mid-Math.floor(size*.074);i<=mid+Math.floor(size*.074);i++) {
                const score=totals[i]+totals[i-1]+totals[i+1]+.025*Math.abs(mid-i)
                if(score<best){best=score;cut=i}
            }
            return cut
        }),size]
    }
    const rows=cuts(Array.from({length:h},(_,i)=>mask.subarray(i*w,(i+1)*w).reduce((a,b)=>a+b)))
    const keys=[]
    for(let j=0;j<4;j++){
        const columns=new Uint16Array(w)
        for(let i=rows[j]*w;i<rows[j+1]*w;i++)columns[i%w]+=mask[i]
        const bounds=cuts(columns)
        for(let col=0;col<4;col++){
            let l=w,r=0,t=h,b=0
            const points=[]
            for(let y=rows[j];y<rows[j+1];y++) for(let x=bounds[col];x<bounds[col+1];x++) {
                const i=y*w+x
                if(!mask[i])continue
                const [red,green,blue]=raw.subarray(3*i,3*i+3)
                points.push([x,y,red,Math.min(green,Math.max(red,blue)),blue])
                l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y)
            }
            if(points.length<1000)throw Error(path+' missing pose '+keys.length)
            keys.push({points,l,r,t,b})
        }
    }
    return keys
}
function pack(group,id) {
    const [width,height]=sizes[id>=20?7:id<=3?id:4+id%4]
    const scale=Math.min(...group.map(k=>Math.min((id===0?43:width-2)/(k.r-k.l+1),(id===0?40:height-2)/(k.b-k.t+1))))
    const frames=group.map(({points,l,r,t,b},n)=>{
        const bins=Array.from({length:width*height},()=>[])
        for(const [x,y,red,green,blue] of points){
            const u=Math.round((x-(l+r)/2)*scale+(id===0?[38,38,38,38,41,22,25,36][n]:width/2))
            const v=Math.round((y-b)*scale+height-3)
            if(u>=0&&u<width&&v>=0&&v<height)bins[v*width+u].push([red,green,blue])
        }
        return bins.map(bin=>bin.length*scale*scale<.35?null:mix(bin))
    })
    if(!id){
        const cells=[0,1,2,3,4,4,5,5,6,6,7,4,3,5].map(i=>frames[i])
        for(const n of [0,1]) {
            const seed=Array.from({length:64*56},(_,k)=>{
                const x=k%64-31,y=Math.floor(k/64)-27,d=x*x+y*y
                return d>35?null:d>24?[35,9,28]:d<6?[255,236,157]:[230,43+n*35,63]
            })
            cells.push(seed)
        }
        const atlas=[]
        for(let j=0;j<4;j++)for(let y=0;y<56;y++)for(let i=0;i<4;i++)
            atlas.push(...cells[j*4+i].slice(y*64,y*64+64))
        return indexed([atlas])
    }
    return indexed(frames)
}
const bank=[]
for(const [i,file] of sheets.entries()){
    const keys=split(join(process.argv[2],file+'.png'))
    for(let half=0;half<2;half++){
        const id=ids[2*i+half]
        if(id===19&&half)continue
        const poses=keys.slice(8*half,8*half+8)
        if(id===19)poses.splice(4,4,...keys.slice(12,16))
        bank[id]=pack(poses,id)
        console.log(file,id,bank[id].length)
    }
}
writeFileSync(tile('lirio.4bpp'),bank[0])
writeFileSync(tile('elenco.4bpp'),Buffer.concat(bank.slice(1).filter(Boolean)))
