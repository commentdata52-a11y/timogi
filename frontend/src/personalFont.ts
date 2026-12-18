// The user's own typeface stays in this browser; no file is uploaded or served.
const KEY='timoji.personalFont.v1';
let active:FontFace|undefined;
let generation=0;
function fontSet(){return document.fonts as FontFaceSet & {add(face:FontFace):FontFaceSet;delete(face:FontFace):boolean}}
function validate(bytes:ArrayBuffer){
 if(bytes.byteLength<12||bytes.byteLength>1500000)throw new Error('فایل فونت باید کمتر از ۱٫۵ مگابایت باشد.');
 const b=new Uint8Array(bytes);
 const head=String.fromCharCode(...b.slice(0,4));
 if(!(head==='OTTO'||head==='wOFF'||head==='wOF2'||(b[0]===0&&b[1]===1&&b[2]===0&&b[3]===0)))throw new Error('فایل فونت TTF، OTF یا WOFF معتبر انتخاب کنید.');
}
async function activate(bytes:ArrayBuffer){
 validate(bytes);
 const current=++generation;
 const font=new FontFace('TimojiPersonal',bytes,{weight:'100 900',style:'normal'});
 await font.load();
 if(current!==generation)return false;
 if(active)fontSet().delete(active);
 fontSet().add(font);active=font;return true;
}
export async function restoreFont(){
 try{const raw=localStorage.getItem(KEY);if(!raw)return false;const bin=atob(raw);if(bin.length>1500000)return false;const bytes=Uint8Array.from(bin,c=>c.charCodeAt(0));return await activate(bytes.buffer)}catch{return false}
}
export async function usePersonalFont(file:File){
 if(file.size>1500000)throw new Error('حداکثر حجم فونت ۱٫۵ مگابایت است.');
 const bytes=await file.arrayBuffer();
 if(!await activate(bytes))return false;
 try{const b=new Uint8Array(bytes);let raw='';for(let i=0;i<b.length;i+=8192)raw+=String.fromCharCode(...b.subarray(i,i+8192));localStorage.setItem(KEY,btoa(raw));return true}catch{return false}
}
export function clearPersonalFont(){
 generation++;
 if(active)fontSet().delete(active);active=undefined;
 try{localStorage.removeItem(KEY)}catch{}
}
