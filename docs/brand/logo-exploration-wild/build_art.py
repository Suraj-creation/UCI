#!/usr/bin/env python3
"""Original logo exploration. Filled paths, outlined licensed type, no raster tracing."""
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
import cairosvg

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'concepts'
OUT.mkdir(exist_ok=True)
FONTS={}
for name, file in [('serif','InstrumentSerif-Regular.ttf'),('sans','Geist-SemiBold.ttf'),('space','SpaceGrotesk.ttf'),('heavy','ArchivoBlack-Regular.ttf')]:
    font=TTFont(ROOT/'fonts'/file)
    if 'fvar' in font: font=instantiateVariableFont(font,{'wght':600},inplace=False)
    FONTS[name]=font

def path(d): return f'<path d="{d}"/>'
def rect(x,y,w,h,r=0):
    if not r:return path(f'M{x} {y}h{w}v{h}h{-w}Z')
    return path(f'M{x+r} {y}h{w-2*r}a{r} {r} 0 0 1 {r} {r}v{h-2*r}a{r} {r} 0 0 1 {-r} {r}h{-w+2*r}a{r} {r} 0 0 1 {-r} {-r}v{-h+2*r}a{r} {r} 0 0 1 {r} {-r}Z')
def group(body,x=0,y=0,s=1):return f'<g transform="translate({x} {y}) scale({s})">{body}</g>'

def lettering(text,face='sans',height=64,tracking=0):
    f=FONTS[face]; gs=f.getGlyphSet(); cmap=f.getBestCmap(); x=0; ps=[]
    cap=f['OS/2'].sCapHeight if hasattr(f['OS/2'],'sCapHeight') else 700
    scale=height/cap
    previous=''
    adjust={'Th':-24,'he':-8,'In':-8,'ev':-20,'vi':-12,'it':-8,'ta':-18,'ab':-4,'bl':-5,'le':-8,'NE':-10,'EV':-20,'VI':-20,'TA':-36,'AB':-10}
    for ch in text:
        glyph=cmap.get(ord(ch),'space')
        x+=adjust.get(previous+ch,0)
        pen=SVGPathPen(gs)
        gs[glyph].draw(TransformPen(pen,(scale,0,0,-scale,x*scale,0)))
        if pen.getCommands():ps.append(path(pen.getCommands()))
        x+=f['hmtx'][glyph][0]+tracking/scale
        previous=ch
    return group(''.join(ps),0,height), x*scale-tracking

def svg(body,w=256,h=256,title='The Inevitable',fill='#000000'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" role="img" aria-labelledby="title"><title id="title">{escape(title)}</title><g fill="{fill}" fill-rule="evenodd">{body}</g></svg>\n'

# A — three abstract strategies: interlocking planes, an interrupted mass, a weave.
ART={
 'A1':path('M36 34H208V100H142V166H36Z M36 190H166V124H222V222H36Z'),
 'A2':path('M32 210V113C32 68 68 32 113 32H174V68H113C88 68 68 88 68 113V174H129V113H165V210Z M190 32H224V145H190Z'),
 'A3':path('M30 62H118L190 134H226V174H174L102 102H30Z M30 154H92L150 96V30H190V112L108 194H30Z M112 210L140 182L184 226H128Z'),
 # C — intentional lettering, not stock initials.
 'C1':path('M30 36H222V78H158V220H116V78H72V150H30Z M30 178H72V220H30Z'),
 'C2':path('M46 36H182V70H148V186H210V220H74V186H108V70H46Z'),
 'C3':path('M30 80H70V36H108V80H152V118H108V168Q108 188 130 188H152V224H128Q70 224 70 170V118H30Z M178 80H218V224H178Z M178 30H218V62H178Z'),
 # D — a small generative rule with no dependence on colour.
 'D1':path('M30 30H226V70H70V226H30Z M94 94H226V134H134V226H94Z M158 158H226V226H158Z'),
 'D2':path('M30 40H226V78H30Z M30 102H170Q226 102 226 158V216H188V158Q188 140 170 140H30Z M30 164H146V216H108V202H30Z'),
 'D3':group(path('M30 206L75.55 36H121.55L76 206Z M100 206L134.83 76H180.83L146 206Z M170 206L194.12 116H240.12L216 206Z'),-7,0),
 # E — philosophical concepts without borrowed sacred signs.
 'E1':path('M112 30C60 30 30 70 30 128S60 226 112 226V180C86 180 72 159 72 128S86 76 112 76Z M150 30V76C172 76 184 95 184 128S172 180 150 180V226C202 226 226 186 226 128S202 30 150 30Z'),
 'E2':group(path('M30 154C78 154 96 102 144 102H226V144H150C110 144 94 196 44 196H30Z M30 60H104V102H30Z M152 194H226V228H152Z'),0,-16),
 'E3':path('M36 222V46H88V170H140V222Z M114 34H220V86H166V144H114Z'),
 # F — new standalone signs created expressly for these lockups.
 'F1':path('M30 34H224V222H30Z M72 76V180H182V118H124V76Z M166 34V76H224V34Z'),
 'F2':path('M30 96C30 60 60 30 96 30H226V72H96C82 72 72 82 72 96V168H112V222H30Z M112 96H226V222H154V180H184V138H112Z'),
 'F3':path('M30 58H152V98H70V184H152V224H30Z M104 30H226V196H186V70H104Z'),
 # G — manually constructed interpretations of the independent image-gen studies.
 'G1':group(path('M44 170C42 139 84 135 124 128C103 114 93 96 94 77C95 56 151 32 194 30C206 29 212 36 212 52V114C212 132 207 142 198 148C185 129 148 114 122 101C108 94 100 84 101 77C95 105 148 115 183 143C212 164 227 184 224 202C219 232 101 237 59 215C48 209 45 191 44 170Z M73 174C75 188 135 192 165 174C181 164 184 145 179 132C157 145 73 153 73 174Z'),-6,0),
 'G2':path('M36 222V92Q36 32 76 32V52C76 88 123 107 128 136C130 153 118 170 94 190C139 180 164 162 164 128C164 92 96 66 112 32H196Q224 32 224 60V164Q224 222 166 222Z'),
 'G3':path('M42 133C60 111 81 123 103 137C133 155 158 140 172 115C189 85 190 66 157 55C137 49 134 43 149 35C178 20 207 24 220 43C239 71 198 90 201 112C203 130 225 125 230 158C237 204 192 230 144 230C91 230 45 204 37 168C34 154 35 143 42 133Z'),
}

# Three typography strategies. Type is outlined. All modifications remain explicit geometry.
serif,w=lettering('Inevitable','serif',142,-0.8)
the,tw=lettering('The','serif',44,-0.3)
# The initial I's upper serif is extended towards the first n, above its x-height.
B1=group(serif,36,76)+group(the,40,12)+rect(36,77,82,5)
ART['B1']=(B1,w+72,256)

# A custom geometric alphabet. 8-unit stems, open counters, deliberately wide I.
glyphs={
 'I':('M0 0H32V8H20V56H32V64H0V56H12V8H0Z',32),
 'N':('M0 64V0H8L36 46V0H44V64H36L8 18V64Z',44),
 'E':('M0 0H40V8H8V27H33V35H8V56H40V64H0Z',40),
 'V':('M0 0H9L25 49L41 0H50L29 64H21Z',50),
 'T':('M0 0H48V8H28V64H20V8H0Z',48),
 'A':('M0 64L23 0H31L54 64H45L39 47H15L9 64Z M18 39H36L27 13Z',54),
 'B':('M0 0H25Q44 0 44 17Q44 26 35 30Q48 34 48 47Q48 64 27 64H0Z M8 8V27H24Q36 27 36 17Q36 8 24 8Z M8 35V56H26Q40 56 40 46Q40 35 26 35Z',48),
 'L':('M0 0H8V56H40V64H0Z',40),
 'H':('M0 0H8V27H34V0H42V64H34V35H8V64H0Z',42)
}
def custom(word,scale=1,tracking=9):
    parts=[];x=0
    for c in word:
        d,wid=glyphs[c];parts.append(group(path(d),x,0));x+=wid+tracking
    return group(''.join(parts),0,0,scale),(x-tracking)*scale
name,nw=custom('INEVITABLE',2.3,8)
small,sw=custom('THE',0.52,10)
ART['B2']=(group(small,30,14)+group(name,30,77),nw+60,256)

heavy,hw=lettering('INEVITABLE','heavy',142,-1.5)
head,hh=lettering('THE','space',30,54)
# Compressed headline mass and an unusually long, open THE; neither is a random icon.
ART['B3']=(group(head,34,12)+group(heavy,30,79),hw+60,256)

def lockup(cid,face,layout):
    mark=ART[cid]
    if layout=='horizontal':
        t,tw=lettering('The Inevitable',face,71,-.3)
        return group(mark,0,0,.9)+group(t,270,88),tw+306,256
    if layout=='stacked':
        top,tw=lettering('The',face,33)
        bottom,bw=lettering('Inevitable',face,67,-.3)
        width=max(bw+40,300)
        return group(mark,width/2-65,-4,.51)+group(top,(width-tw)/2,136)+group(bottom,(width-bw)/2,180),width,280
    top,tw=lettering('THE',face,32,11)
    bottom,bw=lettering('INEVITABLE',face,68,-.7)
    return group(mark,0,6,.91)+group(top,270,42)+group(bottom,270,118),bw+308,256

for cid,face,layout in [('F1','serif','horizontal'),('F2','space','stacked'),('F3','sans','compact')]:
    symbol=ART[cid]
    (OUT/f'{cid}-symbol.svg').write_text(svg(symbol,title=f'The Inevitable — {cid} independent symbol'))
    independent,iw=lettering('The Inevitable',face,96,-.2)
    (OUT/f'{cid}-wordmark.svg').write_text(svg(group(independent,24,72),iw+48,256,title=f'The Inevitable — {cid} independent wordmark'))
    ART[cid]=lockup(cid,face,layout)

for cid,art in sorted(ART.items()):
    body,w,h=(art if isinstance(art,tuple) else (art,256,256))
    (OUT/f'{cid}.svg').write_text(svg(body,w,h,f'The Inevitable — {cid} exploration'))
    (OUT/f'{cid}-reverse.svg').write_text(svg(body,w,h,f'The Inevitable — {cid} reversed exploration','#FFFFFF'))
    cairosvg.svg2png(bytestring=svg(body,w,h).encode(),write_to=str(ROOT/'previews'/f'{cid}.png'),output_width=round(w*2),output_height=round(h*2))

# A separate simplification hypothesis, not silently substituted for the primary artwork.
small=path('M88 84C88 64 146 36 189 32Q204 30 204 50V114L182 132C151 113 114 108 95 94Z M36 176C34 148 90 144 136 132L157 153C126 160 76 162 71 177C64 195 148 203 178 180C192 169 190 157 183 148L202 159C220 175 225 190 218 203C208 230 89 237 52 214C40 207 37 194 36 176Z')
(OUT/'G1-small-study.svg').write_text(svg(small,title='The Inevitable — G1 simplified small-size hypothesis'))

print(f'Built {len(ART)} original concepts, 6 hybrid components, and reverse studies.')
