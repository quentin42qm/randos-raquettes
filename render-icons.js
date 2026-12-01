// Génère les icônes PNG à partir de icon.svg : node render-icons.js
const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const b=await chromium.launch(),p=await b.newPage(),svg=fs.readFileSync(__dirname+'/icon.svg','utf8');
 for(const n of [180,192,512]){await p.setViewportSize({width:n,height:n});await p.setContent(`<style>*{margin:0}svg{display:block;width:${n}px;height:${n}px}</style>${svg}`);await p.screenshot({path:`${__dirname}/icon-${n}.png`});}
 await b.close();})();
