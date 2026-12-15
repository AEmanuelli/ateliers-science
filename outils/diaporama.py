#!/usr/bin/env python3
"""Construit une page de diaporama autonome (un seul fichier HTML) à partir
d'un dossier de diapos : deck.json, deck.css, slides/<id>.html, fonts/, images.

Polices et images sont intégrées dans la page : elle marche sans Internet.

    python3 outils/diaporama.py outils/diapo-voix diapo-voix.html
"""
import base64, html, json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
RETOUR = sys.argv[3] if len(sys.argv) > 3 else "index.html#atelier-voix"

deck = json.loads((SRC / "deck.json").read_text(encoding="utf-8"))
css = (SRC / "deck.css").read_text(encoding="utf-8")

def data_uri(p, mime):
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

faces = []
for f in sorted((SRC / "fonts").glob("*.woff2")):
    fam, _, w, _ = f.stem.split("-")
    faces.append(f"@font-face{{font-family:'{fam.capitalize()}';font-weight:{w};"
                 f"font-display:block;src:url({data_uri(f, 'font/woff2')}) format('woff2')}}")

slides = []
for sid in deck["order"]:
    s = (SRC / "slides" / f"{sid}.html").read_text(encoding="utf-8")
    # les images téléversées sur Claude (/_blob/…) sont remplacées par le fichier local test.png
    s = re.sub(r'src="/_blob/[0-9a-f]+"', f'src="{data_uri(SRC / "test.png", "image/png")}"', s)
    slides.append(s.strip())

titre = html.escape(deck.get("title", "Diaporama"))

page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titre} · diaporama</title>
<style>
{''.join(faces)}
{css}
html,body{{margin:0;height:100%}}
body{{display:flex;flex-direction:column;background:#0b1220;color:#dfe6f1;font:15px/1.5 Inter,system-ui,sans-serif}}
#view{{flex:1;position:relative;overflow:hidden;cursor:pointer;touch-action:pan-y}}
#stage{{position:absolute;left:50%;top:50%;width:1920px;height:1080px;transform-origin:center}}
#stage>section{{position:absolute;inset:0;width:1920px;height:1080px;box-sizing:border-box;overflow:hidden;display:none}}
#stage>section.on{{display:flex}}
#stage aside{{display:none}}
#notes{{display:none;max-height:30vh;overflow:auto;background:#16233a;padding:14px 20px;font-size:17px;line-height:1.55}}
#notes b{{color:#ff8a6b}}
body.notes #notes{{display:block}}
#bar{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 12px;background:#0b1220}}
#bar button,#bar a{{font:600 15px Inter,system-ui,sans-serif;color:#eef2f8;background:#1c2a44;border:0;border-radius:10px;padding:9px 14px;min-height:40px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}}
#bar button:hover,#bar a:hover,#bar button:focus-visible,#bar a:focus-visible{{background:#2a3c5e;outline:2px solid #ff5a36;outline-offset:1px}}
#bar button[aria-pressed="true"]{{background:#ff5a36;color:#10213a}}
#count{{min-width:84px;text-align:center;font-variant-numeric:tabular-nums}}
#bar .sp{{flex:1}}
#bar .aide{{color:#9fb0c8;font-size:13px}}
:fullscreen body,body.fs{{background:#000}}
body.fs #bar,body.fs #notes{{display:none}}
@media print{{
 @page{{size:1920px 1080px;margin:0}}
 html,body{{height:auto;display:block;background:none}}
 #bar,#notes{{display:none!important}}
 #view{{position:static;overflow:visible}}
 #stage{{position:static;transform:none!important;width:1920px;height:auto}}
 #stage>section{{display:flex!important;position:relative;break-after:page}}
 .fragment{{opacity:1!important}}
 .in,.in2,.in3{{animation:none!important}}
 *{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
}}
</style>
</head>
<body>
<div id="view" aria-label="Diapositive"><div id="stage">
{chr(10).join(slides)}
</div></div>
<div id="notes" aria-live="polite"></div>
<div id="bar">
 <button id="prev" type="button" aria-label="Précédent">←</button>
 <span id="count"></span>
 <button id="next" type="button" aria-label="Suivant">→</button>
 <button id="bnotes" type="button" aria-pressed="false">Notes</button>
 <button id="bfs" type="button">Plein écran</button>
 <button id="bpdf" type="button">PDF</button>
 <span class="sp"></span>
 <span class="aide">Flèches ou clic pour avancer · N notes · F plein écran</span>
 <a href="{html.escape(RETOUR)}">Retour aux ateliers</a>
</div>
<script>
const S=[...document.querySelectorAll('#stage>section')],stage=document.getElementById('stage'),view=document.getElementById('view');
const NOTES=S.map(s=>{{const a=s.querySelector(':scope>aside');return a?a.textContent.trim():''}});
const TITRE=S.map(s=>{{const h=s.querySelector('h1,h2,.big');return h?h.textContent.replace(/\\s+/g,' ').trim():''}});
const fr=k=>[...S[k].querySelectorAll('.fragment')];
let i=0,f=0;
const esc=t=>t.replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c]));
function show(k,n){{
 i=Math.max(0,Math.min(S.length-1,k));const F=fr(i);f=n==='fin'?F.length:Math.max(0,Math.min(F.length,n));
 S.forEach((s,j)=>s.classList.toggle('on',j===i));F.forEach((e,j)=>e.classList.toggle('visible',j<f));
 document.getElementById('count').textContent=(i+1)+' / '+S.length;
 document.getElementById('notes').innerHTML='<b>Diapo '+(i+1)+'</b> · '+(NOTES[i]?esc(NOTES[i]):'Pas de notes.')+(i<S.length-1?'<br><b>Ensuite :</b> '+esc(TITRE[i+1]):'');
 history.replaceState(null,'','#'+(i+1));
}}
function next(){{if(f<fr(i).length)show(i,f+1);else if(i<S.length-1)show(i+1,0)}}
function prev(){{if(f>0)show(i,f-1);else if(i>0)show(i-1,'fin')}}
function fit(){{const s=Math.min(view.clientWidth/1920,view.clientHeight/1080);stage.style.transform='translate(-50%,-50%) scale('+s+')'}}
function notes(){{const on=document.body.classList.toggle('notes');document.getElementById('bnotes').setAttribute('aria-pressed',on);fit()}}
function plein(){{if(document.fullscreenElement)document.exitFullscreen();else if(document.documentElement.requestFullscreen)document.documentElement.requestFullscreen().catch(()=>document.body.classList.toggle('fs'));else document.body.classList.toggle('fs')}}
document.addEventListener('fullscreenchange',()=>{{document.body.classList.toggle('fs',!!document.fullscreenElement);fit()}});
document.getElementById('next').onclick=next;document.getElementById('prev').onclick=prev;
document.getElementById('bnotes').onclick=notes;document.getElementById('bfs').onclick=plein;
document.getElementById('bpdf').onclick=()=>window.print();
let x0=null;
view.addEventListener('pointerdown',e=>{{x0=e.clientX}});
view.addEventListener('pointerup',e=>{{if(x0===null)return;const dx=e.clientX-x0;x0=null;
 if(Math.abs(dx)>50){{dx<0?next():prev();return}}
 const r=view.getBoundingClientRect();(e.clientX-r.left<r.width/3)?prev():next()}});
document.addEventListener('keydown',e=>{{if(e.altKey||e.ctrlKey||e.metaKey)return;const k=e.key;
 if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(k)){{e.preventDefault();next()}}
 else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(k)){{e.preventDefault();prev()}}
 else if(k==='Home')show(0,0);else if(k==='End')show(S.length-1,'fin');
 else if(k==='n'||k==='N')notes();else if(k==='f'||k==='F')plein();
 else if(k==='Escape')document.body.classList.remove('fs')}});
addEventListener('resize',fit);
fit();show((parseInt(location.hash.slice(1))||1)-1,0);
</script>
</body>
</html>
"""
OUT.write_text(page, encoding="utf-8")
print(f"{OUT} : {len(slides)} diapos, {OUT.stat().st_size // 1024} Ko")
