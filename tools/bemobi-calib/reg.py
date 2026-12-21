import json, math, glob, numpy as np, cv2
from PIL import Image
roads=json.load(open('/home/claude/repo-sosta/tools/osm-roads.json'))
SC=1304/1400  # screenshot px per css px
def merc(lat,lon,z):
    n=256*2**z*SC
    x=(lon+180)/360*n
    s=math.sin(math.radians(lat))
    y=(0.5-math.log((1+s)/(1-s))/(4*math.pi))*n
    return x,y
def inv(x,y,z):
    n=256*2**z*SC
    lon=x/n*360-180
    t=math.pi*(1-2*y/n)
    lat=math.degrees(math.atan(math.sinh(t)))
    return lat,lon
LAT0,LAT1,LON0,LON1=41.105,41.155,14.740,14.820
def raster(z,width=3):
    x0,y0=merc(LAT1,LON0,z);x1,y1=merc(LAT0,LON1,z)
    W,H=int(x1-x0)+1,int(y1-y0)+1
    img=np.zeros((H,W),np.uint8)
    for r in roads:
        t=r['tags']
        if not t.get('highway') or t.get('highway') in ('footway','path','steps','cycleway','track','platform','corridor'):continue
        pts=np.array([[merc(a,b,z)[0]-x0,merc(a,b,z)[1]-y0] for a,b in r['g']],np.int32)
        cv2.polylines(img,[pts],False,255,width)
    return img,(x0,y0)
def shot(key):
    f=glob.glob(f'/tmp/claude-tool-results/*/*{key}*')[0]
    a=np.array(Image.open(f).convert('RGB'))[:,552:1246].astype(int)
    return a
def roadmask(a):
    m=((a[:,:,0]>=250)&(a[:,:,1]>=250)&(a[:,:,2]>=250)).astype(np.uint8)*255
    m[:80,:60]=0  # zoom control
    m[840:,600:]=0  # torna su button
    return m
if __name__=='__main__':
    keys=['138508','152927','164519','193456','193457','193458']
    for z in (15,16,17):
        big,org=raster(z,3)
        bigb=cv2.GaussianBlur(big,(0,0),2)
        res=[]
        for k in keys:
            m=cv2.GaussianBlur(roadmask(shot(k)),(0,0),2)
            r=cv2.matchTemplate(bigb,m,cv2.TM_CCORR_NORMED)
            _,mx,_,loc=cv2.minMaxLoc(r)
            res.append((k,round(mx,3),loc))
        print(z,big.shape,res)
