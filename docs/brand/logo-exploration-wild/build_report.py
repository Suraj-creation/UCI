#!/usr/bin/env python3
"""Build the offline exploration report and fair comparison sheets."""
from pathlib import Path
import base64, csv, io, json, mimetypes, re, textwrap
from html import escape as e
import xml.etree.ElementTree as ET
import cairosvg
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from content import CATEGORIES, CRITERIA, CONCEPTS, REFERENCES, SHORTLIST, PALETTES

R=Path(__file__).resolve().parent
P=R/'previews';P.mkdir(exist_ok=True)
T=R/'tests';T.mkdir(exist_ok=True)
INDEX={c['id']:c for c in CONCEPTS}
RANKED=sorted(CONCEPTS,key=lambda c:(-c['total'],c['id']))

def datauri(path):
 p=Path(path);mime=mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
 return 'data:'+mime+';base64,'+base64.b64encode(p.read_bytes()).decode()
def art(cid,kind='',ink=None):
 p=R/'concepts'/f'{cid}{kind}.svg'
 if ink:
  return 'data:image/svg+xml;base64,'+base64.b64encode(p.read_text().replace('#000000',ink).encode()).decode()
 return datauri(p)
def markdown(text):
 # Deliberately small renderer for the controlled strategy source.
 out=[];inlist=False
 for line in text.splitlines():
  if not line.strip():
   if inlist:out.append('</ul>');inlist=False
   continue
  line=e(line)
  line=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',line)
  line=re.sub(r'`(.+?)`',r'<code>\1</code>',line)
  m=re.match(r'^(#{1,4}) (.+)',line)
  if m:
   if inlist:out.append('</ul>');inlist=False
   level=min(len(m[1])+1,5);out.append(f'<h{level}>{m[2]}</h{level}>')
  elif line.startswith('- '):
   if not inlist:out.append('<ul>');inlist=True
   out.append('<li>'+line[2:]+'</li>')
  else:out.append('<p>'+line+'</p>')
 if inlist:out.append('</ul>')
 return '\n'.join(out)

# Render actual pixels, not a vector enlarged and labelled "16 px".
for c in CONCEPTS:
 cid=c['id'];f=R/'concepts'/f'{cid}{"-symbol" if cid[0]=="F" else ""}.svg'
 raw=f.read_bytes()
 for size in (16,32,64,128,256):
  # Fit the complete artwork to a square, including the deliberately unreadable wordmark tests.
  root=ET.fromstring(raw);_,_,w,h=map(float,root.attrib['viewBox'].split())
  factor=size/max(w,h);ww=max(1,round(w*factor));hh=max(1,round(h*factor))
  png=cairosvg.svg2png(bytestring=raw,output_width=ww,output_height=hh)
  src=Image.open(io.BytesIO(png)).convert('RGBA')
  target=Image.new('RGBA',(size,size),(255,255,255,0));target.alpha_composite(src,((size-ww)//2,(size-hh)//2))
  target.save(T/f'{cid}-{size}.png')
 if cid[0]=='B':
  for width in (160,240,480):
   cairosvg.svg2png(bytestring=raw,output_width=width,write_to=str(T/f'{cid}-width-{width}.png'))
 if cid=='G1':
  for size in (16,32,64):
   cairosvg.svg2png(url=str(R/'concepts/G1-small-study.svg'),output_width=size,output_height=size,write_to=str(T/f'G1-small-{size}.png'))

FONT=R/'fonts/Geist-SemiBold.ttf'
def font(size):return ImageFont.truetype(str(FONT),size)
def fit_image(file,w,h):
 im=Image.open(file).convert('RGBA');im.thumbnail((w,h),Image.Resampling.LANCZOS);return im
def paste(im,file,box):
 x,y,w,h=box;src=fit_image(file,w,h);im.paste(src,(int(x+(w-src.width)/2),int(y+(h-src.height)/2)),src)
def wrapped(d,text,x,y,width,size=20,fill='#333333',leading=1.35):
 f=font(size);words=text.split();lines=[];line=''
 for word in words:
  candidate=(line+' '+word).strip()
  if d.textlength(candidate,font=f)>width and line:lines.append(line);line=word
  else:line=candidate
 if line:lines.append(line)
 for n,line in enumerate(lines):d.text((x,y+n*size*leading),line,font=f,fill=fill)
 return len(lines)*size*leading

def board(concepts,path,title,subtitle,rows=1,card_h=530):
 im=Image.new('RGB',(1800,180+rows*card_h),'#F1EFE8');d=ImageDraw.Draw(im)
 d.text((46,32),title,font=font(38),fill='#151512');d.text((48,88),subtitle,font=font(20),fill='#55554D')
 for i,c in enumerate(concepts):
  col=i%3;row=i//3;x=36+col*590;y=150+row*card_h;w=566
  d.rectangle((x,y,x+w,y+card_h-20),fill='#FFFFFF')
  paste(im,P/f'{c["id"]}.png',(x+38,y+25,w-76,255))
  d.text((x+28,y+306),c['id']+' / '+c['name'],font=font(25),fill='#111111')
  wrapped(d,c['meaning'],x+28,y+353,w-56,20)
  d.text((x+28,y+card_h-63),f'{c["category"]}   ·   {c["total"]}/100',font=font(17),fill='#66665C')
 im.save(path)

board(CONCEPTS,P/'all-21-concepts.png','THE INEVITABLE / 21 explorations','Original concepts · black first · seven categories · initial hypotheses, not a selected identity',7,500)
for cat,name in CATEGORIES.items():
 board([c for c in CONCEPTS if c['id'][0]==cat],P/f'category-{cat}.png',f'{cat} / {name}','Three distinct approaches · The Inevitable',1,530)
board([INDEX[x] for x in ('G1','G2','E2')],P/'bold-shortlist.png','THE INEVITABLE / the bolder possibilities','G1: wild challenger   ·   G2: strongest overall   ·   E2: philosophical direction',1,570)
board(RANKED[:3],P/'top-three-overall.png','THE INEVITABLE / strongest overall','Equal-weight design judgments · practical trade-offs included · see the full comparison',1,570)

# All candidates: positive / reverse, mirrored / rotated, tiny-size ladder and squint test.
sheet=Image.new('RGB',(1800,130+len(CONCEPTS)*170),'#F1EFE8');d=ImageDraw.Draw(sheet)
d.text((35,28),'Size, reversal and silhouette inspection',font=font(32),fill='#111')
d.text((35,75),'Actual 16 / 32 / 64 / 128 px tests. F = independent symbol; B = full wordmark fitted in a square.',font=font(18),fill='#555')
for n,c in enumerate(CONCEPTS):
 y=125+n*170;cid=c['id'];d.text((25,y+20),cid,font=font(24),fill='#111')
 for j,size in enumerate((16,32,64,128)):
  x=100+j*150;src=Image.open(T/f'{cid}-{size}.png').convert('RGBA')
  sheet.paste(src,(x+(128-size)//2,y+4+(128-size)//2),src);d.text((x+36,y+138),str(size),font=font(15),fill='#555')
 src=Image.open(T/f'{cid}-128.png').convert('RGBA')
 d.rectangle((735,y+3,885,y+135),fill='#111')
 white=Image.new('RGBA',src.size,'white');white.putalpha(src.getchannel('A'));sheet.paste(white,(746,y+5),white)
 mirrored=ImageOps.mirror(src);sheet.paste(mirrored,(950,y+5),mirrored)
 rotated=src.rotate(180);sheet.paste(rotated,(1160,y+5),rotated)
 blurred=src.filter(ImageFilter.GaussianBlur(4));sheet.paste(blurred,(1370,y+5),blurred)
 for x,label in ((750,'reverse'),(955,'mirror'),(1165,'180°'),(1375,'blur')):d.text((x,y+138),label,font=font(15),fill='#555')
sheet.save(P/'scale-and-reading-tests.png')

strategy=(R/'strategy.md').read_text()
foundation=strategy.split('## 1. Brand foundation\n',1)[1].split('## 3. Seven design directions',1)[0]
directions=strategy.split('## 3. Seven design directions\n',1)[1].split('## Evaluation approach',1)[0]
direction_blocks=re.split(r'(?=### D\d)',directions.strip())

css='''
@font-face{font-family:Geist;src:url(data:font/ttf;base64,FONTDATA);font-weight:600}
@font-face{font-family:Space;src:url(data:font/ttf;base64,SPACEDATA);font-weight:300 700}
:root{--paper:#f2f0e9;--ink:#191a17;--muted:#66675f;--line:#d7d7cd}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:Space,Arial,sans-serif;line-height:1.6;font-weight:400}h1,h2,h3,h4,h5{font-family:Geist,Arial,sans-serif;font-weight:600}
header,main,footer{max-width:1500px;margin:auto;padding:36px 44px}header{padding-top:65px;padding-bottom:50px}
.eyebrow{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}h1{font-size:clamp(42px,6vw,88px);line-height:1.04;letter-spacing:-.045em;max-width:1100px;margin:24px 0}
.lead{max-width:850px;font-size:22px;line-height:1.55}nav{display:flex;flex-wrap:wrap;gap:10px 24px;margin-top:28px}a{color:inherit;text-underline-offset:4px}nav a{font-size:13px}
section{border-top:1px solid var(--line);padding:42px 0 54px;scroll-margin-top:20px}h2{font-size:32px;letter-spacing:-.025em;margin:0 0 18px}h3{font-size:23px;line-height:1.3}h4{font-size:17px;margin:18px 0 6px}h5{font-size:16px}
p{max-width:960px}code{font-size:.85em;overflow-wrap:anywhere}ul{padding-left:22px}li{margin:8px 0}.columns{columns:2;column-gap:60px}.columns p{break-inside:avoid}.note{padding:20px 24px;border-left:3px solid #505649;background:#e8e7de;color:#41443b;max-width:1100px}
.references,.cards,.directions,.shortlist,.palettes{display:grid;gap:22px}.references{grid-template-columns:repeat(4,minmax(0,1fr))}.reference{background:#fff;padding:22px}.ref-image{height:145px;display:flex;align-items:center;justify-content:center;background:#f9f9f6;margin:-4px -4px 20px}.ref-image img{max-width:100%;max-height:140px;object-fit:contain}.reference.dark .ref-image{background:#202120}.reference h3{font-size:19px}.reference p{font-size:13px}.reference .source{font-size:12px}.directions{grid-template-columns:repeat(2,minmax(0,1fr))}.direction{padding:23px 28px;background:#fff}.direction h4{font-size:23px;margin:0}.direction li{font-size:14px}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;margin:24px 0;align-items:center}.toolbar button{font:inherit;font-size:13px;border:1px solid #aaa;background:transparent;padding:9px 15px;cursor:pointer}.toolbar button.active{background:#20231e;color:#fff}.group{margin-top:38px}.group>h3{border-bottom:1px solid var(--line);padding-bottom:15px}.cards{grid-template-columns:repeat(3,minmax(0,1fr))}.card{background:#fff;padding:24px;min-width:0}.logo-stage{height:235px;display:flex;align-items:center;justify-content:center;background:#fff;padding:15px;margin:-4px -4px 22px}.logo-stage img{max-width:100%;max-height:100%;object-fit:contain}.logo-stage.symbol img{width:220px;height:220px}.reversed .logo-stage{background:#151614}.card h4{font-size:22px;margin-top:3px}.meaning{font-size:16px;line-height:1.5;min-height:72px}.meta{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}details{border-top:1px solid var(--line);padding-top:13px;margin-top:14px}summary{cursor:pointer;font-size:13px}details p{font-size:13px}.field{margin-top:13px}.field strong{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}.field p{margin:3px 0 0}.pixel-ladder{display:flex;align-items:end;gap:16px;min-height:95px;flex-wrap:wrap;background:#f6f6f1;padding:12px;margin:15px 0}.pixel-ladder figure{margin:0;text-align:center}.pixel-ladder figcaption{font-size:10px;color:#666}.pixel-ladder img{display:block;margin:auto}.parts{display:grid;grid-template-columns:1fr 1fr;gap:10px}.parts figure{margin:0;border:1px solid #ddd;padding:10px;text-align:center}.parts img{width:100%;height:85px;object-fit:contain}.parts figcaption{font-size:10px}.downloads{font-size:12px;display:flex;gap:14px;margin-top:18px}.table-wrap{overflow-x:auto}table{border-collapse:collapse;font-size:12px;width:100%;min-width:1100px}th,td{padding:11px 9px;border-bottom:1px solid var(--line);text-align:center}th:first-child,td:first-child{text-align:left;min-width:200px}th{font-size:10px;vertical-align:bottom}tr.top{background:#e4e7db}td.total{font-weight:bold}.shortlist{grid-template-columns:repeat(2,minmax(0,1fr))}.short{background:#fff;padding:30px}.short img{width:100%;height:210px;object-fit:contain}.short p{font-size:15px}.score{font-size:14px;color:#555}.ai{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.ai img{width:100%}.ai p{font-size:12px}.palette{padding:22px}.palettes{grid-template-columns:repeat(4,minmax(0,1fr))}.palette img{width:100%;height:120px}.palette p{font-size:12px}.specimens{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.specimens img{width:100%;height:120px;object-fit:contain}.refinements li{margin:15px 0}.small{font-size:13px;color:var(--muted)}.hidden{display:none!important}.wide-preview{width:100%;height:auto}.pill{font-size:11px;border:1px solid var(--line);padding:4px 7px;display:inline-block}footer{border-top:1px solid var(--line);font-size:12px;color:var(--muted)}
@media(max-width:1050px){.references{grid-template-columns:repeat(2,1fr)}.cards{grid-template-columns:1fr 1fr}.palettes{grid-template-columns:1fr 1fr}}
@media(max-width:700px){header,main,footer{padding:25px 20px}header{padding-top:40px}.lead{font-size:18px}.cards,.directions,.references,.shortlist,.ai,.specimens{grid-template-columns:1fr}.columns{columns:1}.meaning{min-height:0}h2{font-size:27px}.logo-stage{height:235px}.palettes{grid-template-columns:1fr 1fr}nav{gap:8px 18px}}
@media print{details>*{display:block!important}summary{display:none}.toolbar,nav{display:none}.cards,.references{grid-template-columns:repeat(2,1fr)}.card,.reference,.direction,.short{break-inside:avoid}body{background:#fff}header,main,footer{padding:15px}section{page-break-before:always}.logo-stage{height:180px}}
'''.replace('FONTDATA',base64.b64encode(FONT.read_bytes()).decode()).replace('SPACEDATA',base64.b64encode((R/'fonts/SpaceGrotesk.ttf').read_bytes()).decode())

parts=[f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Inevitable — 21 logo explorations</title><style>{css}</style></head><body>',
'''<header><div class="eyebrow">The Inevitable / research and logo exploration / 29 October 2026</div><h1>Understanding,<br>carried forward.</h1><p class="lead">Twenty-one ways to give an enduring cognitive institution a sign of its own. Some quiet. Some structural. Some deliberately strange.</p><p class="small">Research conducted 28 October. Comparison assembled 29 October. These are exploratory hypotheses; no identity has been selected.</p><nav>''']
for i,label in enumerate(['Foundation','Research','Directions','21 concepts','Evaluation','Shortlist','Refinement'],1):parts.append(f'<a href="#s{i}">{i:02} / {label}</a>')
parts.append('</nav></header><main>')
parts.append('<section id="s1"><div class="eyebrow">01 / Brand foundation</div><h2>Experience should continue to matter.</h2><div class="columns">'+markdown(foundation)+'</div></section>')
parts.append('<section id="s2"><div class="eyebrow">02 / Visual research</div><h2>Learn the landscape. Avoid its shorthand.</h2><p>Eight real institutional and technology references. Owner or original-designer sources support the factual observations; practical assessments and lessons are design judgments. These existing logos are reference material, clearly separate from the new artwork below.</p><div class="references">')
for ref in REFERENCES:
 cls='reference dark' if ref['name']=='CERN' else 'reference'
 image=(f'<img src="{datauri(R/"research"/ref["image"])}" alt="Existing {e(ref["name"])} identity, research reference">' if ref['image'] else '<span class="small">Source-linked reference<br>No substitute logo drawn</span>')
 parts.append(f'<article class="{cls}"><div class="ref-image">{image}</div><div class="meta">Existing identity / {e(ref["type"])}</div><h3>{e(ref["name"])}</h3><p>{e(ref["fact"])}</p><p><strong>Visual idea.</strong> {e(ref["idea"])}</p><p><strong>Form and scale.</strong> {e(ref["mono"])}</p><p><strong>Character.</strong> {e(ref["tone"])}</p><p><strong>Lesson.</strong> {e(ref["lesson"])}</p><a class="source" href="{e(ref["url"])}">Owner / designer source ↗</a></article>')
parts.append('</div><p class="note">The preliminary shelf comparison uses these eight references plus targeted searches of the logo-design skill’s 1,432-logo library, including its AI/ML conventions and impossible-figure examples. It is a visual design screen, not an inspection of every library entry or an exhaustive reverse-image or trademark search. Sixfold knots, pixel mascots and striped-letter constructions are occupied territories, not ingredients to recombine.</p></section>')
parts.append('<section id="s3"><div class="eyebrow">03 / Strategic directions</div><h2>Seven different hypotheses.</h2><p>These directions were established before drawing. They cross the requested logo categories: a philosophical idea can produce either a symbol or a typographic identity.</p><div class="directions">')
for block in direction_blocks:
 if block.strip():parts.append('<article class="direction">'+markdown(block)+'</article>')
parts.append('</div></section>')
parts.append('''<section id="s4"><div class="eyebrow">04 / Original logo exploration</div><h2>Twenty-one concepts. Black first.</h2><p>The seven groups each explore three different propositions. Open a concept’s notes for its philosophy, construction, weaknesses and scale findings. Positive/reverse switches change the presentation, not the score. Hybrid components are shown independently.</p><div class="toolbar" id="filters"><button class="active" data-filter="all">All 21</button>''')
for cat in CATEGORIES:parts.append(f'<button data-filter="{cat}">{cat}</button>')
parts.append('<button id="reverse" aria-pressed="false">Show reversed</button></div><div id="concepts">')
for cat,label in CATEGORIES.items():
 parts.append(f'<div class="group" data-category="{cat}"><h3>{cat} / {e(label)}</h3><div class="cards">')
 for c in [c for c in CONCEPTS if c['id'][0]==cat]:
  cid=c['id'];symbolclass=' symbol' if cat not in ('B','F') else ''
  parts.append(f'<article class="card" id="{cid}"><div class="meta">{cid} / {e(c["direction"])} / {c["total"]} of 100</div><div class="logo-stage{symbolclass}"><img class="concept-art" src="{art(cid)}" data-positive="{art(cid)}" data-negative="{art(cid,"-reverse")}" alt="Original concept {cid}: {e(c["name"])}"></div><h4>{e(c["name"])}</h4><p class="meaning">{e(c["meaning"])}</p>')
  if cat=='F':
   parts.append('<div class="parts">')
   for kind in ('symbol','wordmark'):parts.append(f'<figure><img src="{art(cid,"-"+kind)}" alt="{cid} independent {kind}"><figcaption>Independent {kind}</figcaption></figure>')
   parts.append('</div>')
  parts.append('<details><summary>Idea, trade-offs and actual size tests</summary>')
  for key,label2 in [('philosophy','Philosophy'),('construction','Design choices'),('distinction','Distinctive feature'),('weakness','Potential weakness'),('monochrome','Monochrome'),('standalone','Independent symbol'),('rationale','Why consider it')]:parts.append(f'<div class="field"><strong>{label2}</strong><p>{e(c[key])}</p></div>')
  parts.append('<div class="pixel-ladder">')
  for size in (16,32,64,128):parts.append(f'<figure><img width="{size}" height="{size}" src="{datauri(T/f"{cid}-{size}.png")}" alt="{cid} actually rasterised at {size} pixels"><figcaption>{size} px</figcaption></figure>')
  parts.append('</div><p>'+e(c['scale'])+'</p>')
  if cat=='B':
   parts.append(f'<p class="small">Realistic wordmark width, 240 px:</p><img style="max-width:100%" width="240" src="{datauri(T/f"{cid}-width-240.png")}" alt="{cid} wordmark at 240 pixel width">')
  if cid=='G1':
   parts.append('<p class="small">Separate simplified small-size hypothesis, not a silent replacement for the primary fold:</p><div class="pixel-ladder">')
   for size in (16,32,64):parts.append(f'<figure><img width="{size}" height="{size}" src="{datauri(T/f"G1-small-{size}.png")}" alt="G1 small-size hypothesis at {size} pixels"><figcaption>{size} px</figcaption></figure>')
   parts.append('</div>')
  parts.append(f'<div class="field"><strong>Score reasoning</strong><p>{e(c["judgment"])}</p></div></details><div class="downloads"><a href="concepts/{cid}.svg" download>Editable SVG</a><a href="concepts/{cid}-reverse.svg" download>Reverse study</a></div></article>')
 parts.append('</div></div>')
parts.append('</div><h3>Original image-generated studies</h3><p>The built-in image generator was used for three freer studies after the strategy was established. The SVGs above are manually constructed interpretations, not automatic traces or identical vector exports. The raster studies are new artwork, not reference brands.</p><div class="ai">')
for cid in ('G1','G2','G3'):parts.append(f'<figure><img src="{datauri(R/"ai-studies"/f"{cid}-image-study.png")}" alt="Original generated {cid} study"><figcaption>{cid} / {e(INDEX[cid]["name"])} / original raster study</figcaption></figure>')
parts.append('</div><p class="small">Prompts, tool provenance and the raster-to-vector distinction are recorded in <a href="ai-studies/prompts.json">prompts.json</a>. G2 was further refined into a single connected mass after a bean/head association was identified; <a href="previews/G2-refinement.png">the comparison preserves both drawings</a>. The G3 bird-like reading is retained as evidence of why an expressive silhouette can still fail the brief.</p></section>')
parts.append('<section id="s5"><div class="eyebrow">05 / Comparative evaluation</div><h2>Make the trade-offs visible.</h2><p>Ten criteria, each 1–10, equally weighted. Totals are subjective judgments informed by the brief and rendered tests. A strong monochrome score does not establish distinctiveness; an appealing large symbol does not prove a successful favicon. Hybrid scale scores refer to their independent symbols. Wordmarks receive an explicit icon limitation penalty.</p><div class="table-wrap"><table><thead><tr><th>Concept</th>')
for criterion in CRITERIA:parts.append('<th>'+e(criterion)+'</th>')
parts.append('<th>Total</th></tr></thead><tbody>')
for n,c in enumerate(RANKED):
 parts.append(f'<tr class="{"top" if n<3 else ""}"><td><a href="#{c["id"]}">{c["id"]} / {e(c["name"])}</a></td>'+''.join(f'<td>{c["scores"][k]}</td>' for k in CRITERIA)+f'<td class="total">{c["total"]}</td></tr>')
parts.append('</tbody></table></div><p class="small">Each concept’s notes explain the score trade-offs. Ties are not meaningful precision. An independent viewer study could change the ranking.</p><h3>Practical findings</h3><ul><li>Strong compact candidates: G2, E2, A1. Their central ideas survive the actual 16 px render.</li><li>G1 needs its simplified cut at small sizes. A3 and F3 need fewer crossings. D2’s lower gap is marginal at 16 px.</li><li>B1–B3 are wordmarks, not favicons. B1 is the strongest typography direction; it needs sufficient width to preserve the serif detail.</li><li>G3 is technically clean but semantically weak: it looks too much like a bird. D3 reproduces easily but resembles a declining chart.</li><li>Reverse versions are comparison studies. Perceived white-on-black weight still needs final optical adjustment after a direction is selected.</li></ul><p><a href="previews/scale-and-reading-tests.png">Open the complete scale / reverse / mirror / 180° / blur inspection sheet</a> · <a href="scores.csv">Download scores as CSV</a></p></section>')
parts.append('<section id="s6"><div class="eyebrow">06 / Shortlist</div><h2>Three leaders. One wild challenger.</h2><p>The three highest totals are G2, E2 and A1. G1 is the experimental challenger worth another round. B1 is the strongest wordmark; it remains a different proposition with a real icon trade-off.</p><div class="shortlist">')
for cid,item in SHORTLIST.items():
 c=INDEX[cid];parts.append(f'<article class="short"><div class="eyebrow">{e(item["role"])}</div><img src="{art(cid)}" alt="{cid} {e(c["name"])} shortlisted"><h3>{cid} / {e(c["name"])}</h3><p class="score">{c["total"]}/100 · structured design judgment</p><p>{e(item["why"])}</p><p><strong>Honest risk.</strong> {e(c["weakness"])}</p></article>')
parts.append('</div><h3>B1 / strongest wordmark</h3><img style="width:min(680px,100%);height:220px;object-fit:contain" src="'+art('B1')+'" alt="B1 The Long View wordmark"><p>Its editorial confidence and human texture make the name feel like an institution. Refine the initial I and its spacing before claiming a custom wordmark; keep a separate compact-symbol question open.</p></section>')
parts.append('<section id="s7"><div class="eyebrow">07 / Refinement recommendations</div><h2>Refine the idea before the system.</h2><ol class="refinements">')
for cid,item in SHORTLIST.items():parts.append(f'<li><strong>{cid} / {e(INDEX[cid]["name"])}.</strong> {e(item["refine"])}</li>')
parts.append('<li><strong>B1 / typography.</strong> Compare the extended I against an unextended master, open the e aperture slightly for small use, and kern In / ev / vi / ta optically at 160, 240 and 480 px. Do not force a wordmark into a 16 px square.</li></ol><h3>Colour, after form</h3><p>These are optional single-ink readings of G2, not a selected palette or a full brand system. Monochrome remains the comparison basis.</p><div class="palettes">')
for palette in PALETTES:
 parts.append(f'<article class="palette" style="background:{palette["paper"]};color:{palette["ink"]}"><img src="{art("G2",ink=palette["ink"])}" alt="G2 colour study: {e(palette["name"])}"><h4>{e(palette["name"])}</h4><p>{e(palette["note"])}</p><p>{palette["ink"]} / {palette["paper"]}</p></article>')
parts.append('</div><h3>Typography implications</h3><p>Instrument Serif brings an editorial, humane voice; the custom B2 alphabet tests a constructed institutional voice; Archivo Black tests a dense public declaration. Space Grotesk and Geist provide calmer hybrid pairings. All delivered lettering is outlined. The font sources and SIL Open Font Licences are included. These Latin-name studies do not establish multilingual adaptability; Devanagari and other-script companions would require deliberate separate typographic work.</p><h3>What the next iteration must resolve</h3><p>Use unfamiliar viewers to test recognition, unintended readings and recall; compare the shortlisted silhouettes against a broader set of real marks; conduct an appropriate name and trademark search before launch. Then refine one or two routes, their optical reverse versions, spacing and minimum sizes. No legal uniqueness, print proof, audience testing or final production readiness is claimed here.</p><p class="note">This delivery stops at logo exploration, as requested. No stationery, merchandise, website, campaign, product UI or complete brand kit has been made.</p></section></main><footer><p>Original concept artwork: The Inevitable exploration. Existing reference marks belong to their respective owners and appear only for attributed research and comparison. Research access: 28 October 2026. Compiled: 29 October 2026. Local offline report; no external scripts, analytics or network dependencies.</p></footer>')
parts.append('''<script>
document.querySelectorAll('[data-filter]').forEach(b=>b.addEventListener('click',()=>{const v=b.dataset.filter;document.querySelectorAll('[data-filter]').forEach(x=>x.classList.toggle('active',x===b));document.querySelectorAll('[data-category]').forEach(x=>x.classList.toggle('hidden',v!=='all'&&x.dataset.category!==v));}));
document.getElementById('reverse').addEventListener('click',function(){const on=this.getAttribute('aria-pressed')!=='true';this.setAttribute('aria-pressed',String(on));this.textContent=on?'Show positive':'Show reversed';this.classList.toggle('active',on);document.getElementById('concepts').classList.toggle('reversed',on);document.querySelectorAll('.concept-art').forEach(x=>x.src=on?x.dataset.negative:x.dataset.positive);});
</script></body></html>''')
(R/'exploration.html').write_text('\n'.join(parts))
(R/'concepts.json').write_text(json.dumps(dict(criteria=CRITERIA,concepts=CONCEPTS,references=REFERENCES,shortlist=SHORTLIST,palettes=PALETTES),ensure_ascii=False,indent=2)+'\n')
with (R/'scores.csv').open('w',newline='') as f:
 writer=csv.writer(f,lineterminator='\n');writer.writerow(['ID','Concept']+CRITERIA+['Total','Reasoning'])
 for c in RANKED:writer.writerow([c['id'],c['name']]+[c['scores'][k] for k in CRITERIA]+[c['total'],c['judgment']])

# A text companion keeps the complete rationale accessible outside an HTML viewer.
md=['# The Inevitable — 21 logo explorations','Research: 28 October 2026. Compiled: 29 October 2026.','[Open the illustrated offline report](exploration.html)','## 1. Brand foundation',foundation,'## 2. Research board']
for ref in REFERENCES:
 md += [f'### {ref["name"]} / {ref["type"]}',f'[Owner / designer source]({ref["url"]})',ref['fact'],ref['idea'],ref['mono'],ref['tone'],f'**Lesson:** {ref["lesson"]}']
md += ['## 3. Seven strategic directions',directions,'## 4. Twenty-one concepts','![All 21 original concepts](previews/all-21-concepts.png)']
for c in CONCEPTS:
 cid=c['id'];md += [f'### {cid} / {c["name"]} — {c["category"]}',f'![{c["name"]}](concepts/{cid}.svg)',c['meaning']]
 for key,label in [('philosophy','Philosophy'),('construction','Design choices'),('distinction','Distinction'),('weakness','Weakness'),('monochrome','Monochrome'),('standalone','Independent use'),('rationale','Rationale'),('scale','Scale test'),('judgment','Score reasoning')]:md += [f'**{label}:** {c[key]}']
 if cid[0]=='F':md += [f'[Independent symbol](concepts/{cid}-symbol.svg) · [Independent wordmark](concepts/{cid}-wordmark.svg)']
md += ['## 5. Comparative evaluation','Ten equally weighted criteria; scores are subjective design judgments, not measurements.','| Concept | '+' | '.join(CRITERIA)+' | Total |','|---|'+'---:|'*11]
for c in RANKED:md += ['| '+c['id']+' / '+c['name']+' | '+' | '.join(str(c['scores'][k]) for k in CRITERIA)+' | '+str(c['total'])+' |']
md += ['## 6. Shortlist','Three strongest overall: G2, E2, A1. Best standalone: G2. Best wordmark: B1. Best philosophical direction: E2. Wildest worth refining: G1.']
for cid,item in SHORTLIST.items():md += [f'### {cid} / {item["role"]}',item['why']]
md += ['## 7. Refinement recommendations']
for cid,item in SHORTLIST.items():md += [f'**{cid}:** {item["refine"]}']
md += ['### Colour after form']
for palette in PALETTES:md += [f'**{palette["name"]}:** {palette["ink"]} on {palette["paper"]}. {palette["note"]}']
md += ['### Limits and provenance','AI generation: three original raster studies using the built-in image generator; prompts in ai-studies/prompts.json. G1–G3 SVGs are hand-constructed interpretations, not automatic traces. Existing research logos are distinct from original concepts. No trademark clearance, audience study or physical print proof is claimed. All final mark lettering is outlined. Font licences are included. No complete brand system or product UI changes.']
(R/'exploration.md').write_text('\n\n'.join(md)+'\n')
print(json.dumps({'concepts':len(CONCEPTS),'references':len(REFERENCES),'top_three':[(c['id'],c['total']) for c in RANKED[:3]],'report_bytes':(R/'exploration.html').stat().st_size},indent=2))
