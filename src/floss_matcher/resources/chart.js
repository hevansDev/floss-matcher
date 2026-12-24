// Patterns tab: charts imported from PDFs, followed stitch by stitch.
(()=>{
const S=window.__STATE__||{};
let lib=Array.isArray(S.library)?S.library:[],cur=null,img=null,waiting=null;
const progAll={};
const cmd=o=>{window.__chartCmd=JSON.stringify(o)};
const msg=(m,bad)=>{const e=$('ppdfmsg');e.textContent=m;e.style.display=m?'block':'none';e.style.color=bad?'#b3261e':''};
window.__pdfDone=msg;
const cv=$('ccv'),g=cv.getContext('2d');

function renderLibrary(){
 $('plist').innerHTML=lib.length?'<div class="hd">Your patterns</div>'+lib.map(p=>`<div class="row"><div class="t"><b>${esc(p.name)}</b><small>${p.total?p.done+' of '+p.total+' stitches · '+Math.floor(100*p.done/p.total)+'%':p.pages+' page'+(p.pages===1?'':'s')}</small></div><button class="mini" data-open="${esc(p.id)}">Open</button><button class="mini" data-del="${esc(p.id)}" aria-label="Delete ${esc(p.name)}">×</button></div>`+(waiting===p.id?`<div class="pad" style="background:#fff;border-bottom:1px solid #c8c7cc"><b>Delete ${esc(p.name)} and its progress?</b> <button class="mini" data-yes="${esc(p.id)}">Delete</button> <button class="mini" data-no>Keep it</button></div>`:'')).join(''):'<div class="note">No patterns yet. Add one from a PDF chart.</div>'}
window.__library=list=>{lib=list;renderLibrary()};
$('plist').onclick=e=>{const t=e.target.closest('button');if(!t)return;const d=t.dataset;
 if(d.open){msg('Opening…');cmd({op:'open',id:d.open})}
 else if(d.del){waiting=d.del;renderLibrary()}
 else if(d.yes){waiting=null;delete progAll[d.yes];cmd({op:'delete',id:d.yes})}
 else{waiting=null;renderLibrary()}};
$('ppdf').onclick=()=>{cmd({op:'add',brand:$('pbr').value});msg('Choose a PDF chart…')};

// A new pattern also gets a palette of its threads.
window.__newPalette=(name,threads)=>{if(!threads.length)return;let n=name,i=2;while(st.patterns.some(q=>q.name===n))n=name+' ('+(i++)+')';
 st.patterns.push({id:Date.now(),name:n,text:threads.join(', '),brand:'dmc'});saveColl();renderPats()};

window.__chart=(meta,progress)=>{
 const threads=meta.threads.map(s=>{const[b,c]=s.split(' ');return find(b,c)||{b,c,n:'',h:'#888888'}});
 const prog=progAll[meta.id]||{done:{},grids:{},page:0,...progress};
 cur={meta,threads,prog,n:Math.min(prog.page||0,meta.pages.length-1),sel:null,mode:'mark',zoom:1,undo:[],corner:null};
 cur.prog.subs=cur.prog.subs||{};
 $('plib').hidden=true;$('pview').hidden=false;$('cname').textContent=meta.name;setMode('mark');msg('');showPage(cur.n)};
// The thread to stitch with: your chosen substitute, or the one in the key.
function use(i){const s=cur.prog.subs[key(cur.threads[i])];if(!s)return cur.threads[i];const[b,c]=s.split('|');return find(b,c)||cur.threads[i]}
window.__patternSubs=id=>cur&&cur.meta.id===id?cur.prog.subs:{};
window.__setPatternSub=(id,from,to)=>{if(!cur||cur.meta.id!==id)return;if(to)cur.prog.subs[from]=to;else delete cur.prog.subs[from];save()};
window.__showPattern=()=>{if(cur){refresh();draw()}};
$('cpal').onclick=()=>window.__openPatternPalette(cur.meta.id,cur.meta.name,cur.meta.threads);
function showPage(n){cur.n=n;cur.prog.page=n;cur.undo=[];cur.corner=null;img=null;g.clearRect(0,0,cv.width,cv.height);
 $('cpage').textContent='Page '+(n+1)+' of '+cur.meta.pages.length;$('cprev').disabled=n===0;$('cnext').disabled=n===cur.meta.pages.length-1;
 save();refresh();cmd({op:'page',id:cur.meta.id,n})}
window.__chartPage=(id,n,uri)=>{if(!cur||cur.meta.id!==id||cur.n!==n)return;const i=new Image();i.onload=()=>{if(!cur||cur.n!==n)return;img=i;cv.width=i.naturalWidth;cv.height=i.naturalHeight;zoom(cur.zoom);draw();refresh()};i.src=uri};
function save(){progAll[cur.meta.id]=cur.prog;window.__progJSON=JSON.stringify(progAll)}

const page=()=>cur.meta.pages[cur.n];
const grid=()=>page().grid||cur.prog.grids[cur.n]||null;
const doneSet=n=>new Set(cur.prog.done[n]||[]);
const cellMap=()=>new Map(page().cells.map(([c,r,t])=>[c+','+r,t]));

function draw(){if(!img)return;g.drawImage(img,0,0);const G=grid();if(!G)return;
 const rect=(c,r)=>[G.x0+(c-.5)*G.dx,G.y0+(r-.5)*G.dy,G.dx,G.dy],cells=cellMap();
 if(cur.sel!==null){g.fillStyle='rgba(255,255,255,.65)';g.fillRect(...[G.x0-G.dx/2,G.y0-G.dy/2,G.cols*G.dx,G.rows*G.dy]);
  cells.forEach((t,k)=>{if(t!==cur.sel)return;const[c,r]=k.split(',').map(Number),[x,y,w,h]=rect(c,r);g.fillStyle='#ffd60a';g.fillRect(x,y,w,h);g.drawImage(img,x,y,w,h,x+w*.1,y+h*.1,w*.8,h*.8);g.strokeStyle='#000';g.lineWidth=Math.max(1,w*.06);g.strokeRect(x,y,w,h)})}
 doneSet(cur.n).forEach(k=>{const[c,r]=k.split(',').map(Number),[x,y,w,h]=rect(c,r),t=cells.get(k);
  g.globalAlpha=.9;g.fillStyle=t===undefined?'#3a7bd5':use(t).h;g.fillRect(x,y,w,h);g.globalAlpha=1;
  g.strokeStyle='#fff';g.lineWidth=Math.max(1,w*.12);g.beginPath();g.moveTo(x+w*.2,y+h*.55);g.lineTo(x+w*.42,y+h*.75);g.lineTo(x+w*.8,y+h*.28);g.stroke()})}

// Symbol fonts use arbitrary character codes, so cut the symbol out of the page picture.
function symbolPicture(i){const G=page().grid;if(!G||!img)return'';const cell=page().cells.find(c=>c[2]===i);if(!cell)return'';
 const c=document.createElement('canvas');c.width=c.height=48;c.getContext('2d').drawImage(img,G.x0+(cell[0]-.42)*G.dx,G.y0+(cell[1]-.42)*G.dy,G.dx*.84,G.dy*.84,0,0,48,48);return c.toDataURL()}

function refresh(){
 const all=cur.meta.pages,left=cur.threads.map(()=>0),total=cur.threads.map(()=>0);let marked=0,stitches=0;
 all.forEach((p,n)=>{const d=doneSet(n);p.cells.forEach(([c,r,t])=>{total[t]++;stitches++;if(d.has(c+','+r))marked++;else left[t]++})});
 const hand=all.reduce((a,p,n)=>a+(p.grid?0:(cur.prog.done[n]||[]).length),0);
 $('cstat').textContent=stitches?marked+' of '+stitches+' stitches done ('+Math.floor(100*marked/stitches)+'%), '+(stitches-marked)+' left':hand+' stitches marked';
 $('cgridset').hidden=!!grid();$('cundo').disabled=!cur.undo.length;
 $('cgridredo').hidden=!cur.prog.grids[cur.n];
 $('clegend').innerHTML=cur.threads.length?'<div class="hd">Threads ('+cur.threads.length+')</div>'+cur.threads.map((t,i)=>{const sym=(page().symbols||{})[i];
  const pic=symbolPicture(i),u=use(i),swapped=u!==t;
  return`<button type="button" class="row key" data-sel="${i}" aria-pressed="${cur.sel===i}"><span class="sym">${pic?`<img src="${pic}" alt="">`:esc(/^[!-~]$/.test(sym||'')?sym:'')}</span><span class="sw" style="background:${u.h}"></span><span class="t"><b>${esc(lbl(u))}</b><small>${swapped?'Instead of '+esc(lbl(t))+' · ':''}${esc(u.n)}${total[i]?' · '+left[i]+' of '+total[i]+' left':''} · ${have(key(u))?'in your stash':'not in your stash'}</small></span></button>`}).join(''):'<div class="note">No thread key was found in this PDF. You can still mark off stitches, and add a palette by hand on the Palettes tab.</div>'}

$('clegend').onclick=e=>{const b=e.target.closest('[data-sel]');if(!b)return;const i=+b.dataset.sel;cur.sel=cur.sel===i?null:i;refresh();draw()};
$('cback').onclick=()=>{cur=null;img=null;$('pview').hidden=true;$('plib').hidden=false;msg('');cmd({op:'list'})};
$('cprev').onclick=()=>showPage(cur.n-1);$('cnext').onclick=()=>showPage(cur.n+1);
function zoom(z){cur.zoom=Math.min(8,Math.max(1,z));cv.style.width=(cur.zoom*100)+'%'}
$('czin').onclick=()=>zoom(cur.zoom*1.5);$('czout').onclick=()=>zoom(cur.zoom/1.5);
function setMode(m){cur.mode=m;cv.style.touchAction=m==='mark'?'none':'auto';cv.style.cursor=m==='mark'?'crosshair':'grab';
 $('cmark').setAttribute('aria-pressed',m==='mark');$('cmove').setAttribute('aria-pressed',m==='move')}
$('cmark').onclick=()=>setMode('mark');$('cmove').onclick=()=>setMode('move');
$('cundo').onclick=()=>{const u=cur.undo.pop();if(!u)return;const d=doneSet(cur.n);u.keys.forEach(k=>u.on?d.delete(k):d.add(k));cur.prog.done[cur.n]=[...d];save();refresh();draw()};
$('cgrid').onclick=()=>{const cols=+$('cgcols').value,rows=+$('cgrows').value;
 if(!(cols>=2&&cols<=1000&&rows>=2&&rows<=1000)){$('cgmsg').textContent='Enter how many stitches wide and high the grid on this page is.';return}
 cur.corner={cols,rows,first:null};$('cgmsg').textContent='Now tap the top left corner of the grid.'};
$('cgridredo').onclick=()=>{delete cur.prog.grids[cur.n];delete cur.prog.done[cur.n];cur.undo=[];save();refresh();draw()};

// Marking: a tap flips one stitch; dragging paints the same way over every stitch it crosses.
let stroke=null,pan=null;
const at=e=>{const r=cv.getBoundingClientRect();return[(e.clientX-r.left)*cv.width/r.width,(e.clientY-r.top)*cv.height/r.height]};
function cellAt(e){const G=grid();if(!G)return null;const[x,y]=at(e),c=Math.round((x-G.x0)/G.dx),r=Math.round((y-G.y0)/G.dy);
 if(c<0||r<0||c>=G.cols||r>=G.rows)return null;const k=c+','+r;
 if(page().grid){const t=cellMap().get(k);if(t===undefined||(cur.sel!==null&&t!==cur.sel))return null}return k}
function paint(k){if(!k)return;const d=doneSet(cur.n);if(stroke.on===null)stroke.on=!d.has(k);if(d.has(k)===stroke.on)return;
 stroke.on?d.add(k):d.delete(k);stroke.keys.push(k);cur.prog.done[cur.n]=[...d];draw()}
cv.addEventListener('pointerdown',e=>{if(!cur||!img)return;
 if(cur.corner){const p=at(e),K=cur.corner;if(!K.first){K.first=p;$('cgmsg').textContent='Now tap the bottom right corner.';return}
  const dx=(p[0]-K.first[0])/K.cols,dy=(p[1]-K.first[1])/K.rows;
  if(dx<=0||dy<=0){K.first=null;$('cgmsg').textContent='The second tap must be below and to the right. Tap the top left corner again.';return}
  cur.prog.grids[cur.n]={x0:K.first[0]+dx/2,y0:K.first[1]+dy/2,dx,dy,cols:K.cols,rows:K.rows};cur.corner=null;$('cgmsg').textContent='';save();refresh();draw();return}
 if(cur.mode==='move'){if(e.pointerType==='mouse'){const w=$('cwrap');pan={x:e.clientX+w.scrollLeft,y:e.clientY+w.scrollTop}}return}
 cv.setPointerCapture&&e.pointerId!==undefined&&cv.setPointerCapture(e.pointerId);stroke={on:null,keys:[]};paint(cellAt(e))});
cv.addEventListener('pointermove',e=>{if(stroke)paint(cellAt(e));else if(pan){const w=$('cwrap');w.scrollLeft=pan.x-e.clientX;w.scrollTop=pan.y-e.clientY}});
const end=()=>{pan=null;if(!stroke)return;const s=stroke;stroke=null;if(s.keys.length){cur.undo.push(s);save();refresh()}};
window.addEventListener('pointerup',end);window.addEventListener('pointercancel',end);

if(S.noCharts){$('ppdf').style.display='none';msg('Adding patterns works in the desktop app for now.')}
renderLibrary();
})();
