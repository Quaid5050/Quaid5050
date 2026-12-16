#!/usr/bin/env python3
"""Render assets/code-card.svg from code_stats.py output.

Usage: code_card.py <stats.json> <visibility.txt> <out.svg>
Only totals are drawn; no repository names appear in the card.
"""
import json, sys, datetime
d=json.load(open(sys.argv[1])); vis=dict(l.split() for l in open(sys.argv[2]))
out=sys.argv[3]
COL={'Dart':'#00B4AB','TypeScript':'#3178c6','C#':'#178600','Python':'#ffd43b','Swift':'#F05138','Kotlin':'#A97BFF','PHP':'#4F5D95',
 'Go':'#00ADD8','JavaScript':'#f1e05a','HTML':'#e34c26','CSS':'#663399','Astro':'#ff5a03','Shell':'#89e051','SQL':'#e38c00','YAML':'#cb171e','Markdown':'#083fa1'}
BG,CARD,TXT,MUT,GRID,GREEN,RED='#0d1117','#161b22','#e6edf3','#8b949e','#21262d','#3fb950','#f85149'
F='font-family="Segoe UI,Helvetica,Arial,sans-serif"'
def k(n): return f"{n/1e6:.2f}M" if n>=1e6 else (f"{n/1e3:.0f}k" if n>=1e3 else str(n))
code={L:a for L,a in d['lang'].items() if L not in ('Markdown','YAML')}
adds=sum(code.values()); dels=sum(v for L,v in d['del'].items() if L not in ('Markdown','YAML'))
priv=pub=0
for u,(a,_) in d['repos'].items():
    r=u.split('github.com')[-1].lstrip('/:').removesuffix('.git')
    if vis.get(r)=='PUBLIC': pub+=a
    else: priv+=a
W,H=1200,560; o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
 f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
 f'<text x="40" y="52" fill="{TXT}" {F} font-size="24" font-weight="700">A year in code</text>',
 f'<text x="40" y="76" fill="{MUT}" {F} font-size="13">My own commits, public and private, last 12 months · counted per file, without lock, vendor and generated files</text>']
# stat tiles
tiles=[("+"+k(adds),"lines written",GREEN),("−"+k(dels),"lines removed",RED),(str(len(d['repos'])),"repositories",TXT),(f"{len(code)}","languages",TXT)]
for i,(v,l,c) in enumerate(tiles):
    x=40+i*285
    o+= [f'<rect x="{x}" y="96" width="265" height="78" rx="8" fill="{CARD}"/>',
         f'<text x="{x+18}" y="136" fill="{c}" {F} font-size="28" font-weight="700">{v}</text>',
         f'<text x="{x+18}" y="160" fill="{MUT}" {F} font-size="13">{l}</text>']
# languages
o.append(f'<text x="40" y="210" fill="{TXT}" {F} font-size="15" font-weight="600">Languages (lines written)</text>')
top=sorted(code.items(),key=lambda x:-x[1])[:10]; mx=top[0][1]
for i,(L,a) in enumerate(top):
    y=228+i*28; bw=370*a/mx
    o+= [f'<text x="40" y="{y+14}" fill="{TXT}" {F} font-size="13">{L}</text>',
         f'<rect x="140" y="{y+2}" width="370" height="16" rx="4" fill="{GRID}"/>',
         f'<rect x="140" y="{y+2}" width="{max(bw,3):.1f}" height="16" rx="4" fill="{COL.get(L,"#8b949e")}"/>',
         f'<text x="{150+max(bw,3):.1f}" y="{y+15}" fill="{MUT}" {F} font-size="12">+{k(a)} · {100*a/adds:.0f}%</text>']
# languages by month: one stacked bar per month, coloured by language
o.append(f'<text x="640" y="210" fill="{TXT}" {F} font-size="15" font-weight="600">Languages by month</text>')
today=datetime.date.today(); months=[]
for i in range(11,-1,-1):
    y,m=today.year,today.month-i
    while m<=0: m+=12; y-=1
    months.append(f"{y}-{m:02d}")
ML=d.get('month_lang',{})
TOPN=[L for L,_ in sorted(code.items(),key=lambda x:-x[1])[:6]]
def stack(m):
    c=ML.get(m,{}); parts=[(L,c.get(L,0)) for L in TOPN]
    parts.append(('Other',sum(v for L,v in c.items() if L in code and L not in TOPN)))
    return [(L,v) for L,v in parts if v>0]
tot={m:sum(v for _,v in stack(m)) for m in months}
mx2=max(tot.values()) or 1
base=446; H2=196; bwid=34
for i,m in enumerate(months):
    x=650+i*44; y=base; t=tot[m]
    label=datetime.date(int(m[:4]),int(m[5:]),1).strftime("%b")
    o.append(f'<rect x="{x}" y="{base-H2}" width="{bwid}" height="{H2}" rx="3" fill="{CARD}"/>')
    if t:
        h=max(H2*t/mx2,4); scale=h/t
        for L,v in stack(m):
            hh=v*scale; y-=hh
            o.append(f'<rect x="{x}" y="{y:.1f}" width="{bwid}" height="{hh:.1f}" fill="{COL.get(L,MUT)}"><title>{label}: {L} +{v}</title></rect>')
        o.append(f'<text x="{x+bwid/2}" y="{y-6:.1f}" fill="{MUT}" {F} font-size="10" text-anchor="middle">{k(t)}</text>')
    o.append(f'<text x="{x+bwid/2}" y="{base+18}" fill="{MUT}" {F} font-size="11" text-anchor="middle">{label}</text>')
lx=650
for L in TOPN+['Other']:
    o+= [f'<rect x="{lx}" y="{base+32}" width="10" height="10" rx="2" fill="{COL.get(L,MUT)}"/>',
         f'<text x="{lx+14}" y="{base+41}" fill="{MUT}" {F} font-size="11">{L}</text>']
    lx+=14+len(L)*6.5+14
# public vs private
tot=priv+pub or 1; pw=1120*priv/tot
o+= [f'<text x="40" y="528" fill="{TXT}" {F} font-size="13" font-weight="600">Private {100*priv/tot:.0f}%</text>',
     f'<text x="1160" y="528" fill="{TXT}" {F} font-size="13" font-weight="600" text-anchor="end">Public {100*pub/tot:.0f}%</text>',
     f'<rect x="40" y="536" width="1120" height="10" rx="5" fill="#58a6ff"/>',
     f'<rect x="40" y="536" width="{pw:.1f}" height="10" rx="5" fill="#a371f7"/>']
o.append('</svg>'); open(out,'w').write('\n'.join(o))
print(f"adds {adds} dels {dels} private {priv} public {pub}")
