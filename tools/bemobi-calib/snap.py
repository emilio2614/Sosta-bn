import json, math, numpy as np
from collections import defaultdict
roads=json.load(open('/home/claude/repo-sosta/tools/osm-roads.json'))
pts=json.load(open('colorpts.json'))
C=(41.13,14.78);KX=math.cos(math.radians(C[0]))*111320;KY=110540
P=lambda la,lo:((lo-C[1])*KX,(la-C[0])*KY)
segs=[]  # (way_idx, ax,ay,bx,by, cum_start)
for wi,r in enumerate(roads):
    t=r['tags']
    if t.get('highway') in ('footway','path','steps','cycleway','track','platform','corridor','construction','proposed'):continue
    if not (t.get('highway') or t.get('amenity')=='parking'):continue
    g=[P(a,b) for a,b in r['g']];cum=0
    for i in range(len(g)-1):
        segs.append((wi,*g[i],*g[i+1],cum));cum+=math.dist(g[i],g[i+1])
    r['len']=cum;r['xy']=g
CELL=25;grid=defaultdict(list)
for si,(wi,ax,ay,bx,by,c0) in enumerate(segs):
    for gx in range(int(min(ax,bx)//CELL)-1,int(max(ax,bx)//CELL)+2):
        for gy in range(int(min(ay,by)//CELL)-1,int(max(ay,by)//CELL)+2):
            grid[(gx,gy)].append(si)
hits=defaultdict(lambda:defaultdict(list))  # way -> color -> along positions
TOL=9
for col,L in pts.items():
    for la,lo in L:
        x,y=P(la,lo);best=None
        for si in grid.get((int(x//CELL),int(y//CELL)),[]):
            wi,ax,ay,bx,by,c0=segs[si];dx,dy=bx-ax,by-ay;l2=dx*dx+dy*dy
            t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/l2)) if l2 else 0
            d=math.hypot(x-(ax+t*dx),y-(ay+t*dy))
            if d<TOL and (best is None or d<best[0]):best=(d,wi,c0+t*math.sqrt(l2))
        if best:hits[best[1]][col].append(best[2])
def intervals(v,gap=14,minlen=8):
    v=sorted(v);out=[];s=e=None
    for p in v:
        if s is None:s=e=p
        elif p-e<=gap:e=p
        else:
            if e-s>=minlen:out.append([s,e])
            s=e=p
    if s is not None and e-s>=minlen:out.append([s,e])
    return out
def subline(r,s,e):
    g=r['g'];xy=r['xy'];res=[];cum=0
    for i in range(len(g)-1):
        l=math.dist(xy[i],xy[i+1])
        a,b=cum,cum+l
        if b>=s and a<=e and l>0:
            t0=max(0,(s-a)/l);t1=min(1,(e-a)/l)
            p0=[g[i][0]+(g[i+1][0]-g[i][0])*t0,g[i][1]+(g[i+1][1]-g[i][1])*t0]
            p1=[g[i][0]+(g[i+1][0]-g[i][0])*t1,g[i][1]+(g[i+1][1]-g[i][1])*t1]
            if not res:res.append(p0)
            res.append(p1)
        cum=b
    return [[round(a,6),round(b,6)] for a,b in res]
out=[]
for wi,cols in hits.items():
    r=roads[wi];name=r['tags'].get('name','')
    for col,v in cols.items():
        for s,e in intervals(v):
            out.append({'way':r['id'],'name':name,'col':col,'len':round(e-s),'n':sum(1 for p in v if s<=p<=e),'g':subline(r,max(0,s-3),min(r['len'],e+3)),'park':r['tags'].get('amenity')=='parking'})
json.dump(out,open('segments.json','w'))
agg=defaultdict(lambda:defaultdict(int))
for o in out:agg[o['name'] or '(senza nome)'][o['col']]+=o['len']
for n in sorted(agg,key=lambda n:-sum(agg[n].values())):print(f"{n:45s}",dict(agg[n]))
