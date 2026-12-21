import json, math, numpy as np
from collections import defaultdict
roads=json.load(open('/home/claude/repo-sosta/tools/osm-roads.json'))
segs=json.load(open('segments.json'));pts=json.load(open('colorpts.json'))
C=(41.13,14.78);KX=math.cos(math.radians(C[0]))*111320;KY=110540
P=lambda la,lo:((lo-C[1])*KX,(la-C[0])*KY)
U=lambda x,y:(round(y/KY+C[0],6),round(x/KX+C[1],6))
ABB={'Via San Giovanni di Dio':'134–166','Via XXV Luglio':'372–383','Via Mariano Russo':'403–409','Via Paolo Diacono':'38–60',
 'Lungocalore Manfredi di Svevia':'dal 266','Via Grimoaldo Re':'231–245','Piazza Cardinal Pacca':'597–616','Piazza Risorgimento':'1253–1305',
 'Piazzale Catullo':'750–765','Via del Sole':'886–909','Via Pertini':'1125–1150','Via Calandra':'1055–1062',"Via Martiri d'Ungheria":'1604–1612',
 'Via De La Salle':'1620–1633','Via Pacevecchia':'1774–1795'}
RENAME={'Via Venticinque Luglio':'Via XXV Luglio','Piazza Cardinale Bartolomeo Pacca':'Piazza Cardinal Pacca','Corso Vittorio Emanuele Terzo':'Corso Vittorio Emanuele',
 'Via Giovan Battista Perasso':'Via Perasso','Piazza Quattro Novembre':'Piazza IV Novembre','Corso Giuseppe Garibaldi':'Corso Garibaldi','Via Gaetano Rummo':'Via Rummo',
 'Via Sandro Pertini':'Via Pertini','Via Nicola Calandra':'Via Calandra',"Viale Martiri d'Ungheria":"Via Martiri d'Ungheria",'Via San Giovanni Battista de La Salle':'Via De La Salle',
 'Viale Antonio Mellusi':'Viale Mellusi','Viale Atlantici':'Viale degli Atlantici','Padiglione CUP':'Via Pacevecchia',
 'Parcheggio Padiglione Santa Maria':'Via Pacevecchia','Parcheggio Padiglione Santa Teresa della Croce':'Ospedale San Pio – parcheggio',
 'Parcheggio Padiglione San Pio':'Ospedale San Pio – parcheggio','Via Raffaele de Caro':'Via Raffaele De Caro','Piazza Leonida Bissolati':'Piazza Bissolati',
 'Via Nicola Giustiniani':'Via Giustiniani'}
# geometry of named streets (display names) for naming unnamed bits
named=defaultdict(list)
for r in roads:
    n=r['tags'].get('name')
    if n and r['tags'].get('highway'):named[RENAME.get(n,n)].append([P(a,b) for a,b in r['g']])
def dseg(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy;t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/l2)) if l2 else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
def dist_to(name,p):
    return min((dseg(p,L[i],L[i+1]) for L in named.get(name,[]) for i in range(len(L)-1)),default=1e9)
def nearest_name(p,prefer=None,maxd=60):
    if prefer:
        best=min(((dist_to(n,p),n) for n in prefer if n in named))
        if best[0]<maxd*2:return best[1]
    best=(1e9,None)
    for n,Ls in named.items():
        d=dist_to(n,p)
        if d<best[0]:best=(d,n)
    return best[1] if best[0]<maxd else None
# special named anchors for places missing in OSM as named ways
named['Piazza Risorgimento']=[[P(41.1291,14.7852),P(41.1284,14.7866)]]
named['Piazzale Catullo']=[[P(41.12935,14.77112),P(41.12947,14.7708)]]
named['Via San Giovanni di Dio'].append([P(41.1360,14.7714),P(41.1360,14.7714)])
out=[]
for s in segs:
    g=s['g'];mid=P(*g[len(g)//2])
    n=RENAME.get(s['name'],s['name'])
    if not n or s['park'] and n not in ABB:
        n2=nearest_name(mid,prefer=list(ABB) if s['col']=='S' else None)
        n=n or n2
        if s['park'] and s['name'] and n2 and s['col']=='S':n=n2
    if not n:n='Strisce blu'
    out.append({'n':n,'col':s['col'],'g':g,'park':s['park'],'way':s['way']})
# pixel-only clusters (no OSM way): fit polylines
seg_xy=[]
for r in roads:
    t=r['tags']
    if t.get('highway') in ('footway','path','steps','cycleway','track','platform','corridor'):continue
    if not(t.get('highway') or t.get('amenity')=='parking'):continue
    g=[P(a,b) for a,b in r['g']];seg_xy+= [(g[i],g[i+1]) for i in range(len(g)-1)]
from collections import defaultdict as dd
grid=dd(list)
for a,b in seg_xy:
    for gx in range(int(min(a[0],b[0])//25)-1,int(max(a[0],b[0])//25)+2):
        for gy in range(int(min(a[1],b[1])//25)-1,int(max(a[1],b[1])//25)+2):grid[(gx,gy)].append((a,b))
for col in 'BS':
    miss=[]
    for la,lo in pts[col]:
        p=P(la,lo)
        if not any(dseg(p,a,b)<9 for a,b in grid.get((int(p[0]//25),int(p[1]//25)),[])):miss.append(p)
    miss=np.array(miss)
    if not len(miss):continue
    # simple clustering: connected components with 6m link
    lab=-np.ones(len(miss),int);c=0
    for i in range(len(miss)):
        if lab[i]>=0:continue
        st=[i];lab[i]=c
        while st:
            j=st.pop();d=np.hypot(*(miss-miss[j]).T);nb=np.where((d<6)&(lab<0))[0];lab[nb]=c;st+=list(nb)
        c+=1
    for k in range(c):
        Q=miss[lab==k]
        if len(Q)<25:continue
        m=Q.mean(0);u,sv,vt=np.linalg.svd(Q-m);ax=vt[0];t=(Q-m)@ax
        if t.max()-t.min()<12:continue
        # polyline: bin along axis
        bins=np.linspace(t.min(),t.max(),max(2,int((t.max()-t.min())/8)+1));line=[]
        for i in range(len(bins)-1):
            sel=(t>=bins[i])&(t<=bins[i+1])
            if sel.sum():line.append(Q[sel].mean(0))
        if len(line)<2:continue
        mid=tuple(m);n=nearest_name(mid,prefer=list(ABB) if col=='S' else None,maxd=80) or 'Strisce blu'
        out.append({'n':n,'col':col,'g':[list(U(*p)) for p in line],'park':False,'way':None,'px':int(len(Q))})
# build final items
items=defaultdict(lambda:{'lines':[],'areas':[]})
parkcov=defaultdict(float)
for o in out:
    n=o['n'];col=o['col']
    if col=='S' and n not in ABB:
        mid=P(*o['g'][len(o['g'])//2]);n=min(((dist_to(k,mid),k) for k in ABB if k in named))[1];o['n']=n
    z='A' if col=='A' else 'B'
    ab=(col=='S') or (n in ABB and col=='B' and not any(x['n']==n and x['col']=='S' for x in out))
    key=(n,z,bool(ab))
    items[key]['lines'].append(o['g'])
    if o['park'] and o['way']:items[key].setdefault('ways',set()).add(o['way'])
res=[]
wayg={r['id']:r['g'] for r in roads}
for (n,z,ab),v in items.items():
    areas=[]
    for w in v.get('ways',()):
        g=wayg[w]
        if g[0]==g[-1] and len(g)>3:areas.append([[round(a,6),round(b,6)] for a,b in g])
    res.append({'n':n,'z':z,'abb':(ABB.get(n,'vedi cartello') if ab else None),'lines':v['lines'],'areas':areas})
res.sort(key=lambda r:(r['z'],r['n']))
json.dump(res,open('zones.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(res),'items',sum(len(r['lines']) for r in res),'lines',len(json.dumps(res))//1024,'KB')
for r in res:print(r['z'],'ABB' if r['abb'] else '   ',r['n'],len(r['lines']),r['abb'] or '')
