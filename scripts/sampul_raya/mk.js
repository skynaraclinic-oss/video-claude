const fs=require('fs');const {writePsdBuffer}=require('./f/node_modules/ag-psd');
const W=4075,H=4571,K=600/25.4,meta=require('./meta.json'),tb=require('./tplb.json');
const raw=f=>{const b=fs.readFileSync(f);return new Uint8ClampedArray(b.buffer,b.byteOffset,b.length)};
const BR={r:0x5B,g:0x35,b:0x17},GO={r:0xB9,g:0x79,b:0x2F};
const tag='AESTHETIC \u00a0·\u00a0 DERMATOLOGY \u00a0·\u00a0 GENERAL MEDICINE';
const T={tagF:[tag,80+39.75,25+56,1.98,'JosefinSansThin-SemiBold',BR,66],tagB:[tag,40.25,107.4,1.98,'JosefinSansThin-SemiBold',BR,66],
salam:['Salam',80+37.25,99,15.5,'AlexBrush-Regular',GO,0],aidil:['Aidilfitri',80+39.15,111.6,16.6,'AlexBrush-Regular',GO,0],
maaf:['MAAF ZAHIR & BATIN',119.75,122,3.3,'JosefinSansThin-SemiBold',BR,127],ig:['@skynaraclinicseremban',40.25,130.9,3.3,'JosefinSansThin-SemiBold',BR,18],web:['www.skynaraclinic.com',42.85,122.6,3.6,'JosefinSansThin-Regular',BR,17]};
const groups={};
meta.forEach(([g,n,l,t,r,b],i)=>{const o={left:l,top:t,imageData:{width:r-l,height:b-t,data:raw(`L${i}.raw`)}};let gold=true;
 if(n.startsWith('T:')){const [s,x,y,z,f,c,tr]=T[n.slice(2)];gold=c===GO;o.name='TEKS '+s.replace(/\u00a0/g,'');
  o.text={text:s,transform:[1,0,0,1,x*K,y*K],antiAlias:'smooth',style:{font:{name:f},fontSize:z*K,fillColor:c,tracking:tr,autoKerning:true},paragraphStyle:{justification:'center'}}}
 else if(n.startsWith('P:')){gold=false;o.name=n.slice(2)} else o.name=n;
 o.name+=gold?' [EMAS]':' [CETAK]';o.layerColor=gold?'yellow':'blue';(groups[g]=groups[g]||[]).push(o)});
const bw=Math.round(164.5*K),bg=new Uint8ClampedArray(bw*H*4);for(let i=0;i<bw*H;i++){bg[i*4]=0xFA;bg[i*4+1]=0xEB;bg[i*4+2]=0xD9;bg[i*4+3]=255}
const children=[{name:'LATAR KRIM [CETAK]',left:0,top:0,imageData:{width:bw,height:H,data:bg}},...['Penutup atas','Belakang','Depan'].map(g=>({name:g.toUpperCase(),opened:true,children:groups[g]})),
{name:'TEMPLATE - tutup sebelum export',hidden:true,left:tb[0],top:tb[1],layerColor:'red',imageData:{width:tb[2]-tb[0],height:tb[3]-tb[1],data:raw('tpl.raw')}}];
const r={horizontalResolution:600,horizontalResolutionUnit:'PPI',widthUnit:'Centimeters',verticalResolution:600,verticalResolutionUnit:'PPI',heightUnit:'Centimeters'};
fs.writeFileSync('sampul.psd',writePsdBuffer({width:W,height:H,imageData:{width:W,height:H,data:raw('flat.raw')},imageResources:{resolutionInfo:r},children},{noBackground:true}));
