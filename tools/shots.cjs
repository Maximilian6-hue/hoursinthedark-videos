// Contact sheet: node tools/shots.cjs 0 2.5 8 ...  ->  .work/sheet.png
const {chromium}=require('playwright'),{execFileSync}=require('child_process'),path=require('path'),fs=require('fs');
(async()=>{const W=path.join(__dirname,'..','.work'),d=W+'/shots';fs.rmSync(d,{recursive:true,force:true});fs.mkdirSync(d);
const ts=process.argv.slice(2).map(Number),b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});
p.on('pageerror',e=>{console.log('ERROR',e.message);process.exitCode=1});await p.goto('file://'+W+'/short/index.html');
for(let i=0;i<ts.length;i++){await p.evaluate(t=>{const l=window.__timelines.main;l.seek(0);for(let x=0;x<=t;x+=.1)l.seek(x);l.seek(t)},ts[i]);await p.screenshot({path:`${d}/${String(i).padStart(2,'0')}.png`})}
await b.close();execFileSync('ffmpeg',['-v','error','-y','-i',d+'/%02d.png','-vf',`scale=300:-1,tile=7x${Math.ceil(ts.length/7)}`,'-frames:v','1',W+'/sheet.png']);console.log('sheet ready')})()
