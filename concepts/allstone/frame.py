"""Rolling support frame for one 36 in solid rib: plane truss, two planes, standing on the attic floor beams."""
from rockhouse.stonedata import GAMMA as GS
import numpy as np, math
from shapely.geometry import Polygon
from rockhouse.model import House
from rockhouse.stone import rib_stones
h=House(); St,Jn,_=rib_stones(h); IN=.0254; D=h.D*12
vou=[d for d in St if d['code'][:2] in('RK','RW','RC')]
W=[(Polygon(d['poly']).area*36*IN**3*GS, Polygon(d['poly']).centroid.x) for d in vou]    # kN each, y in
gap=6.; zf=h.lv['attic']*12+10
sof=lambda y:h.rib_intrados(y/12)*12-gap
ys=[80,104,130,158,190,226,262,300]; top=[(y,sof(y)) for y in ys]+[(D-y,sof(y)) for y in ys[-2::-1]]
N=[(y,z) for y,z in top]; n=len(N)
bot=[(80,zf),(130,zf),(190,zf),(300,zf),(D-190,zf),(D-130,zf),(D-80,zf)]; inner=[(190,sof(190)-55),(300,sof(300)-75),(D-190,sof(190)-55)]
P=np.array(N+bot+inner); b0=n; i0=n+len(bot)
E=[(i,i+1,'chord') for i in range(n-1)]+[(b0+i,b0+i+1,'tie') for i in range(len(bot)-1)]
ix=lambda y,s:next(i for i,q in enumerate(N) if abs(q[0]-y)<1)
for sgn in(0,1):
    f=(lambda y:D-y) if sgn else (lambda y:y); B=lambda k:b0+(len(bot)-1-k if sgn else k); I=i0+(2 if sgn else 0)
    E+=[(ix(f(80),0),B(0),'post'),(ix(f(104),0),B(0),'web'),(ix(f(104),0),B(1),'web'),(ix(f(130),0),B(1),'post'),(ix(f(158),0),B(1),'web'),(ix(f(158),0),I,'web'),(I,B(2),'post'),(I,B(1),'web'),(ix(f(190),0),I,'web'),(ix(f(226),0),I,'web'),(I,i0+1,'web'),(ix(f(226),0),i0+1,'web'),(ix(f(262),0),i0+1,'web'),(i0+1,B(2),'web')]
E+=[(ix(300,0),i0+1,'web'),(i0+1,b0+3,'post')]
def solve(loads):
    K=np.zeros((2*len(P),)*2); L=[]
    for a,b,t in E:
        d=(P[b]-P[a])*IN; l=np.hypot(*d); c=d/l; A={'chord':46e-4,'tie':25e-4,'post':25e-4,'web':18e-4}[t]*2; k=2e8*A/l*np.outer(c,c); L.append((l,c,A))
        ii=[2*a,2*a+1,2*b,2*b+1]; K[np.ix_(ii,ii)]+=np.block([[k,-k],[-k,k]])
    fix=[2*b0,2*b0+1,2*(b0+len(bot)-1)+1]; fr=[i for i in range(2*len(P)) if i not in fix]; f=np.zeros(2*len(P))
    for y,w in loads:
        j=min(max(np.searchsorted([q[0] for q in N],y)-1,0),n-2); r=np.clip((y-N[j][0])/(N[j+1][0]-N[j][0]),0,1); f[2*j+1]-=w*(1-r); f[2*j+3]-=w*r
    kk=K[np.ix_(fr,fr)]; cond=np.linalg.cond(kk); u=np.zeros(2*len(P)); u[fr]=np.linalg.solve(kk,f[fr]); R=K@u-f
    F=[k_[2]*2e8/k_[0]*((u[[2*b,2*b+1]]-u[[2*a,2*a+1]])@k_[1]) for (a,b,t),k_ in zip(E,L)]
    return np.array(F),u,R,L,cond
half=[(y,w) for w,y in W]; both=half+[(D-y,w) for y,w in half]; one=half+[(D-y,w) for y,w in half[:-3]]
print('voussoirs a side',len(W),'kN a side',round(sum(w for w,_ in W)), 'heaviest t',round(max(w for w,_ in W)/9.81,2))
Fy=.350e6; r_={'chord':.057,'tie':.05,'post':.05,'web':.038}
worst={}; 
for nm,lo in(('both',both),('one side 3 ahead',one)):
    F,u,R,L,cond=solve([(y,1.5*w) for y,w in lo]); print(nm,'cond %.1e'%cond,'drop %.1f mm'%(-u[1::2].min()*1000/1.5),'feet kN',round(R[2*b0+1]/1.5),round(R[2*(b0+len(bot)-1)+1]/1.5))
    for (a,b,t),f,(l,c,A) in zip(E,F,L):
        fe=math.pi**2*2e8*r_[t]**2/l**2; lam=math.sqrt(Fy/fe); Cr=.9*A*Fy*(1+lam**2.68)**(-1/1.34); q=f/(.9*A*Fy) if f>0 else -f/Cr; worst[t]=max(worst.get(t,(0,0)),(q,round(f)))
print({k:(round(float(v[0]),2),float(v[1])) for k,v in worst.items()})
m=sum(l*A*7850 for l,c,A in L)
print('bare steel both planes %.1f t; with lagging, bracing, jacks, rollers x1.7 = %.1f t'%(m/1000,1.7*m/1000))
V=sum(w for w,_ in W)+1.7*m/1000*9.81/2; a=80*IN; print('each foot %.0f kN at %.2f m from the wall face; beam moment 1.5V.a.(1-a/L) = %.0f kNm (T1 2750, B1 1040 over full 50 ft; half span with the mid post is less)'%(V,a,1.5*V*a*(1-a/(D*IN))))
