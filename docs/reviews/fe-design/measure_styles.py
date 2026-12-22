#!/usr/bin/env python3
"""Read-only: which text sizes, colours, corners, gaps and icon sizes the locked screens really use (inside the phone frames only).

Usage: python3 -B docs/reviews/fe-design/measure_styles.py [--json]   (prints totals over all confirmed boards)
"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scan_screens as S
S.JS = r"""
<script>window.addEventListener('load',()=>setTimeout(()=>{
const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
const hex=s=>{cv.clearRect(0,0,1,1);cv.fillStyle='#000';cv.fillStyle=s;cv.fillRect(0,0,1,1);const d=cv.getImageData(0,0,1,1).data;if(!d[3])return null;return '#'+[0,1,2].map(i=>d[i].toString(16).padStart(2,'0')).join('').toUpperCase()+(d[3]<250?'/'+Math.round(d[3]/2.55)+'%':'')};
const all=[...document.querySelectorAll('body *')];
const bar=all.filter(e=>/^DK Bond Tracker$|^Goals$/.test((e.innerText||'').trim())&&e.children.length===0);
const frames=new Set();for(const b of bar){for(let n=b;n&&n!==document.body;n=n.parentElement){const r=n.getBoundingClientRect();if(r.height>600&&r.width>330&&r.width<=430){frames.add(n);break}}}
const top=[...frames].filter(f=>![...frames].some(g=>g!==f&&g.contains(f)));
const o={frames:top.length,text:{},family:{},ink:{},fill:{},border:{},radius:{},gap:{},icon:{},iconfam:{},shadow:{},lineheight:{},tracking:{},control:{},cardpad:{}};
const add=(k,v)=>{if(v!=null&&v!=='')o[k][v]=(o[k][v]||0)+1};
for(const f of top)for(const e of [f,...f.querySelectorAll('*')]){const r=e.getBoundingClientRect(),s=getComputedStyle(e);if(!r.width||!r.height||s.visibility==='hidden'||e.closest('svg')&&e.tagName!=='svg')continue;
 const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
 if(own){if(/Material/.test(s.fontFamily)){add('icon',parseFloat(s.fontSize));add('iconfam',s.fontFamily.split(',')[0].replace(/"/g,'')+(/"FILL" 1/.test(s.fontVariationSettings)?' filled':''))}else{add('text',parseFloat(s.fontSize)+'/'+s.fontWeight);add('family',s.fontFamily.split(',')[0].replace(/"/g,''));const z=parseFloat(s.fontSize);add('lineheight',z+': '+(s.lineHeight==='normal'?'normal':(parseFloat(s.lineHeight)/z).toFixed(2)));if(s.letterSpacing!=='normal')add('tracking',z+': '+(parseFloat(s.letterSpacing)/z).toFixed(3)+'em '+s.textTransform)}add('ink',hex(s.color))}
 if(e.tagName==='svg'){add('icon',Math.round(r.width));add('iconfam','inline svg')}
 add('fill',hex(s.backgroundColor));
 if(parseFloat(s.borderTopWidth)||parseFloat(s.borderBottomWidth)||parseFloat(s.borderLeftWidth))add('border',hex(parseFloat(s.borderTopWidth)?s.borderTopColor:parseFloat(s.borderBottomWidth)?s.borderBottomColor:s.borderLeftColor));
 if(s.borderTopLeftRadius!=='0px'&&(hex(s.backgroundColor)||parseFloat(s.borderTopWidth))){const q=parseFloat(s.borderTopLeftRadius);add('radius',/%/.test(s.borderTopLeftRadius)||q>=r.height/2-1?'round':(/BUTTON|^A$/.test(e.tagName)?'button ':/INPUT|SELECT|TEXTAREA/.test(e.tagName)?'field ':'box ')+q)}
 if(/^(BUTTON|INPUT|SELECT|TEXTAREA)$/.test(e.tagName)&&r.width>70)add('control',e.tagName.toLowerCase()+' '+Math.round(r.height));
 if(parseFloat(s.borderTopLeftRadius)===12&&r.width>300&&hex(s.backgroundColor))add('cardpad',parseFloat(s.paddingTop)+' '+parseFloat(s.paddingLeft));
 for(const g of [s.rowGap,s.columnGap,s.paddingTop,s.paddingLeft,s.paddingBottom,s.paddingRight])if(g&&g!=='normal'&&parseFloat(g))add('gap',Math.round(parseFloat(g)*10)/10);
 if(s.boxShadow!=='none'&&/[1-9]px/.test(s.boxShadow))add('shadow',s.boxShadow.replace(/rgba\(0, 0, 0, 0\) 0px 0px 0px 0px,? ?/g,''))}
parent.postMessage(JSON.stringify(o),'*')},2500))</script>"""
C = S.ROOT / "design/frontend/stitch/confirmed"
files = sorted(C.glob("*/*all_sections.html")) + [C / "goals/goals_single_page_base.html", C / "app_frame/static_layout.html"]
tot, per = collections.defaultdict(collections.Counter), {}
for p in files:
    r = S.scan(p, 1600)
    per[p.name] = r
    for k, v in r.items():
        if isinstance(v, dict):
            for a, n in v.items(): tot[k][a] += n
if "--json" in sys.argv:
    print(json.dumps(per, ensure_ascii=False))
else:
    print("frames:", {k: v.get("frames", v) for k, v in per.items()})
    for k, c in tot.items(): print(f"\n{k} ({len(c)}):", ", ".join(f"{a} ×{n}" for a, n in c.most_common(34)))
