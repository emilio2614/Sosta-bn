import json, numpy as np, cv2
from reg import *
Z=16;big,(x0,y0)=raster(Z,3);bigb=cv2.GaussianBlur(big,(0,0),2)
zones=json.load(open('zones.json'))
COL={'A':(248,136,40),'B':(40,140,90),'S':(135,28,85)}
tot={k:[0,0,0,0] for k in COL}  # official px, official covered, mine px, mine confirmed
for key in ['138508','152927','164519','193456','193457','193458']:
    a=shot(key);m=cv2.GaussianBlur(roadmask(a),(0,0),2)
    r=cv2.matchTemplate(bigb,m,cv2.TM_CCORR_NORMED);_,mx,_,(ox,oy)=cv2.minMaxLoc(r)
    if mx<0.25:continue
    H,W=a.shape[:2]
    for k,c in COL.items():
        off=(np.sqrt(((a-np.array(c))**2).sum(2))<38).astype(np.uint8);off[:80,:60]=0;off[840:,600:]=0
        mine=np.zeros((H,W),np.uint8)
        for it in zones:
            kk='S' if it['abb'] and k=='S' else ('A' if it['z']=='A' else 'B')
            if (k=='S')!=(bool(it['abb'])) and k=='S':continue
            if k!='S' and (('A' if it['z']=='A' else 'B')!=k):continue
            if k=='S' and not it['abb']:continue
            for L in it['lines']:
                p=np.array([[merc(la,lo,Z)[0]-x0-ox,merc(la,lo,Z)[1]-y0-oy] for la,lo in L],np.int32)
                cv2.polylines(mine,[p],False,1,4)
        mine[:80,:60]=0;mine[840:,600:]=0
        d_off=cv2.dilate(off,np.ones((9,9),np.uint8));d_mine=cv2.dilate(mine,np.ones((9,9),np.uint8))
        tot[k][0]+=int(off.sum());tot[k][1]+=int((off&d_mine).sum());tot[k][2]+=int(mine.sum());tot[k][3]+=int((mine&d_off).sum())
for k,(o,oc,mi,mc) in tot.items():
    print(k,f"ufficiale coperto: {oc/o:.0%}  ({o} px) | miei confermati: {mc/max(mi,1):.0%}")
