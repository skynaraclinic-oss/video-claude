const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:756,height:696},deviceScaleFactor:2});
await p.goto('file://'+process.cwd()+'/mock.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:'mock.png'});await b.close()})()
