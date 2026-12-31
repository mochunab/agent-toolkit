'use strict'
// Render close-ups of a face-lab/v1 fit: node view.cjs FIT.json OUT.png [key=value ...]
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib')
const eng=path.join(__dirname,'../guide/Face_Lab/Engine')
const lab=require(path.join(eng,'model.js'))(require(path.join(eng,'prior.json')))
const paint=require(path.join(eng,'paint.js'))((width,height)=>{const c={width,height};c.getContext=()=>({createImageData:()=>({data:new Uint8ClampedArray(width*height*4)}),putImageData:i=>{c.data=i.data}});return c})
const [src,out,...sets]=process.argv.slice(2)
const fit=JSON.parse(fs.readFileSync(src)),p={...fit.parameters}
for(const s of sets){const [k,v]=s.split('=');p[k]=+v}
const m=lab.build(p,fit.palette)
const u32=x=>{const b=Buffer.alloc(4);b.writeUInt32BE(x>>>0);return b}
const T=[...Array(256)].map((_,n)=>{for(let k=0;k<8;k++)n=n&1?0xedb88320^(n>>>1):n>>>1;return n>>>0})
const chunk=(n,b)=>{const y=Buffer.concat([Buffer.from(n),b]);let c=~0;for(const q of y)c=T[(c^q)&255]^(c>>>8);return Buffer.concat([u32(b.length),y,u32(~c)])}
// front view uses the drawing's scale (191 px per unit) times 4, centred on the screen-right eye
const views=[{yaw:0,scale:764,center:[.55,-.02,0]},{yaw:35,scale:560,center:[.3,-.05,.2]}]
const w=700,h=560,W=w*views.length,raw=Buffer.alloc((1+3*W)*h)
views.forEach((v,i)=>{const ctx={save(){},restore(){},drawImage(c){for(let y=0;y<h;y++)for(let x=0;x<w;x++)for(let k=0;k<3;k++){let s=0;for(const d of[0,1,2*w,2*w+1]){const q=(4*y*w+2*x+d)*4;s+=c.data[q+3]?c.data[q+k]:240}raw[y*(1+3*W)+1+(i*w+x)*3+k]=s/4}}}
paint.render(ctx,m,{width:w,height:h,yaw:v.yaw,pitch:0,ss:2,mode:'color',scale:v.scale,center:v.center})})
fs.writeFileSync(out,Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',Buffer.concat([u32(W),u32(h),Buffer.from([8,2,0,0,0])])),chunk('IDAT',zlib.deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]))
