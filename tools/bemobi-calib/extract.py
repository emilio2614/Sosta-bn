import json, math, numpy as np, cv2
from reg import *
Z=16
big,(x0,y0)=raster(Z,3);bigb=cv2.GaussianBlur(big,(0,0),2)
keys=['138508','152927','164519','193456','193457','193458']
COL={'A':(248,136,40),'B':(40,140,90),'S':(135,28,85)}
pts={k:[] for k in COL}
for key in keys:
    a=shot(key)
    m=cv2.GaussianBlur(roadmask(a),(0,0),2)
    r=cv2.matchTemplate(bigb,m,cv2.TM_CCORR_NORMED);_,mx,_,loc=cv2.minMaxLoc(r)
    if mx<0.25:continue
    ox,oy=loc
    for k,c in COL.items():
        d=np.sqrt(((a-np.array(c))**2).sum(2))
        msk=(d<38).astype(np.uint8)
        msk[:80,:60]=0;msk[840:,600:]=0
        msk=cv2.morphologyEx(msk,cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
        ys,xs=np.nonzero(msk)
        for x,y in zip(xs[::2],ys[::2]):
            pts[k].append(inv(x+ox+x0,y+oy+y0,Z))
for k in pts:print(k,len(pts[k]))
json.dump(pts,open('colorpts.json','w'))
