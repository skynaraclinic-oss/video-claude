const {chromium}=require('playwright');const n=require('./layers.json').length;(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:652,height:732},deviceScaleFactor:6.25});
for(const k of [...Array(n).keys(),'all']){await p.goto('file://'+process.cwd()+`/L${k}.html`);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:`L${k}.png`,omitBackground:true})}
await b.close()})()
