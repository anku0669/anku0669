#!/usr/bin/env python3
"""Render public GitHub contribution data as self-hosted SVG graphics."""
import os, json, urllib.request, math
from pathlib import Path
from html import escape

query = """query($login: String!) { user(login: $login) {
 contributionsCollection { contributionCalendar { totalContributions
 weeks { contributionDays { date contributionCount weekday } } } } } }"""
token=os.environ["GITHUB_TOKEN"]
login=os.environ.get("GITHUB_REPOSITORY_OWNER","anku0669")
req=urllib.request.Request("https://api.github.com/graphql",
 data=json.dumps({"query":query,"variables":{"login":login}}).encode(),
 headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","User-Agent":"luminal-contribution-renderer"})
with urllib.request.urlopen(req,timeout=30) as res:
    result=json.load(res)
if result.get("errors"): raise RuntimeError("GitHub GraphQL returned errors")
cal=result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks=cal["weeks"]; total=cal["totalContributions"]
days=[(x,d["weekday"],d["contributionCount"],d["date"]) for x,w in enumerate(weeks) for d in w["contributionDays"]]
maximum=max([c for _,_,c,_ in days]+[1])
out=Path("assets");out.mkdir(exist_ok=True)
def header(w,h,title):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="#0b1014" stroke="#354638"/>'
def polygon(pts,fill,stroke="none"):
    return '<polygon points="'+' '.join(f"{x:.2f},{y:.2f}" for x,y in pts)+f'" fill="{fill}" stroke="{stroke}" stroke-width=".5"/>'
def write(name,svg):
    (out/name).write_text(svg+"</svg>",encoding="utf-8")
# Isometric bars: date axis across, weekday depth, height proportional to log(count).
s=header(960,322,f"{total} contributions in the past year — isometric calendar")
s+='<g font-family="monospace" fill="#c7f86d"><text x="24" y="30" font-size="12" letter-spacing="2">CONTRIBUTION TOPOGRAPHY / 3D</text>'
s+=f'<text x="24" y="55" font-size="19" font-weight="bold">{total:,} contributions</text><text x="936" y="30" text-anchor="end" font-size="10" fill="#a4b4ab">GITHUB CALENDAR / 1 YEAR</text></g>'
for x,y,c,date in sorted(days,key=lambda a:(a[0]+a[1],a[1])):
    ox=60+x*15+y*7;oy=137+y*12-x*.65
    a=(ox,oy);b=(ox+12,oy-.52);d=(ox+7,oy+10);e=(b[0]+7,b[1]+10)
    h=3+(math.log1p(c)/math.log1p(maximum))*63 if c else 2
    top=[(p[0],p[1]-h) for p in [a,b,e,d]]
    col=("#213127","#365d35","#527f40","#7aad4d","#c7f86d")[0 if c==0 else min(4,1+int(3*math.log1p(c)/math.log1p(maximum)))]
    s+=f'<g><title>{escape(date)}: {c} contributions</title>'
    s+=polygon([top[1],top[2],e,b],"#253b2b" if c else "#17221e")
    s+=polygon([top[3],top[2],e,d],"#395738" if c else "#19241f")
    s+=polygon(top,col,"#0b1014")+'</g>'
s+='<path d="M24 273H936" stroke="#304339"/><g font-family="monospace" font-size="11" fill="#a4b4ab"><text x="24" y="299">DATE → / HEIGHT = LOG-SCALED CONTRIBUTION COUNT</text><text x="936" y="299" text-anchor="end">GENERATED FROM GITHUB GRAPHQL</text></g>'
write("contributions-3d.svg",s)
# The animated trace follows the actual calendar cells; never fabricates activity.
s=header(960,190,"Animated GitHub contribution calendar")
s+='<text x="24" y="29" font-family="monospace" font-size="12" letter-spacing="1.5" fill="#c7f86d">CONTRIBUTION TRACE / REAL ACTIVITY</text>'
for x,y,c,date in days:
    col=("#1b2723","#314d30","#4a713b","#7aab4d","#c7f86d")[0 if c==0 else min(4,1+int(3*math.log1p(c)/math.log1p(maximum)))]
    s+=f'<rect x="{24+x*16}" y="{48+y*15}" width="12" height="12" rx="2" fill="{col}"><title>{escape(date)}: {c}</title></rect>'
active=sorted((x,y) for x,y,c,_ in days if c)
if active:
    pts=[(30+x*16,54+y*15) for x,y in active]
    path="M"+" L".join(f"{x} {y}" for x,y in pts)
    s+=f'<path d="{path}" fill="none" stroke="#e2ffc5" stroke-width="1" opacity=".16"/><circle r="3.2" fill="#f1ffd9"><animateMotion path="{path}" dur="18s" repeatCount="indefinite"/></circle>'
s+='<text x="24" y="171" font-family="monospace" font-size="10" fill="#a4b4ab">ANIMATED TRACE THROUGH CONTRIBUTION DAYS / CALENDAR IS NOT SIMULATED</text>'
write("contributions-trace.svg",s)

# Recent 30-day activity graph, using the same real calendar data.
recent=sorted(days,key=lambda day:day[3])[-30:]
if recent:
    limit=max(4, math.ceil(max(d[2] for d in recent)/4)*4)
    def gx(i): return 58+i*866/max(1,len(recent)-1)
    def gy(n): return 197-n*135/limit
    pts=" ".join(f"{gx(i):.1f},{gy(d[2]):.1f}" for i,d in enumerate(recent))
    s=header(960,248,"Recent GitHub activity: "+recent[0][3]+" to "+recent[-1][3])
    s+='<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#c7f86d" stop-opacity=".3"/><stop offset="1" stop-color="#c7f86d" stop-opacity=".01"/></linearGradient></defs><g font-family="monospace"><text x="24" y="30" font-size="13" fill="#c7f86d" letter-spacing="1.5">RECENT ACTIVITY / LAST 30 DAYS</text>'
    s+=f'<text x="936" y="30" text-anchor="end" fill="#a4b4ab" font-size="12">{sum(d[2] for d in recent)} contributions</text>'
    for i in range(5):
        n=i*limit//4
        s+=f'<path d="M58 {gy(n)}H924" stroke="#26352e"/><text x="46" y="{gy(n)+4}" text-anchor="end" fill="#a4b4ab" font-size="11">{n}</text>'
    s+=f'<polygon points="58,197 {pts} {gx(len(recent)-1):.1f},197" fill="url(#area)"/><polyline points="{pts}" fill="none" stroke="#c7f86d" stroke-width="2.4" stroke-linejoin="round"/>'
    for i,d in enumerate(recent):
        s+=f'<circle cx="{gx(i):.1f}" cy="{gy(d[2]):.1f}" r="2.6" fill="#c7f86d"><title>{escape(d[3])}: {d[2]}</title></circle>'
        if i in (0,7,14,21,len(recent)-1):
            s+=f'<text x="{gx(i):.1f}" y="222" fill="#a4b4ab" font-size="10" text-anchor="middle">{escape(d[3][5:])}</text>'
    write("recent-activity.svg",s+"</g>")
