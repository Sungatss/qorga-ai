/* QORGA AI island library. Generated from app/qorga/islands.py (cd app && python -m qorga.islands); do not edit. */
(function(){var L={v:"7015bae7761c"};
L.fleet=function(R,$,D,K,FS,REDUCED){

const root=$('.c'), tip=$('.tip'), f=n=>Math.round(n*FS);
const LO=Math.log10(0.0002), SPLIT=0.2, F=0.58; // log scale up to 20% on 58% of width, linear above
// VE-04: points arrive as compact rows [id, risk, status, type#, shop#, fault#, label] + string tables; expanded once
// here, not inside draw() (draw runs again on every resize)
const PTS=D.cols ? D.points.map(a=>({id:a[0], r:a[1], s:['low','medium','high'][a[2]], type:D.cols.type[a[3]],
  shop:D.cols.shop[a[4]], fault:D.cols.fault[a[5]], label:a[6]===1})) : D.points;
function draw(){
  const W=root.clientWidth, H=D.height, m={l:12,r:12,t:10,b:f(30)}, w=W-m.l-m.r;
  if(w<40) return;  // not laid out yet: the ResizeObserver draws once it has a width
  const xs=v=>{ v=Math.max(v,0.0002); return v<SPLIT ? m.l+(Math.log10(v)-LO)/(Math.log10(SPLIT)-LO)*w*F : m.l+w*F+(v-SPLIT)/(1-SPLIT)*w*(1-F); };
  let s=`<svg width="${W}" height="${H}" role="img" aria-label="${D.aria}">`;
  const z20=xs(0.2), z50=xs(0.5);
  s+=`<rect x="${z20}" y="${m.t-6}" width="${z50-z20}" height="${H-m.t-m.b+12}" rx="10" fill="${K.serious_soft}"/>`;
  s+=`<rect x="${z50}" y="${m.t-6}" width="${W-m.r-z50}" height="${H-m.t-m.b+12}" rx="10" fill="${K.critical_soft}"/>`;
  [0.001,0.01,0.2,0.5,1].forEach(v=>{ const x=xs(v); s+=`<text x="${x}" y="${H-8}" text-anchor="middle" font-size="${f(12)}" fill="${K.ink3}">${v<0.01?(v*100).toFixed(1):Math.round(v*100)}%</text><line x1="${x}" x2="${x}" y1="${H-m.b+4}" y2="${H-m.b+8}" stroke="${K.axis}"/>`; });
  const cy=m.t+(H-m.t-m.b)/2, R0=3*(FS>1?1.15:1), placed=[];
const pts=PTS.slice().sort((a,b)=>a.r-b.r).map(p=>{ const x=xs(p.r); let k=0, y=cy;
    while(k<60){ y=cy+(k%2?1:-1)*Math.ceil(k/2)*(R0*2+0.6); if(!placed.some(q=>Math.abs(q.x-x)<R0*2+.4&&Math.abs(q.y-y)<R0*2+.4)) break; k++; }
    placed.push({x,y}); return {...p,x,y}; });
  const labels=[];
  pts.forEach((p,i)=>{ const st=p.s, col=st==='high'?K.critical:st==='medium'?K.serious:K.low, q=FS>1?1.2:1;
    let mk;
    if(st==='high') mk=`<path d="M${p.x} ${p.y-6.5*q}L${p.x+6*q} ${p.y+4.5*q}H${p.x-6*q}Z" fill="${col}"/>`;
    else if(st==='medium') mk=`<path d="M${p.x} ${p.y-6*q}L${p.x+6*q} ${p.y}L${p.x} ${p.y+6*q}L${p.x-6*q} ${p.y}Z" fill="${col}" stroke="${K.serious_edge}" stroke-width="1"/>`;
    else mk=`<circle cx="${p.x}" cy="${p.y}" r="${R0-0.6}" fill="${K.surface}" stroke="${col}" stroke-width="1.2"/>`;
    s+=`<g class="pt" data-i="${i}">${mk}<circle cx="${p.x}" cy="${p.y}" r="9" fill="transparent"/></g>`;
    if(p.label){ const near=labels.filter(q=>Math.abs(q-p.x)<46*FS).length; labels.push(p.x);
      s+=`<text x="${p.x}" y="${cy-14*FS-near*13*FS}" text-anchor="middle" font-size="${f(12)}" font-weight="600" fill="${K.ink}">${p.id}</text>`; } });
  s+=`</svg>`;
  root.innerHTML=s;
  root.querySelectorAll('.pt').forEach(g=>{ g.addEventListener('pointerenter',()=>{ const p=pts[+g.dataset.i];
      tip.innerHTML=`<b>${p.id}</b> <span class="m">${p.type}, ${p.shop}</span><br>${D.t_risk}: <b>${p.r<0.01?'<1%':Math.round(p.r*100)+'%'}</b><br><span class="m">${D.t_if}: ${p.fault}</span>`;
      tip.classList.add('on'); tip.style.left=Math.max(0,Math.min(p.x+10,W-tip.offsetWidth-4))+'px'; tip.style.top=Math.max(0,p.y-f(56))+'px'; });
    g.addEventListener('pointerleave',()=>tip.classList.remove('on'));
    ['pointerup','pointercancel'].forEach(t=>g.addEventListener(t,e=>{ if(e.pointerType==='touch') setTimeout(()=>tip.classList.remove('on'),1500); })); });
}
draw(); let rw; new ResizeObserver(()=>{ clearTimeout(rw); rw=setTimeout(draw,80); }).observe(R);

};
L.machine=function(R,$,D,K,FS,REDUCED){

const wrap=$('.wrap'), stage=$('.stage'), cv=$('.cv'), marks=$('.marks'), list=$('.parts'), info=$('.info'), say=$('.say');
const g=(cv.getContext&&cv.getContext('2d'))||null;
if(!g) return;                      // no canvas: the static list (.fb) stays visible
R.classList.add('live');
const PARTS=D.parts, byId={}; PARTS.forEach(p=>byId[p.id]=p);
// ------------------------------------------------------------ geometry (conceptual, not to scale)
const faces=[]; let EX=[0,0,0], SHELL=false;
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]], mul=(a,k)=>[a[0]*k,a[1]*k,a[2]*k];
let FM=null;   // VE-05: optional material override for small details (same part id: selection, readings and risk tint unchanged)
function face(pts,part){ const c=[0,1,2].map(i=>pts.reduce((a,p)=>a+p[i],0)/pts.length); faces.push({p:pts,part,ex:EX,shell:SHELL,c,m:FM}); }
function quad(a,b,c,d,part){ face([a,b,c,d],part); }
function tri(a,b,c,part){ face([a,b,c],part); }
function P3(axis,cx,cy,cz,t,u,rr){ const c=Math.cos(t)*rr, s=Math.sin(t)*rr; return axis==='x'?[cx+u,cy+c,cz+s]:axis==='y'?[cx+c,cy+u,cz+s]:[cx+c,cy+s,cz+u]; }
function cyl(cx,cy,cz,r,len,axis,seg,part,o={}){ const r2=o.r2??r, cap=o.cap!==false; const P=(t,u,rr)=>P3(axis,cx,cy,cz,t,u,rr);
  for(let i=0;i!==seg;i++){ const a=i/seg*2*Math.PI, b=(i+1)/seg*2*Math.PI;
    quad(P(a,-len/2,r),P(b,-len/2,r),P(b,len/2,r2),P(a,len/2,r2),part);
    if(cap){ tri(P(a,len/2,r2),P(b,len/2,r2),P(0,len/2,0),part); tri(P(b,-len/2,r),P(a,-len/2,r),P(0,-len/2,0),part); } } }
function tube(cx,cy,cz,r,ri,len,axis,seg,part){ const P=(t,u,rr)=>P3(axis,cx,cy,cz,t,u,rr);
  for(let i=0;i!==seg;i++){ const a=i/seg*2*Math.PI, b=(i+1)/seg*2*Math.PI;
    quad(P(a,-len/2,r),P(b,-len/2,r),P(b,len/2,r),P(a,len/2,r),part); quad(P(a,-len/2,ri),P(a,len/2,ri),P(b,len/2,ri),P(b,-len/2,ri),part);
    quad(P(a,len/2,r),P(b,len/2,r),P(b,len/2,ri),P(a,len/2,ri),part); quad(P(a,-len/2,ri),P(b,-len/2,ri),P(b,-len/2,r),P(a,-len/2,r),part); } }
function ob(c,ax,ay,az,hx,hy,hz,part){ const v=(i,j,k)=>add(add(add(c,mul(ax,i*hx)),mul(ay,j*hy)),mul(az,k*hz));
  quad(v(-1,-1,1),v(1,-1,1),v(1,1,1),v(-1,1,1),part); quad(v(1,-1,-1),v(-1,-1,-1),v(-1,1,-1),v(1,1,-1),part);
  quad(v(-1,1,1),v(1,1,1),v(1,1,-1),v(-1,1,-1),part); quad(v(-1,-1,-1),v(1,-1,-1),v(1,-1,1),v(-1,-1,1),part);
  quad(v(1,-1,1),v(1,-1,-1),v(1,1,-1),v(1,1,1),part); quad(v(-1,-1,-1),v(-1,-1,1),v(-1,1,1),v(-1,1,-1),part); }
const X=[1,0,0], Y=[0,1,0], Z=[0,0,1];
function box(cx,cy,cz,w,h,d,part){ ob([cx,cy,cz],X,Y,Z,w/2,h/2,d/2,part); }
function radial(axis,a){ return axis==='x'?[[0,Math.cos(a),Math.sin(a)],[0,-Math.sin(a),Math.cos(a)]]:axis==='y'?[[Math.cos(a),0,Math.sin(a)],[-Math.sin(a),0,Math.cos(a)]]:[[Math.cos(a),Math.sin(a),0],[-Math.sin(a),Math.cos(a),0]]; }
function bolts(cx,cy,cz,r,axis,n,part){ for(let i=0;i!==n;i++){ const a=i/n*2*Math.PI+0.3; const p=P3(axis,cx,cy,cz,a,0,r); cyl(p[0],p[1],p[2],0.035,0.06+0.02,axis,6,part); } }
function gear(cx,cy,cz,r,w,axis,teeth,part){ cyl(cx,cy,cz,r,w,axis,Math.max(20,teeth),part);
  const A=axis==='x'?X:axis==='y'?Y:Z; for(let i=0;i!==teeth;i++){ const a=i/teeth*2*Math.PI; const [rd,td]=radial(axis,a);
    ob(add([cx,cy,cz],mul(rd,r+0.035)),A,rd,td,w/2,0.04,0.028,part); } }
// VE-05: spiral volute (pump casing) and a twisted, tapered, thick blade (fan); conceptual, not to scale
function volute(cx,cy,cz,w,r0,r1,t0,seg,part){ const P=(t,u,rr)=>P3('x',cx,cy,cz,t,u,rr);
  for(let i=0;i!==seg;i++){ const a=t0+i/seg*2*Math.PI, b=t0+(i+1)/seg*2*Math.PI, ra=r0+(r1-r0)*i/seg, rb=r0+(r1-r0)*(i+1)/seg;
    quad(P(a,-w/2,ra),P(b,-w/2,rb),P(b,w/2,rb),P(a,w/2,ra),part);
    quad(P(a,w/2,ra),P(b,w/2,rb),P(b,w/2,0),P(a,w/2,0),part); quad(P(b,-w/2,rb),P(a,-w/2,ra),P(a,-w/2,0),P(b,-w/2,0),part); }
  quad(P(t0,-w/2,r0),P(t0,w/2,r0),P(t0,w/2,r1),P(t0,-w/2,r1),part); }   // the cutwater step where the scroll closes
function blade(a,z0,part){ const c=Math.cos(a), s=Math.sin(a), ST=[[0.25,0.1,0.95],[0.6,0.15,0.68],[0.97,0.18,0.42]];
  const p=(st,k,side)=>{ const [r,hc,pt]=ST[st]; const tw=k*hc*Math.cos(pt), z=z0+k*hc*Math.sin(pt)+side*0.014; return [c*r-s*tw, s*r+c*tw, z]; };
  for(let i=0;i!==2;i++){ quad(p(i,-1,1),p(i+1,-1,1),p(i+1,1,1),p(i,1,1),part); quad(p(i,1,-1),p(i+1,1,-1),p(i+1,-1,-1),p(i,-1,-1),part);
    quad(p(i,-1,-1),p(i+1,-1,-1),p(i+1,-1,1),p(i,-1,1),part); quad(p(i,1,1),p(i+1,1,1),p(i+1,1,-1),p(i,1,-1),part); }
  quad(p(2,-1,1),p(2,-1,-1),p(2,1,-1),p(2,1,1),part); }
const T=D.type; let GROUND=-1.0, CUT='z';
let LITE=null;
function motorHD(LOD){  // detailed TEFC induction motor (original procedural geometry, same part ids as the standard model)
  EX=[0,0,0]; SHELL=false; const sg=n=>Math.max(6,Math.round(n*LOD));
  SHELL=true; cyl(0,0,0,0.78,1.9,'x',sg(48),'housing');
  const NF=LOD>=1?36:LOD>=0.5?24:12; for(let i=0;i!==NF;i++){ const a=i/NF*2*Math.PI; if(Math.sin(a)<-0.62) continue; const [rd,td]=radial('x',a);
    ob(mul(rd,0.845),X,rd,td,0.9,0.07,0.012,'housing'); }
  tube(0.93,0,0,0.84,0.7,0.06,'x',sg(48),'housing'); tube(-0.93,0,0,0.84,0.7,0.06,'x',sg(48),'housing');
  cyl(0.15,0.88,0,0.05,0.16,'y',sg(10),'housing'); tube(0.15,1.04,0,0.12,0.07,0.05,'z',sg(16),'housing');
  for(let k=0;k!==(LOD<1?3:5);k++) tube(LOD<1?-0.5+k*0.5:-0.6+k*0.3,0,0,0.7,0.47,LOD<1?0.44:0.26,'x',sg(32),'stator');
  tube(0.86,0,0,0.6,0.48,0.14,'x',sg(24),'stator'); tube(-0.86,0,0,0.6,0.48,0.14,'x',sg(24),'stator'); SHELL=false;
  cyl(0,0,0,0.43,1.5,'x',sg(32),'rotor');
  for(let i=0;i!==18;i++){ const a=i/18*2*Math.PI; const [rd,td]=radial('x',a); ob(mul(rd,0.435),X,rd,td,0.76,0.012,0.02,'rotor'); }
  tube(0.77,0,0,0.45,0.3,0.05,'x',sg(28),'rotor'); tube(-0.77,0,0,0.45,0.3,0.05,'x',sg(28),'rotor'); cyl(0,0,0,0.11,2.3,'x',sg(16),'rotor');
  EX=[0.55,0,0]; SHELL=true; cyl(1.02,0,0,0.8,0.12,'x',sg(48),'bearing'); SHELL=false;
  cyl(1.13,0,0,0.5,0.1,'x',sg(32),'bearing',{r2:0.38}); cyl(1.2,0,0,0.26,0.07,'x',sg(24),'bearing'); bolts(1.08,0,0,0.7,'x',sg(8),'bearing');
  EX=[-0.5,0,0]; SHELL=true; cyl(-1.02,0,0,0.8,0.12,'x',sg(48),'bearing2'); SHELL=false; bolts(-1.08,0,0,0.7,'x',sg(8),'bearing2');
  EX=[-0.95,0,0]; SHELL=true; cyl(-1.4,0,0,0.8,0.56,'x',sg(40),'cowl',{r2:0.76,cap:false}); SHELL=false;
  for(let k=1;k<=4;k++) tube(-1.69,0,0,0.16*k+0.06,0.16*k+0.02,0.03,'x',sg(32),'cowl');
  for(let i=0;i!==8;i++){ const a=i/8*2*Math.PI; const [rd,td]=radial('x',a); ob(add([-1.69,0,0],mul(rd,0.4)),X,rd,td,0.016,0.36,0.012,'cowl'); }
  for(let i=0;i!==9;i++){ const a=i/9*2*Math.PI; const [rd,td]=radial('x',a); ob(add([-1.3,0,0],mul(rd,0.4)),X,rd,td,0.1,0.27,0.012,'cowl'); }
  EX=[1.0,0,0]; cyl(1.5,0,0,0.11,0.6,'x',sg(16),'coupling'); box(1.55,0.115,0,0.36,0.03,0.05,'coupling');
  cyl(1.86,0,0,0.3,0.24,'x',sg(32),'coupling'); bolts(1.98,0,0,0.21,'x',sg(6),'coupling');
  EX=[0,0.6,0]; box(0.25,0.95,0,0.62,0.3,0.56,'terminal'); box(0.25,1.13,0,0.68,0.06,0.62,'terminal');
  [[-0.28,-0.25],[0.28,-0.25],[-0.28,0.25],[0.28,0.25]].forEach(([dx,dz])=>cyl(0.25+dx,1.17,dz,0.025,0.04,'y',sg(6),'terminal'));
  cyl(0.25,0.92,0.33,0.07,0.16,'z',sg(12),'terminal'); cyl(0.25,0.92,0.42,0.09,0.05,'z',sg(12),'terminal');
  EX=[0,-0.35,0];
  [0.62,-0.62].forEach(sx=>[0.48,-0.48].forEach(sz=>{ box(sx,-0.82,sz,0.36,0.24,0.26,'base'); box(sx,-0.955,sz,0.46,0.04,0.36,'base'); }));
  box(0,-0.995,0,2.2,0.04,1.4,'base');
  GROUND=-1.02;

}
if(T==='motor' && D.hd){
  // level of detail: half the segments on narrow/touch screens; a ~1/3 mesh is drawn only while the view moves
  const full=(innerWidth<700||matchMedia('(pointer: coarse)').matches)?0.5:1;
  motorHD(full*0.35); LITE=faces.splice(0); motorHD(full);
} else if(T==='motor'){
  SHELL=true; cyl(0,0,0,0.8,1.9,'x',32,'housing');
  for(let i=0;i!==16;i++){ const a=i/16*2*Math.PI; if(Math.sin(a)<-0.55) continue; const [rd,td]=radial('x',a);
    ob(mul(rd,0.86),X,rd,td,0.86,0.07,0.017,'housing'); }
  FM='metal'; box(-0.45,0.05,0.9,0.5,0.3,0.02,'housing'); FM=null;                               // nameplate
  SHELL=false; cyl(-0.55,0.86,0,0.035,0.14,'y',8,'housing'); tube(-0.55,1.0,0,0.09,0.055,0.035,'z',14,'housing');   // lifting eye
  SHELL=true; cyl(0,0,0,0.68,1.55,'x',28,'stator'); SHELL=false;
  cyl(0,0,0,0.42,1.62,'x',22,'rotor');
  EX=[0.55,0,0]; cyl(1.03,0,0,0.73,0.16,'x',28,'bearing'); cyl(1.15,0,0,0.3,0.1,'x',18,'bearing');
  EX=[-0.5,0,0]; cyl(-1.03,0,0,0.73,0.16,'x',28,'bearing2');
  EX=[-0.95,0,0]; cyl(-1.36,0,0,0.75,0.5,'x',28,'cowl',{r2:0.7}); tube(-1.62,0,0,0.6,0.42,0.04,'x',20,'cowl');
  EX=[1.0,0,0]; cyl(1.48,0,0,0.1,0.6,'x',12,'coupling'); cyl(1.78,0,0,0.25,0.22,'x',20,'coupling'); bolts(1.89,0,0,0.17,'x',6,'coupling');
  EX=[0,0.6,0]; box(0.1,0.92,0,0.62,0.3,0.5,'terminal'); box(0.1,1.09,0,0.68,0.05,0.56,'terminal'); cyl(0.1,0.98,0.3,0.06,0.12,'z',8,'terminal');
  EX=[0,-0.35,0]; box(0.62,-0.84,0,0.34,0.2,1.32,'base'); box(-0.62,-0.84,0,0.34,0.2,1.32,'base'); box(0,-0.96,0,2.0,0.06,1.42,'base');
  GROUND=-1.0;
} else if(T==='pump'){
  SHELL=true; volute(0.7,0,0,0.56,0.72,0.98,0.95,36,'casing'); box(0.7,0.62,0.55,0.5,0.62,0.4,'casing');
  FM='metal'; tube(0.7,0,0,0.5,0.4,0.6,'x',24,'casing'); FM=null; SHELL=false;   // spiral volute around the impeller, wear-ring housing
  cyl(0.72,0,0,0.68,0.1,'x',26,'impeller'); for(let i=0;i!==7;i++){ const a=i/7*2*Math.PI; const [rd,td]=radial('x',a); ob(add([0.72,0,0],mul(rd,0.38)),X,rd,td,0.09,0.27,0.02,'impeller'); }
  EX=[0.55,0,0]; cyl(1.2,0,0,0.3,0.5,'x',22,'suction'); cyl(1.47,0,0,0.44,0.08,'x',26,'suction'); bolts(1.52,0,0,0.37,'x',8,'suction');
  EX=[0,0.5,0]; cyl(0.7,1.12,0.55,0.25,0.62,'y',22,'discharge'); cyl(0.7,1.45,0.55,0.38,0.08,'y',24,'discharge'); bolts(0.7,1.5,0.55,0.31,'y',8,'discharge');
  EX=[-0.25,0,0]; cyl(0.0,0,0,0.36,0.86,'x',24,'bearing'); for(let i=0;i!==4;i++){ const a=i/4*2*Math.PI+Math.PI/4; const [rd,td]=radial('x',a); ob(mul(rd,0.4),X,rd,td,0.4,0.06,0.02,'bearing'); }
  EX=[-0.6,0,0]; cyl(-0.62,0,0,0.09,0.42,'x',12,'coupling'); cyl(-0.86,0,0,0.22,0.2,'x',18,'coupling');
  EX=[-1.0,0,0]; cyl(-1.55,0,0,0.56,1.1,'x',28,'drive'); cyl(-2.15,0,0,0.5,0.12,'x',24,'drive');
  for(let i=0;i!==10;i++){ const a=i/10*2*Math.PI; if(Math.sin(a)<-0.5) continue; const [rd,td]=radial('x',a); ob(add([-1.55,0,0],mul(rd,0.6)),X,rd,td,0.5,0.05,0.014,'drive'); }
  EX=[0,-0.35,0]; box(-0.55,-1.2,0,3.4,0.1,1.3,'base'); box(0.7,-1.04,0,0.6,0.24,0.8,'base'); box(-1.55,-0.86,0,0.7,0.6,0.62,'base'); box(0,-0.88,0,0.4,0.56,0.5,'base');
  GROUND=-1.25;
} else if(T==='fan'){
  CUT='x';
  SHELL=true; tube(0,0,0,1.08,1.0,0.62,'z',40,'shroud'); EX=[0,0,0.45]; cyl(0,0,0.44,1.0,0.26,'z',40,'shroud',{cap:false,r2:1.22}); SHELL=false;
  EX=[0,0,0.25]; cyl(0,0,0.06,0.24,0.34,'z',18,'blades');
  for(let i=0;i!==7;i++) blade(i/7*2*Math.PI,0.06,'blades');
  cyl(0,0,0.32,0.24,0.18,'z',18,'blades',{r2:0.05});   // spinner
  EX=[0,0,-0.2]; cyl(0,0,-0.22,0.2,0.2,'z',18,'bearing');
  EX=[0,0,-0.6]; cyl(0,0,-0.6,0.34,0.62,'z',26,'drive'); for(let i=0;i!==4;i++){ const a=i/4*2*Math.PI+Math.PI/4; const [rd,td]=radial('z',a); ob(add([0,0,-0.2],mul(rd,0.66)),rd,td,Z,0.33,0.025,0.03,'drive'); }
  EX=[0,-0.3,0]; box(0,-1.32,0,0.22,0.42,0.22,'base'); box(0,-1.56,0,1.5,0.08,0.95,'base'); box(0.55,-1.3,0,0.08,0.44,0.08,'base'); box(-0.55,-1.3,0,0.08,0.44,0.08,'base');
  GROUND=-1.6;
} else {
  SHELL=true; box(0,0,0,1.9,1.3,1.25,'housing'); for(let i=-2;i<=2;i++){ box(i*0.36,-0.05,0.66,0.06,1.05,0.08,'housing'); box(i*0.36,-0.05,-0.66,0.06,1.05,0.08,'housing'); }
  [0.66,-0.66].forEach(z=>{ FM='dark'; tube(-0.5,-0.28,z,0.11,0.07,0.04,'z',10,'housing'); FM='inner'; cyl(-0.5,-0.28,z+(z>0?0.01:-0.01),0.07,0.012,'z',10,'housing'); });   // oil sight glass
  FM='dark'; cyl(0.78,-0.56,0.66,0.05,0.07,'z',6,'housing'); FM=null;                                                  // drain plug
  [-0.72,0.72].forEach(x=>{ box(x,0.72,0,0.07,0.14,0.22,'housing'); tube(x,0.84,0,0.09,0.05,0.06,'x',8,'housing'); });   // lifting lugs
  cyl(0.55,0.72,0,0.05,0.18,'y',8,'housing'); SHELL=false;
  gear(0,0.32,0,0.22,0.3,'x',14,'gears'); gear(0,-0.3,0,0.42,0.3,'x',26,'gears');
  cyl(0,0.32,0,0.07,1.8,'x',10,'input'); cyl(0,-0.3,0,0.1,1.8,'x',12,'output');
  EX=[0,0.55,0]; box(0,0.7,0,1.3,0.12,0.9,'cover'); for(let i=0;i!==4;i++) cyl((i%2?0.55:-0.55),0.78,(i>1?0.35:-0.35),0.04,0.06,'y',6,'cover');
  EX=[0.4,0,0]; cyl(1.0,0.32,0,0.27,0.12,'x',22,'bearing'); EX=[-0.4,0,0]; cyl(-1.0,-0.3,0,0.33,0.12,'x',24,'bearing');
  EX=[0.75,0,0]; cyl(1.3,0.32,0,0.08,0.5,'x',12,'input'); cyl(1.62,0.32,0,0.22,0.2,'x',20,'coupling'); bolts(1.72,0.32,0,0.15,'x',6,'coupling');
  EX=[-0.75,0,0]; cyl(-1.32,-0.3,0,0.12,0.55,'x',14,'output');
  EX=[0,-0.3,0]; box(0,-0.73,0,2.2,0.16,1.55,'base'); box(0.8,-0.8,0.62,0.3,0.06,0.25,'base'); box(-0.8,-0.8,0.62,0.3,0.06,0.25,'base');
  GROUND=-0.82;
}
// centre the model on its bounding box and fit it to the stage (rotation-safe radii)
{ let lo=[1e9,1e9,1e9], hi=[-1e9,-1e9,-1e9]; faces.forEach(fc=>fc.p.forEach(v=>{ for(let i=0;i!==3;i++){ lo[i]=Math.min(lo[i],v[i]); hi[i]=Math.max(hi[i],v[i]); } }));
  const C=[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2];
  faces.forEach(fc=>{ fc.p=fc.p.map(v=>[v[0]-C[0],v[1]-C[1],v[2]-C[2]]); }); if(LITE) LITE.forEach(fc=>{ fc.p=fc.p.map(v=>[v[0]-C[0],v[1]-C[1],v[2]-C[2]]); });   // fc.c stays in model space: the cut plane does not move
  GROUND-=C[1]; var RXZ=0, RY=0; faces.forEach(fc=>fc.p.forEach(v=>{ RXZ=Math.max(RXZ,Math.hypot(v[0],v[2])); RY=Math.max(RY,Math.abs(v[1])); })); }
// ------------------------------------------------------------ view state
const DEF={yaw:-0.62,pitch:0.3,zoom:1}; let yaw=DEF.yaw, pitch=DEF.pitch, zoom=1, ex=0, exT=0, cut=false, sel=null;
const dpr=Math.min(2,window.devicePixelRatio||1);
const nrm=v=>{ const l=Math.hypot(...v)||1; return v.map(q=>q/l); };
const L=nrm([0.45,0.75,0.55]), FL=nrm([-0.6,0.15,0.45]), HV=nrm([L[0],L[1],L[2]+1]);
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const MAT={housing:'body',stator:'inner',rotor:'metal',bearing:'metal',bearing2:'metal',coupling:'dark',terminal:'body',cowl:'body',base:'base',
  casing:'body',impeller:'metal',suction:'body',discharge:'body',drive:'body',shroud:'body',blades:'metal',gears:'metal',input:'dark',output:'dark',cover:'body'};
const stageBg=hex(K.mist);
function mix(a,b,k){ return [a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k]; }
const baseCol={}; function colOf(p,m){ const key=p+'|'+(m||''); if(baseCol[key]) return baseCol[key]; if(!MAT[p]) return null;
  let c=hex(K.mat[m||MAT[p]]); const h=byId[p]; if(h&&h.level==='high') c=mix(c,hex(K.critical),0.72); else if(h&&h.level==='medium') c=mix(c,hex(K.serious),0.68);
  return baseCol[key]=c; }
faces.forEach(fc=>{ fc.col=colOf(fc.part,fc.m); }); if(LITE) LITE.forEach(fc=>{ fc.col=colOf(fc.part,fc.m); });   // resolved once, not per frame
let drawn=[], stats=[];
function rot(v){ let [x,y,z]=v; const cy=Math.cos(yaw), sy=Math.sin(yaw); [x,z]=[x*cy+z*sy,-x*sy+z*cy];
  const cp=Math.cos(pitch), sp=Math.sin(pitch); [y,z]=[y*cp-z*sp,y*sp+z*cp]; return [x,y,z]; }
function render(){
  const t0=performance.now();
  const W=stage.clientWidth, H=stage.clientHeight; if(!W||!H) return;
  if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){ cv.width=Math.round(W*dpr); cv.height=Math.round(H*dpr); }
  g.setTransform(dpr,0,0,dpr,0,0); g.clearRect(0,0,W,H);
  const S=Math.min(W/(2.08*RXZ), H*0.78/(2*(RY*0.96+RXZ*0.3)))*zoom*(1-0.2*ex), ox=W/2, oy=H*0.53, f=7;
  const proj=v=>{ const k=f/(f-v[2]); return [ox+v[0]*S*k, oy-v[1]*S*k]; };
  const gp=proj(rot([0,GROUND,0])), sr=S*1.9;
  const grd=g.createRadialGradient(gp[0],gp[1],2,gp[0],gp[1],sr); grd.addColorStop(0,K.contact); grd.addColorStop(1,'rgba(0,0,0,0)');
  g.fillStyle=grd; g.beginPath(); g.ellipse(gp[0],gp[1],sr,sr*0.2,0,0,2*Math.PI); g.fill();
  const ef=ex;
  const vis=[];
  for(const fc of (moving&&LITE&&R.dataset.lite!=='off'?LITE:faces)){ if(cut&&fc.shell&&fc.c[CUT==='x'?0:2]>0.02) continue;
    const r=fc.p.map(v=>rot([v[0]+fc.ex[0]*ef,v[1]+fc.ex[1]*ef,v[2]+fc.ex[2]*ef]));
    let z=0; for(const v of r) z+=v[2]; vis.push({r,z:z/r.length,fc}); }
  vis.sort((a,b)=>a.z-b.z);
  drawn=[];
  const [amb,kd]=K.shade, spk=amb<0.7?0.32:0.2;
  for(const it of vis){ const a=it.r[0], b=it.r[1], c=it.r[2];
    let n=nrm([(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]),(b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]),(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])]);
    if(n[2]<0) n=n.map(q=>-q);
    const dif=Math.max(0,n[0]*L[0]+n[1]*L[1]+n[2]*L[2]), fil=Math.max(0,n[0]*FL[0]+n[1]*FL[1]+n[2]*FL[2])*0.12;
    const sp=Math.pow(Math.max(0,n[0]*HV[0]+n[1]*HV[1]+n[2]*HV[2]),30)*spk*255;
    let col=it.fc.col||[200,205,210]; if(sel&&it.fc.part!==sel) col=mix(col,stageBg,0.5);
    const sh=amb+kd*dif+fil; const rgb=`rgb(${Math.min(255,col[0]*sh+sp)|0},${Math.min(255,col[1]*sh+sp)|0},${Math.min(255,col[2]*sh+sp)|0})`;
    const pts=it.r.map(proj); g.beginPath(); pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1])); g.closePath();
    g.fillStyle=rgb; g.fill(); g.strokeStyle=(sel===it.fc.part)?K.accent_text:rgb; g.lineWidth=(sel===it.fc.part)?0.9:0.6; g.stroke();
    drawn.push({pts,part:it.fc.part,z:it.z}); }
  placeMarks(vis,proj);
  const ms=performance.now()-t0; stats.push(ms); if(stats.length>40) stats.shift();
  R.dataset.renderMs=(stats.reduce((a,b)=>a+b,0)/stats.length).toFixed(2); R.dataset.faces=String(faces.length); if(LITE) R.dataset.liteFaces=String(LITE.length);
  R.dataset.view=JSON.stringify({yaw:+yaw.toFixed(3),pitch:+pitch.toFixed(3),zoom:+zoom.toFixed(3),ex:+ex.toFixed(3),cut,sel});
}
let moving=false, still=0; function moved(){ if(!LITE) return; moving=true; clearTimeout(still); still=setTimeout(()=>{ moving=false; ask(); },160); }
let req=0; function ask(){ if(R.isConnected===false) return; if(!req) req=requestAnimationFrame(()=>{ req=0; if(R.isConnected===false) return; render(); }); }
// ------------------------------------------------------------ hotspots (focusable), parts list, info panel
// part tooltip: name, what it is, linked evidence (hover / keyboard focus)
const tip3=$('.tip3'); tip3.id='q3t'+Math.random().toString(36).slice(2,9);
function tipHtml(p){ const r=p.readings[0];
  return `<b>${p.name}</b><span>${p.desc||''}</span>`+(r?`<em>${r.name}: ${r.value}${r.short?', '+r.dev:''}</em>`:`<em class="n">${D.t.tip_none}</em>`)+(p.num?`<small>${D.t.region}</small>`:''); }
function showTip(id,x,y){ const p=byId[id]; if(!p){ hideTip(); return; } tip3.innerHTML=tipHtml(p); tip3.hidden=false;
  const sw=stage.clientWidth, sh=stage.clientHeight, tw=tip3.offsetWidth, th=tip3.offsetHeight; let L=x+14, T=y+14;
  if(L+tw>sw-8) L=x-tw-14; if(T+th>sh-8) T=y-th-14; tip3.style.left=Math.max(8,Math.min(L,sw-tw-8))+'px'; tip3.style.top=Math.max(8,T)+'px'; }
function hideTip(){ tip3.hidden=true; }
function tipAt(el,id){ const a=el.getBoundingClientRect(), s=stage.getBoundingClientRect(); showTip(id, a.left+a.width/2-s.left, Math.min(a.top+a.height/2-s.top, s.height-8)); }
function tipOn(el,id){ el.setAttribute('aria-describedby',tip3.id);
  el.addEventListener('mouseenter',()=>tipAt(el,id)); el.addEventListener('mouseleave',hideTip);
  el.addEventListener('focus',()=>tipAt(el,id)); el.addEventListener('blur',hideTip); }
cv.addEventListener('pointermove',e=>{ if(drag||e.pointerType!=='mouse') return; const r=cv.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top;
  let id=null; for(let i=drawn.length-1;i>=0;i--){ if(inPoly(x,y,drawn[i].pts)){ id=drawn[i].part; break; } }
  if(id&&byId[id]){ showTip(id,x,y); cv.style.cursor='pointer'; } else { hideTip(); cv.style.cursor=''; } });
cv.addEventListener('pointerleave',hideTip); cv.addEventListener('pointerdown',hideTip);
wrap.addEventListener('keydown',e=>{ if(e.key==='Escape') hideTip(); });
const markEls={};
PARTS.filter(p=>p.num).forEach(p=>{ const b=document.createElement('button'); b.type='button'; b.className='hs '+p.level; b.textContent=p.num;
  b.setAttribute('aria-label',p.num+': '+p.name+(p.readings.length?', '+p.readings[0].short:''));
  b.addEventListener('click',e=>{ e.stopPropagation(); select(sel===p.id?null:p.id); }); marks.appendChild(b); markEls[p.id]=b; tipOn(b,p.id); });
function placeMarks(vis,proj){ for(const id in markEls){ const own=vis.filter(v=>v.fc.part===id); const el=markEls[id];
    if(!own.length){ el.style.display='none'; continue; } el.style.display='';
    const front=own.slice(Math.floor(own.length*0.7)); const pts=front.flatMap(v=>v.r); const c=[0,1,2].map(i=>pts.reduce((a,p)=>a+p[i],0)/pts.length);
    const p=proj(c); el.style.transform=`translate(${p[0]}px,${p[1]}px) translate(-50%,-50%)`; el.classList.toggle('on',sel===id);
    let top=null; for(let i=drawn.length-1;i>=0;i--){ if(inPoly(p[0],p[1],drawn[i].pts)){ top=drawn[i].part; break; } } el.classList.toggle('behind',top!==null&&top!==id); } }
const partBtns={};
PARTS.forEach(p=>{ const b=document.createElement('button'); b.type='button'; b.className='pt '+(p.num?p.level:'none')+(p.readings.length?'':' empty'); b.setAttribute('aria-pressed','false');
  b.innerHTML=(p.num?`<i aria-hidden="true">${p.num}</i>`:'<i class="d" aria-hidden="true"></i>')+`<span>${p.name}</span>`+(p.readings.length?`<small>${p.readings[0].short}</small>`:'');
  b.addEventListener('click',()=>select(sel===p.id?null:p.id)); list.appendChild(b); partBtns[p.id]=b; tipOn(b,p.id); });
function select(id){ sel=id; Object.entries(partBtns).forEach(([k,b])=>b.setAttribute('aria-pressed',String(k===id)));
  if(!id){ info.hidden=true; say.textContent=''; ask(); return; }
  const p=byId[id]; const rows=p.readings.length? p.readings.map(r=>`<li><span>${r.name}</span><em class="${r.cls}">${r.short||'—'}</em><small>${r.value}${r.norm?', '+r.norm:''}${r.freshness?'<br>'+r.freshness:''}</small></li>`).join('') : `<li class="none">${D.t.no_read}</li>`;
  info.innerHTML=`<div class="ih"><b>${p.name}</b><button type="button" class="x" aria-label="${D.t.close}"><span aria-hidden="true">close</span></button></div>${p.num?`<p class="rg">${D.t.region}</p>`:''}<ul>${rows}</ul><p>${D.t.concept}</p>`;
  info.hidden=false; info.querySelector('.x').addEventListener('click',()=>{ select(null); cv.focus(); });
  say.textContent=p.name+'. '+(p.readings.map(r=>r.name+' '+r.value+(r.norm?', '+r.norm:'')+', '+r.dev+(r.freshness?', '+r.freshness:'')).join('; ')||D.t.no_read); ask(); }
// ------------------------------------------------------------ controls
const btn=q=>$('.tb .'+q);
btn('zin').addEventListener('click',()=>{ zoom=Math.min(2.4,zoom*1.2); ask(); });
btn('zout').addEventListener('click',()=>{ zoom=Math.max(0.6,zoom/1.2); ask(); });
btn('reset').addEventListener('click',reset);
btn('expl').addEventListener('click',()=>setExplode(exT?0:1));
btn('cut').addEventListener('click',()=>{ cut=!cut; btn('cut').setAttribute('aria-pressed',String(cut)); ask(); });
const fsb=btn('full');
if(!wrap.requestFullscreen){ fsb.hidden=true; } else {
  fsb.addEventListener('click',()=>{ if(document.fullscreenElement) document.exitFullscreen(); else wrap.requestFullscreen().catch(()=>{}); });
  wrap.addEventListener('fullscreenchange',()=>{ const on=document.fullscreenElement===wrap; wrap.classList.toggle('fs',on); fsb.setAttribute('aria-pressed',String(on));
    fsb.querySelector('span').textContent=on?'fullscreen_exit':'fullscreen'; setTimeout(ask,30); }); }
function reset(){ yaw=DEF.yaw; pitch=DEF.pitch; zoom=1; cut=false; btn('cut').setAttribute('aria-pressed','false'); setExplode(0); select(null); ask(); }
// explode: 300 ms on-screen morph, cubic-bezier(0.77,0,0.175,1); retargets from the current value; instant under reduced motion
function bez(x1,y1,x2,y2){ return t=>{ const cx=u=>3*(1-u)*(1-u)*u*x1+3*(1-u)*u*u*x2+u*u*u, cy=u=>3*(1-u)*(1-u)*u*y1+3*(1-u)*u*u*y2+u*u*u;
  let a=0,b=1,u=t; for(let i=0;i!==24;i++){ u=(a+b)/2; if(cx(u)>t) b=u; else a=u; } return cy(u); }; }
const inOut=bez(0.77,0,0.175,1), out=bez(0.23,1,0.32,1); let exAnim=0;
function setExplode(target){ exT=target; btn('expl').setAttribute('aria-pressed',String(!!target)); cancelAnimationFrame(exAnim);
  if(REDUCED){ ex=target; ask(); return; } const e0=ex, t0=performance.now(), dur=300;
  (function step(now){ if(R.isConnected===false) return; const k=Math.min(1,Math.max(0,now-t0)/dur); ex=e0+(target-e0)*inOut(k); render(); if(k!==1) exAnim=requestAnimationFrame(step); })(t0); }
let drag=null;
cv.addEventListener('pointerdown',e=>{ drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false}; cv.setPointerCapture(e.pointerId); cv.classList.add('grab'); });
cv.addEventListener('pointermove',e=>{ if(!drag) return; const dx=e.clientX-drag.x, dy=e.clientY-drag.y; if(Math.abs(dx)+Math.abs(dy)>4) drag.moved=true;
  yaw=drag.yaw+dx*0.01; if(e.pointerType!=='touch'||document.fullscreenElement) pitch=Math.max(-0.25,Math.min(1.15,drag.pitch+dy*0.006)); if(drag.moved) moved(); ask(); });
cv.addEventListener('pointerup',e=>{ const d=drag; drag=null; cv.classList.remove('grab'); if(d&&!d.moved) pick(e); });
cv.addEventListener('pointercancel',()=>{ drag=null; cv.classList.remove('grab'); });
function inPoly(x,y,pts){ let c=false; for(let i=0,j=pts.length-1;i!==pts.length;j=i++){ const a=pts[i], b=pts[j];
  if(((a[1]>y)!==(b[1]>y)) && (x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])) c=!c; } return c; }
function pick(e){ const r=cv.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top;
  for(let i=drawn.length-1;i>=0;i--){ if(inPoly(x,y,drawn[i].pts)){ const id=drawn[i].part; if(byId[id]) select(sel===id?null:id); return; } } select(null); }
cv.addEventListener('wheel',e=>{ if(!document.fullscreenElement) return; e.preventDefault(); zoom=Math.max(0.6,Math.min(2.4,zoom*(e.deltaY>0?1/1.1:1.1))); moved(); ask(); },{passive:false});
const ids=PARTS.map(p=>p.id);
cv.addEventListener('keydown',e=>{ const k=e.key; let used=true;
  if(k==='ArrowLeft') yaw-=0.15; else if(k==='ArrowRight') yaw+=0.15; else if(k==='ArrowUp') pitch=Math.max(-0.25,pitch-0.1); else if(k==='ArrowDown') pitch=Math.min(1.15,pitch+0.1);
  else if(k==='+'||k==='=') zoom=Math.min(2.4,zoom*1.2); else if(k==='-'||k==='_') zoom=Math.max(0.6,zoom/1.2); else if(k==='0') { reset(); }
  else if(k==='e'||k==='E'||k==='у'||k==='У') setExplode(exT?0:1); else if(k==='c'||k==='C'||k==='с'||k==='С') btn('cut').click();
  else if(k==='Escape') select(null); else if(/^[1-9]$/.test(k)&&ids[+k-1]) select(ids[+k-1]); else used=false;
  if(used){ e.preventDefault(); if(/^Arrow|^[+=_-]$/.test(k)) moved(); ask(); } });
// first view: the model settles into place once (500 ms ease-out), skipped under reduced motion
if(REDUCED){ render(); } else { const y1=yaw, y0=yaw-0.7, t0=performance.now();
  (function step(now){ if(R.isConnected===false) return; const k=Math.min(1,Math.max(0,now-t0)/500); yaw=y0+(y1-y0)*out(k); render(); if(k!==1) requestAnimationFrame(step); })(t0); }
let rw; new ResizeObserver(()=>{ clearTimeout(rw); rw=setTimeout(ask,60); }).observe(stage);

};
L.timeline=function(R,$,D,K,FS,REDUCED){

const root=$('.c'), tip=$('.tip'), f=n=>Math.round(n*FS);
function fmt(v){ if(v===null||v===undefined) return '—'; return D.pct ? (v<1?'<1%':v.toFixed(v<10?1:0)+'%') : v.toFixed(D.dec)+(D.unit?' '+D.unit:''); }
const n=D.x.length, last=(D.upto===null?n-1:D.upto);
let shown=(D.upto!==null && D.from!==null && !REDUCED) ? Math.min(D.from,last) : last;
function dd(d){ return d.slice(8,10)+'.'+d.slice(5,7); }
function draw(){
  const W=root.clientWidth, H=D.height, m={l:f(44),r:D.rpad*FS,t:f(14)+(D.readout?f(22):0),b:f(26)}, w=W-m.l-m.r, h=H-m.t-m.b;
  if(w<40) return;  // not laid out yet (hidden column / tab): the ResizeObserver draws once it has a width
  const xs=i=>m.l+(n<2?w/2:i*w/(n-1));
  let lo=D.ymin, hi=D.ymax;
  if(lo===null||hi===null){ const all=[]; D.series.forEach(s=>s.values.forEach(v=>v!==null&&all.push(v)));
    if(D.band){D.band.lo.forEach(v=>v!==null&&all.push(v)); D.band.hi.forEach(v=>v!==null&&all.push(v));}
    const a=Math.min(...all), b=Math.max(...all), p=(b-a||1)*0.12; lo=lo??(a>=0?Math.max(0,a-p):a-p); hi=hi??b+p; }
  const ys=v=>m.t+h-(v-lo)/(hi-lo)*h;
  let s=`<svg width="${W}" height="${H}" role="img" aria-label="${D.aria}">`;
  const tk=[]; if(D.dec===0&&!D.pct){ const st=Math.max(1,Math.ceil((hi-lo)/4)); for(let v=Math.ceil(lo);v<=hi;v+=st) tk.push(v); } else { for(let k=0;k<=4;k++) tk.push(lo+(hi-lo)*k/4); }
  for(const v of tk){ const y=ys(v);
    s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${y}" y2="${y}" stroke="${K.grid}"/><text x="${m.l-8}" y="${y+4}" text-anchor="end" font-size="${f(12)}" fill="${K.ink3}">${D.pct?Math.round(v)+'%':v.toFixed(D.tickdec)}</text>`; }
  const step=Math.max(1,Math.round(n/(W<520?3:5)));
  for(let i=0;i<n;i+=step){ s+=`<text x="${xs(i)}" y="${H-6}" text-anchor="middle" font-size="${f(12)}" fill="${K.ink3}">${dd(D.x[i])}</text>`; }
  (D.thresholds||[]).forEach(t=>{ const y=ys(t.y); if(y<m.t||y>m.t+h) return;
    s+=`<line x1="${m.l}" x2="${W-m.r}" y1="${y}" y2="${y}" stroke="${t.color}" stroke-dasharray="3 4" stroke-width="1"/><text x="${W-m.r+6}" y="${y+4}" font-size="${f(12)}" fill="${t.text||t.color}">${t.label}</text>`; });
  if(D.band){ let top='',bot=''; D.band.hi.forEach((v,i)=>{ if(v!==null) top+=(top?'L':'M')+xs(i)+' '+ys(v); });
    for(let i=D.band.lo.length-1;i>=0;i--){ const v=D.band.lo[i]; if(v!==null) bot+='L'+xs(i)+' '+ys(v); }
    if(top) s+=`<path d="${top}${bot}Z" fill="${K.sunken}" opacity=".9"/>`; }
  (D.marks||[]).forEach(mk=>{ if(mk.i>shown) return; const x=xs(mk.i);
    s+=`<line x1="${x}" x2="${x}" y1="${m.t}" y2="${m.t+h}" stroke="${K.ink3}" stroke-dasharray="2 3"/><text x="${x+5}" y="${m.t+f(11)}" font-size="${f(12)}" fill="${K.ink2}">${mk.label}</text>`; });
  D.series.forEach((se,j)=>{ let d='', pen=false; se.values.forEach((v,i)=>{ if(v===null||i>shown){pen=false;return;} d+=(pen?'L':'M')+xs(i).toFixed(1)+' '+ys(v).toFixed(1); pen=true; });
    s+=`<path d="${d}" fill="none" stroke="${se.color}" stroke-width="${(se.width||2)*(FS>1?1.2:1)}" stroke-linejoin="round" stroke-linecap="round" ${se.dash?'stroke-dasharray="4 4"':''}/>`;
    if(se.label){ let li=Math.min(shown,se.values.length-1); while(li>0&&se.values[li]===null) li--; if(se.values[li]!==null)
      s+=`<circle cx="${xs(li)}" cy="${ys(se.values[li])}" r="${f(4)}" fill="${se.color}" stroke="${K.surface}" stroke-width="2"/><text x="${xs(li)+8}" y="${ys(se.values[li])+4}" font-size="${f(12)}" font-weight="600" fill="${K.ink}">${se.label}</text>`; } });
  if(D.upto!==null){ const x=xs(shown); s+=`<line x1="${x}" x2="${x}" y1="${m.t}" y2="${m.t+h}" stroke="${K.ink}" stroke-width="1.5"/>`;
    if(D.readout){ const v=D.series[0].values[shown]; s+=`<text x="${m.l}" y="${f(16)}" font-size="${f(15)}" font-weight="500" fill="${K.ink}">${D.x[shown].slice(8,10)}.${D.x[shown].slice(5,7)}.${D.x[shown].slice(0,4)}: ${fmt(v)}</text>`; } }
  s+=`<line id="cx" x1="0" x2="0" y1="${m.t}" y2="${m.t+h}" stroke="${K.ink3}" stroke-width="1" opacity="0"/>`;
  D.series.forEach((se,j)=>{ s+=`<circle id="pt${j}" r="${f(4)}" fill="${se.color}" stroke="${K.surface}" stroke-width="2" opacity="0"/>`; });
  s+=`<rect id="hit" x="${m.l}" y="${m.t}" width="${w}" height="${h}" fill="transparent"/></svg>`;
  root.innerHTML=s;
  const hit=root.querySelector('#hit'), cx=root.querySelector('#cx');
  function at(ev){ const r=root.getBoundingClientRect(); const px=ev.clientX-r.left; let i=Math.round((px-m.l)/(n<2?1:w/(n-1))); i=Math.max(0,Math.min(shown,i));
    cx.setAttribute('x1',xs(i)); cx.setAttribute('x2',xs(i)); cx.setAttribute('opacity','.6');
    let html=`<div class="m">${D.x[i].slice(8,10)}.${D.x[i].slice(5,7)}.${D.x[i].slice(0,4)}</div>`;
    D.series.forEach((se,j)=>{ const v=se.values[i], p=root.querySelector('#pt'+j); if(v===null){p.setAttribute('opacity','0');} else {p.setAttribute('cx',xs(i)); p.setAttribute('cy',ys(v)); p.setAttribute('opacity','1');}
      html+=`<div><span style="display:inline-block;width:8px;height:2px;background:${se.color};vertical-align:middle;margin-right:6px"></span>${se.name}: <b>${fmt(v)}</b></div>`; });
    tip.innerHTML=html; tip.classList.add('on'); const tx=Math.min(xs(i)+12, W-tip.offsetWidth-4); tip.style.left=Math.max(0,tx)+'px'; tip.style.top=(m.t)+'px'; }
  hit.addEventListener('pointermove',at); ['pointerup','pointercancel'].forEach(t=>hit.addEventListener(t,e=>{ if(e.pointerType==='touch') setTimeout(()=>hit.dispatchEvent(new Event('pointerleave')),1500); }));
  hit.addEventListener('pointerleave',()=>{ tip.classList.remove('on'); cx.setAttribute('opacity','0'); root.querySelectorAll('[id^=pt]').forEach(p=>p.setAttribute('opacity','0')); });
}
draw();
if(shown!==last){ const t0=performance.now(), a=shown, per=D.per||110;
  (function step(now){ const k=Math.min(last, a+Math.floor(Math.max(0,now-t0)/per)); if(k!==shown){ shown=k; draw(); } if(k!==last) requestAnimationFrame(step); })(t0); }
let rw; new ResizeObserver(()=>{ clearTimeout(rw); rw=setTimeout(draw,80); }).observe(R);

};
window.QORGA_LIB=L;})();
