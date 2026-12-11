/* holo pane runtime (tools/holo/data/pane.js). Needs: tl (a paused gsap timeline), HS (holo-style.json), ARC (arc-length tables). Verbs: track rise drawLine openNow fadeLight breathe leanAB leanBC floatY sweepL. */
function track(id,off,kf){ for(let i=1;i<kf.length;i++){ const v={}; kf[i][1].forEach((x,j)=>v['--m'+j]=x); tl.to('#'+id,Object.assign(v,{duration:kf[i][0]-kf[i-1][0],ease:'none'}),off+kf[i-1][0]); } }
function rise(id,t,dur,out,hangTo,nb,op){ const pi='#'+id+'_pi',gl='#'+id+' .glass',L='#'+id+' ';
  gsap.set(pi,{opacity:0,y:70,scaleY:.12}); gsap.set('#'+id+'_rot',{transformPerspective:1100});
  gsap.set(L+'.beam,'+L+'.bloom,'+L+'.spill',{opacity:0}); gsap.set(L+'.beam',{scaleY:.2,transformOrigin:'50% 100%'});
  // 1 light first: bloom at the glass + beam cone, then the pane materialises out of it (calm, eased)
  tl.to(L+'.bloom',{opacity:1,duration:dur*.45,ease:'sine.out'},t).to(L+'.bloom',{opacity:.4,duration:dur*1.2,ease:'sine.inOut'},t+dur*.45);
  tl.to(L+'.beam',{opacity:.95,scaleY:1,duration:dur*.7,ease:'power2.out'},t).to(L+'.beam',{opacity:.38,duration:dur*1.2,ease:'sine.inOut'},t+dur*.7);
  tl.to(L+'.spill',{opacity:1,duration:dur,ease:'sine.out'},t+dur*.2);
  tl.to(pi,{opacity:op||HS.opacity.pane,y:0,scaleY:1,duration:dur,ease:'power2.out'},t+dur*.15); avShimmer(id,t+dur*.7);
  if(!nb){gsap.set(gl,{filter:'brightness(2.1)'}); tl.to(gl,{filter:'brightness(1)',duration:dur*.9,ease:'sine.out'},t+dur*.15);}
  // 2 hang: slow float + breathing (+-4 %)
  tl.to(pi,{y:-8,duration:2.4,ease:'sine.inOut'},t+dur*1.15);
  let b=t+dur*1.1, up=1; while(!nb&&b<t+(hangTo||6)){ tl.to(gl,{filter:'brightness('+(up?1.04:.96)+')',duration:1.3,ease:'sine.inOut'},b); b+=1.3; up=!up; }
  if(out){ tl.to(pi,{opacity:0,duration:.35,ease:'sine.inOut'},out).to(L+'.beam,'+L+'.bloom,'+L+'.spill',{opacity:0,duration:.35,ease:'sine.inOut'},out); } }
function avShimmer(id,t){ const S='#'+id+' .av-sweep'; tl.fromTo(S,{xPercent:-130,opacity:0},{xPercent:290,duration:HS.avatar.sweep_dur,ease:'sine.inOut',immediateRender:false},t).to(S,{opacity:HS.avatar.sweep_opacity,duration:HS.avatar.sweep_dur*.3,ease:'sine.out'},t).to(S,{opacity:0,duration:HS.avatar.sweep_dur*.3,ease:'sine.in'},t+HS.avatar.sweep_dur*.7); }   // ONE eased light pass over the avatar when it is revealed (tweens on the paused timeline: deterministic under seeks)
const ARC=__ARC__;
function drawLine(id,k,t,dur){ const L='#'+id+' ',P=document.querySelector(L+'.l'+k),H=document.querySelector(L+'.d'+k),A=ARC[k],o={p:0};
  // ONE eased progress drives the stroke reveal AND the end dot, which IS the leading head (same arc-length parameter): it rides the tip and simply stays at the end (no second dot, no scale/transform on the SVG circle: its transform-origin drifts under the pane's matrix3d)
  const at=u=>{ const f=u*(A.length-1),i=Math.min(A.length-2,Math.floor(f)),r=f-i; return [A[i][0]+(A[i+1][0]-A[i][0])*r,A[i][1]+(A[i+1][1]-A[i][1])*r]; };
  const up=()=>{ P.style.strokeDashoffset=(1-o.p).toFixed(4); const q=at(o.p); H.setAttribute('cx',q[0].toFixed(2)); H.setAttribute('cy',q[1].toFixed(2)); };
  up(); tl.set(H,{opacity:1},t).to(o,{p:1,duration:dur,ease:'sine.inOut',onUpdate:up,onReverseComplete:up},t); }
function sweepL(id,t){ const L='#'+id+' '; tl.fromTo(L+'.sweep',{xPercent:-150,opacity:0},{xPercent:330,opacity:1,duration:.7,ease:'sine.inOut',immediateRender:false},t).to(L+'.sweep',{opacity:0,duration:.15},t+.55); }
// state machine transitions on the one pane (state A chart -> B results -> C search); each copy starts in the state the previous shot left
function openNow(id){ const pi='#'+id+'_pi',L='#'+id+' ';  // SAME pane after a cut: already open and fully visible on its first frame, no fade, no beam, no bloom (the rise happens once per physical pane)
  gsap.set('#'+id+'_rot',{transformPerspective:1100}); gsap.set(pi,{opacity:HS.opacity.pane,y:-8}); gsap.set(L+'.beam,'+L+'.bloom',{opacity:0}); gsap.set(L+'.spill',{opacity:1}); }
function fadeLight(id,t){ const L='#'+id+' '; tl.to(L+'.beam,'+L+'.bloom',{opacity:0,duration:.9,ease:'sine.inOut',overwrite:'auto'},t); }   // beam/cone only during the one rise
function breathe(id,t0,t1){ let t=t0,up=1; while(t<t1){ tl.to('#'+id+' .pool',{scaleX:up?1+HS.pool.breathe:1-HS.pool.breathe,duration:1.6,ease:'sine.inOut'},t); t+=1.6; up=!up; } }   // +-4 %
// LEAN transitions: one beat each, every state readable
function leanAB(id,t){ const L='#'+id+' ';   // chart -> flat result cards ('flat' lands once)
  gsap.set(L+'.fw',{opacity:0,scale:1.35,transformOrigin:'0 100%'}); gsap.set(L+'.si',{opacity:0});
  tl.to(L+'.lcat',{opacity:0,scaleY:.12,filter:'blur(3px)',duration:.5,ease:'power2.inOut'},t);
  tl.set(L+'.lres',{opacity:1},t+.2).to(L+'.si',{opacity:1,duration:.3,ease:'sine.out',stagger:.07},t+.25);
  tl.to(L+'.fw',{opacity:1,scale:1,duration:.3,ease:'power2.out',stagger:.1},t+.45); sweepL(id,t+.1); }
function leanBC(id,t){ const L='#'+id+' ';   // results -> creator search, 'Nell Ashby' typed in ~0.45 s, result card held
  gsap.set(L+'.typed',{clipPath:'inset(0 100% 0 0)'}); gsap.set(L+'.res',{opacity:0,y:8});
  tl.to(L+'.lres',{opacity:0,duration:.25,ease:'sine.inOut'},t).fromTo(L+'.lsrch',{opacity:0},{opacity:1,duration:.3,ease:'sine.inOut',immediateRender:false},t+.1);
  tl.to(L+'.typed',{clipPath:'inset(0 0% 0 0)',duration:.45,ease:'steps(10)'},t+.3).to(L+'.res',{opacity:1,y:0,duration:.3,ease:'power2.out'},t+.8); sweepL(id,t+.05); avShimmer(id,t+.85); }

function floatY(id,t0,t1){ const pi='#'+id+'_pi'; let t=t0,up=1; while(t<t1){ tl.to(pi,{y:up?-14:-6,duration:2.4,ease:'sine.inOut'},t); t+=2.4; up=!up; } }  // slow hover

// ---- shot 18/23/25 content verbs (2026-12-10): typed search, sold-out cards, ranked creatives
function typeC(id,t){ const L='#'+id+' ';   // empty search bar -> 'Nell Ashby' typed in ~0.45 s, result card lands
  gsap.set(L+'.typed',{clipPath:'inset(0 100% 0 0)'}); gsap.set(L+'.res',{opacity:0,y:8});
  tl.to(L+'.typed',{clipPath:'inset(0 0% 0 0)',duration:.45,ease:'steps(10)'},t).to(L+'.res',{opacity:1,y:0,duration:.3,ease:'power2.out'},t+.55); sweepL(id,t+.5); avShimmer(id,t+.6); }
function leanCS(id,t){ const L='#'+id+' ';   // search -> three sold-out campaign cards ('Sold out' lands once per card)
  gsap.set(L+'.lsold .fw',{opacity:0,scale:1.35,transformOrigin:'0 100%'}); gsap.set(L+'.lsold .si',{opacity:0});
  tl.to(L+'.lsrch',{opacity:0,duration:.3,ease:'sine.inOut'},t);
  tl.set(L+'.lsold',{opacity:1},t+.15).to(L+'.lsold .si',{opacity:1,duration:.3,ease:'sine.out',stagger:.07},t+.2);
  tl.to(L+'.lsold .fw',{opacity:1,scale:1,duration:.3,ease:'power2.out',stagger:.12},t+.4); sweepL(id,t+.1); }
function rows(id,t){ const L='#'+id+' .lcre ';   // ranked creatives appear one after another
  gsap.set(L+'.si',{opacity:0}); gsap.set(L+'.fw',{opacity:0,scale:1.35,transformOrigin:'0 100%'});
  tl.to(L+'.si',{opacity:1,duration:.3,ease:'sine.out',stagger:.1},t).to(L+'.fw',{opacity:1,scale:1,duration:.3,ease:'power2.out',stagger:.12},t+.15); sweepL(id,t+.1); }
function stats(id,t,cls){ const L='#'+id+' .'+(cls||'lprof')+' ';   // profile / creator card: the stat figures land one after another (title and handle are already there with the rise)
  gsap.set(L+'.si',{opacity:0}); gsap.set(L+'.fw',{opacity:0,scale:1.25,transformOrigin:'0 100%'});
  tl.to(L+'.si',{opacity:1,duration:.3,ease:'sine.out',stagger:.1},t).to(L+'.fw',{opacity:1,scale:1,duration:.3,ease:'power2.out',stagger:.12},t+.1); sweepL(id,t+.05); }
function showNow(id,op){ gsap.set('#'+id+'_rot',{transformPerspective:1100}); gsap.set('#'+id+'_pi',{opacity:op,y:0}); gsap.set('#'+id+' .spill',{opacity:1}); }   // a prop (sign) that is simply there, lit
// Pepper's-ghost jar: a lit cylinder that turns. jarSet slides the meridians and the label across the front by angle a (deg); spin eases it.
function jarSet(id,a){ const L='#'+id+' ',R=70,cx=320;
  document.querySelectorAll(L+'.mer').forEach(e=>{ const d=(+e.dataset.a+a)*Math.PI/180,s=Math.sin(d),c=Math.cos(d),x=cx+R*s; e.setAttribute('x1',x.toFixed(1)); e.setAttribute('x2',x.toFixed(1)); e.style.opacity=c>0?(.2+.55*c).toFixed(2):0; });
  const lab=document.querySelector(L+'.jlab'),d=a*Math.PI/180,c=Math.cos(d),s=Math.sin(d); lab.setAttribute('transform','translate('+(cx+R*s*.97).toFixed(1)+',0) scale('+Math.max(c,.001).toFixed(3)+',1)'); lab.style.opacity=c>.15?Math.min(1,c*1.5).toFixed(2):0; }
function spin(id,t0,t1,a0,a1){ const o={a:a0}; jarSet(id,a0); tl.to(o,{a:a1,duration:t1-t0,ease:'sine.inOut',onUpdate:()=>jarSet(id,o.a)},t0); }
function jarDraw(id,t,dur){ const L='#'+id+' ',jo=document.querySelectorAll(L+'.jo'),o={p:0}; jo.forEach(e=>e.style.strokeDashoffset=1); gsap.set(L+'.jfill,'+L+'.mers,'+L+'.jlabw',{opacity:0});
  tl.to(o,{p:1,duration:dur,ease:'power2.inOut',onUpdate:()=>jo.forEach(e=>e.style.strokeDashoffset=(1-o.p).toFixed(4))},t).to(L+'.jfill,'+L+'.mers,'+L+'.jlabw',{opacity:1,duration:.6,ease:'sine.out'},t+dur*.55); }
// the gas sign: letters die one by one, each a single soft dip then a slow fade to a dark tube (eased, no strobe)
function flickerOut(id,t,dur){ const L='#'+id+' ',g=[...document.querySelectorAll(L+'.gl')]; g.forEach((e,k)=>{ const s=t+k*(dur/g.length); tl.to(e,{opacity:.45,duration:.22,ease:'sine.inOut'},s).to(e,{opacity:.95,duration:.2,ease:'sine.inOut'},s+.22).to(e,{opacity:.06,duration:.5,ease:'sine.inOut'},s+.5); });
  tl.to(L+'.halo',{opacity:0,duration:dur+.6,ease:'sine.inOut'},t); }
// ---- creator card as a product popup (2026-12-10): thumbnails pop in, units count up on the spoken number, view-to-sale lands on its line, category last. All HTML (no SVG transforms), eased, calm.
function hideRows(id,rows,cat,th){ const L='#'+id+' .lest '; rows.forEach(r=>gsap.set(L+'.r'+r,{opacity:0})); if(cat) gsap.set(L+'.cat',{opacity:0}); if(th) gsap.set(L+'.th',{opacity:0}); }
function thumbs(id,t){ const L='#'+id+' .lest ',T=gsap.utils.toArray(L+'.th'); gsap.set(L+'.th',{opacity:0,scale:.88,y:10,transformOrigin:'50% 50%'});
  tl.to(L+'.th1',{opacity:1,scale:1,y:0,duration:.4,ease:'power2.out'},t).to(L+'.th2',{opacity:1,scale:1,y:0,duration:.4,ease:'power2.out'},t+.14).to(L+'.th3',{opacity:1,scale:1,y:0,duration:.4,ease:'power2.out'},t+.28); sweepL(id,t+.1); }
function countUp(id,t,dur,row,to){ const R='#'+id+' .lest .r'+row+' ',F=document.querySelector(R+'.fw'),o={v:0},fmt=v=>Math.round(v).toLocaleString('en-US');
  F.textContent=fmt(0); gsap.set(R.trim(),{opacity:0});
  tl.to(R.trim(),{opacity:1,duration:.22,ease:'sine.out'},t-.12).to(o,{v:to,duration:dur,ease:'power2.out',onUpdate:()=>{F.textContent=fmt(o.v);},onReverseComplete:()=>{F.textContent=fmt(0);}},t); }
function landRow(id,t,row){ const R='#'+id+' .lest .r'+row+' '; gsap.set(R.trim(),{opacity:0}); gsap.set(R+'.fw',{scale:1.25,transformOrigin:'0 100%'});
  tl.to(R.trim(),{opacity:1,duration:.3,ease:'sine.out'},t).to(R+'.fw',{scale:1,duration:.3,ease:'power2.out'},t+.05); sweepL(id,t+.05); }
function landCat(id,t){ const C='#'+id+' .lest .cat'; gsap.set(C,{opacity:0}); tl.to(C,{opacity:1,duration:.35,ease:'sine.out'},t); }
