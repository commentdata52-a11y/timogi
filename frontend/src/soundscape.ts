// Lightweight original ambient soundscape. No external tracks or autoplay.
export type SoundScene='calm'|'glow'|'space';
let ctx:AudioContext|null=null;
let master:GainNode|null=null;
let musicBus:GainNode|null=null;
let fxBus:GainNode|null=null;
let loop:number|null=null;
let nextTime=0;
let phrase=0;
let music=false;
let effects=false;
let level=.35;
let scene:SoundScene='calm';
const patterns:Record<SoundScene,{notes:number[][];beat:number;wave:OscillatorType}>={
 calm:{notes:[[48,55,62,64],[45,52,59,64],[53,60,67,69],[55,62,69,71]],beat:.62,wave:'sine'},
 glow:{notes:[[60,64,67,71],[57,60,64,69],[53,57,60,64],[55,59,62,67]],beat:.42,wave:'triangle'},
 space:{notes:[[45,52,57,64],[43,50,57,62],[41,48,55,60],[48,55,62,67]],beat:.86,wave:'sine'}
};
function init(){
 if(ctx)return ctx;
 const AC=window.AudioContext||(window as any).webkitAudioContext;
 if(!AC)throw Error('پخش صدا در این نسخه مرورگر پشتیبانی نمی‌شود.');
 const audio:AudioContext=new AC();ctx=audio;
 master=audio.createGain();musicBus=audio.createGain();fxBus=audio.createGain();
 master.gain.value=level;musicBus.gain.value=0;fxBus.gain.value=0;
 musicBus.connect(master);fxBus.connect(master);master.connect(audio.destination);
 return audio;
}
export async function unlockSound(){const a=init();if(a.state!=='running')await a.resume();if(a.state!=='running')throw Error('برای فعال شدن صدا، دوباره دکمه پخش را لمس کنید.')}
function tone(note:number,at:number,duration:number,amp:number,kind:OscillatorType,bus:GainNode){
 if(!ctx)return;
 const o=ctx.createOscillator(),g=ctx.createGain();o.type=kind;o.frequency.value=440*Math.pow(2,(note-69)/12);
 g.gain.setValueAtTime(.0001,at);g.gain.exponentialRampToValueAtTime(Math.max(.0002,amp),at+.04);
 g.gain.exponentialRampToValueAtTime(.0001,at+duration);o.connect(g);g.connect(bus);o.onended=()=>{o.disconnect();g.disconnect()};o.start(at);o.stop(at+duration+.01);
}
function tick(){
 if(!ctx||!musicBus||!music||document.hidden||ctx.state!=='running')return;
 const p=patterns[scene];if(nextTime<ctx.currentTime)nextTime=ctx.currentTime+.06;
 while(nextTime<ctx.currentTime+.35){
  const chord=p.notes[Math.floor(phrase/8)%p.notes.length],step=phrase%8;
  const order=[0,2,1,3,2,1,3,2];
  tone(chord[order[step]],nextTime,p.beat*1.7,.045,p.wave,musicBus);
  if(step===0)tone(chord[0]-12,nextTime,p.beat*5.2,.032,'sine',musicBus);
  if(step===4)tone(chord[2]-12,nextTime,p.beat*3.1,.020,'sine',musicBus);
  nextTime+=p.beat;phrase++;
 }
}
function sync(){
 if(!ctx||!master||!musicBus||!fxBus)return;
 const now=ctx.currentTime;
 master.gain.setTargetAtTime(level,now,.08);
 musicBus.gain.setTargetAtTime(music&&!document.hidden?1:0,now,.06);
 fxBus.gain.setTargetAtTime(effects&&!document.hidden?1:0,now,.035);
 if(loop!==null){window.clearInterval(loop);loop=null}
 if(music&&!document.hidden&&ctx.state==='running'){nextTime=now+.06;tick();loop=window.setInterval(tick,120)}
}
export function configureSound(options:{music:boolean;effects:boolean;volume:number;scene:SoundScene}){
 if(scene!==options.scene){phrase=0}
 music=options.music;effects=options.effects;level=Math.max(0,Math.min(1,options.volume));scene=options.scene;sync();
}
export function playReaction(removed=false){
 if(!ctx||!fxBus||!effects||document.hidden||ctx.state!=='running')return;
 const t=ctx.currentTime+.015;
 if(removed){tone(76,t,.17,.12,'sine',fxBus);tone(69,t+.07,.23,.09,'sine',fxBus)}
 else{tone(72,t,.16,.13,'sine',fxBus);tone(79,t+.07,.20,.10,'triangle',fxBus);tone(84,t+.14,.26,.08,'sine',fxBus)}
}
export function playPreview(){playReaction(false)}
export function stopSound(){music=false;effects=false;sync()}
document.addEventListener('visibilitychange',sync);
window.addEventListener('pagehide',stopSound);
