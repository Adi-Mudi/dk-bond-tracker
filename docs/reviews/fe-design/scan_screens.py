#!/usr/bin/env python3
"""Read-only facts about the locked screens, measured in a real browser (headless Chrome, 412 px wide).

Reads design/frontend/stitch/confirmed/**, writes nothing there. Prints one JSON object per page: text contrast below WCAG AA,
touch targets drawn below 48 x 48 dp, controls without a name in the HTML, "lorem ipsum" copy, horizontal overflow, states found.
Usage: python3 -B docs/reviews/fe-design/scan_screens.py [width] [file ...]
"""
import json, re, subprocess, sys, tempfile, html
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
JS = r"""
<script>window.addEventListener('load',()=>setTimeout(()=>{
const lum=c=>{const f=c.map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
const rgba=s=>{cv.clearRect(0,0,1,1);cv.fillStyle='#000';cv.fillStyle=s;cv.fillRect(0,0,1,1);const d=cv.getImageData(0,0,1,1).data;return [d[0],d[1],d[2],d[3]/255]};
const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
const bg=e=>{const st=[];let img=false;for(let n=e;n;n=n.parentElement){const s=getComputedStyle(n);if(s.backgroundImage!=='none')img=true;const c=rgba(s.backgroundColor);if(c[3]>0)st.push(c);if(c[3]===1)break}let r=[255,255,255,1];for(const c of st.reverse())r=over(c,r);return [r,img]};
const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&+s.opacity>.05};
const low={},small={},noname={};let texts=0,targets=0;
const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(w.nextNode()){const t=w.currentNode.textContent.trim(),e=w.currentNode.parentElement;if(!t||!e||/^(SCRIPT|STYLE|TITLE|NOSCRIPT)$/.test(e.tagName)||e.closest('svg')||!vis(e))continue;
 const s=getComputedStyle(e);if(/Material/.test(s.fontFamily))continue;texts++;const[b,img]=bg(e);if(img)continue;const f=over(rgba(s.color),b),L=[lum(f),lum(b)].sort((x,y)=>y-x),r=(L[0]+.05)/(L[1]+.05),px=parseFloat(s.fontSize),big=px>=24||(px>=18.66&&+s.fontWeight>=700);
 if(r<(big?3:4.5)-.005){const k=[f,b].map(c=>'#'+c.slice(0,3).map(v=>Math.round(v).toString(16).padStart(2,'0')).join('')).join(' on ');(low[k]=low[k]||{ratio:+r.toFixed(2),n:0,eg:[]}).n++;if(low[k].eg.length<3)low[k].eg.push(t.slice(0,40)+' ('+px+'px)')}}
for(const e of document.querySelectorAll('button,a[href],input,select,textarea,[role=button],[role=tab],[role=switch],[onclick]')){if(!vis(e))continue;targets++;const r=e.getBoundingClientRect(),n=(e.getAttribute('aria-label')||e.getAttribute('title')||e.placeholder||e.innerText||'').trim(),k=e.tagName.toLowerCase();
 if(r.width<47.5||r.height<47.5){const z=k+' '+Math.round(r.width)+'x'+Math.round(r.height);(small[z]=small[z]||{n:0,eg:[]}).n++;if(small[z].eg.length<2)small[z].eg.push(n.slice(0,30))}
 const icon=e.querySelector('[class*=material]');if(!n||(icon&&!e.getAttribute('aria-label')&&n===icon.innerText.trim()))noname[k+':'+(n||'(empty)').slice(0,24)]=(noname[k+':'+(n||'(empty)').slice(0,24)]||0)+1}
const o={lang:document.documentElement.lang,width:innerWidth,scroll:document.documentElement.scrollWidth,texts,targets,low,small,noname,fonts:[...new Set([...document.querySelectorAll('body *')].map(e=>getComputedStyle(e).fontSize))].sort((a,b)=>parseFloat(a)-parseFloat(b)),h:['h1','h2','h3'].map(t=>document.querySelectorAll(t).length)};
parent.postMessage(JSON.stringify(o),'*')},2500))</script>"""
# Chrome windows cannot be narrower than 500 px, so the page runs inside a frame of the wanted width.
FRAME = """<!doctype html><body style="margin:0"><iframe src="p.html" style="border:0;width:%dpx;height:900px"></iframe>
<script>addEventListener('message',e=>{const p=document.createElement('pre');p.id='scan-out';p.textContent=e.data;document.body.appendChild(p)})</script>"""


def scan(path, width):
    src = path.read_text(encoding="utf-8", errors="replace")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "p.html"
        f.write_text(src.replace("</body>", JS + "</body>") if "</body>" in src else src + JS, encoding="utf-8")
        (Path(d) / "frame.html").write_text(FRAME % width, encoding="utf-8")
        out = subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", f"--user-data-dir={d}/u", "--window-size=1200,900",
                              "--virtual-time-budget=9000", "--dump-dom", (Path(d) / "frame.html").as_uri()], capture_output=True, text=True, timeout=90).stdout
    m = re.search(r'<pre id="scan-out">(.*?)</pre>', out, re.S)
    r = json.loads(html.unescape(m.group(1))) if m else {"error": "no result"}
    r["lorem"] = len(re.findall(r"lorem ipsum", src, re.I))
    return r


if __name__ == "__main__":
    a = sys.argv[1:]
    width = int(a.pop(0)) if a and a[0].isdigit() else 412
    files = [Path(x) for x in a] or sorted((ROOT / "design/frontend/stitch/confirmed").glob("*/*all_sections.html")) + [
        ROOT / "design/frontend/stitch/confirmed" / x for x in ("goals/goals_single_page_base.html", "app_frame/static_layout.html")]  # the single dashboard files repeat windows of dashboard_all_sections
    for p in files:
        print(json.dumps({"page": p.name, **scan(p.resolve(), width)}, ensure_ascii=False))
