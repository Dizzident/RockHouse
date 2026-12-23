"""In-plane strength of a cross wall or gable: every real stone of the shell a rigid block with friction joints and no tension (review of 2026-12-22,
concepts/allstone; run by calc.py). solve() returns the multiple of the design earthquake it stands. Joints may open as they slide (associated flow), so it errs high."""
from rockhouse.stonedata import GAMMA as GS
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from shapely.geometry import Polygon, box
from shapely.strtree import STRtree
F = .3048; XM = {'CW': 37.0, 'CE': 75.0, 'W': -0.98, 'E': 112.98}


def blocks(S,w):
    out=[]
    for p in S.P:
        if p.part!='sandstone_walls' or p.key[2]!=w: continue
        m=p.m.translate((-XM[w],0,0)).rotate((0,-90,0))       # (x,y,z)->( -z?, y, x)
        cs=m.slice(0.0); P=[np.array(c) for c in cs.to_polygons()]
        if not P: P=[]; b=p.m.bounding_box(); out.append((p.code,box(b[1],b[2],b[4],b[5]),p.m.volume()));continue
        q=max((Polygon(c) for c in P),key=lambda g:g.area); c=np.array(q.exterior.coords); 
        b=p.m.bounding_box(); g=Polygon(np.c_[c[:,1],c[:,0]]); gb=g.bounds
        if abs(gb[1]-b[2])>.02: g=Polygon(np.c_[c[:,1],-c[:,0]])
        out.append((p.code,g.simplify(.002),p.m.volume()))
    return out
def contacts(B,tol=.045):
    T=STRtree([b[1] for b in B]); C=[]
    for i,(c,g,v) in enumerate(B):
        for j in T.query(g.buffer(tol)):
            if j<=i: continue
            gj=B[j][1]
            ci=list(g.exterior.coords)
            for a,b in zip(ci[:-1],ci[1:]):
                a=np.array(a);b=np.array(b);L=np.hypot(*(b-a))
                if L<.05: continue
                t=(b-a)/L; n=np.array([t[1],-t[0]])
                if not g.exterior.is_ccw: n=-n                       # outward from i
                cj=list(gj.exterior.coords)
                for c0,d0 in zip(cj[:-1],cj[1:]):
                    c0=np.array(c0);d0=np.array(d0);Lj=np.hypot(*(d0-c0))
                    if Lj<.05: continue
                    if abs((d0-c0)[0]*t[1]-(d0-c0)[1]*t[0])/Lj>.03: continue
                    if (d0-c0)@t>0: continue                         # must run opposite
                    if abs((c0-a)@n)>tol or abs((d0-a)@n)>tol: continue
                    s0,s1=sorted(((c0-a)@t,(d0-a)@t)); s0=max(s0,0);s1=min(s1,L)
                    if s1-s0<.06: continue
                    C.append((i,int(j),a+t*s0,a+t*s1,t,n))
    return C
def solve(w,sg,mu,a=.123,amp=1.5,zh=33.25,R=0.,roofw=0.,roofself=0.,shr=1.,B=None,C=None,fix=None,dead_only=False,ret=False,openvert=False,pier=None):
    n=len(B); t_=2.*F
    rows=[];cols=[];val=[];r=np.zeros(3*n); lam=np.zeros(3*n)
    zc=[np.array(b[1].centroid.coords[0]) for b in B]
    def load(i,p,fy,fz,vec):
        vec[3*i]+=fy; vec[3*i+1]+=fz; vec[3*i+2]+=((p[0]-zc[i][0])*fz-(p[1]-zc[i][1])*fy)*F
    for i,b in enumerate(B):
        W=b[2]*F**3*GS; load(i,zc[i],0,-W,r); load(i,zc[i],sg*a*(amp if zc[i][1]>zh else 1)*W,0,lam)
    # roof: on the uppermost blocks, by plan width not covered from above
    top=[]
    for y in np.arange(2.25,48,.5):
        hi=max((i for i in range(n) if B[i][1].bounds[0]<=y<=B[i][1].bounds[2]),key=lambda i:B[i][1].bounds[3]); top.append((hi,y,B[hi][1].bounds[3]))
    for i,y,z in top:
        load(i,(y,z),0,-roofw/len(top),r); load(i,(y,z),sg*(a*1.5*roofself+R)/len(top),0,lam)
    k=0; G=[];gb=[]
    def var(i,j,p,d,c):
        for q,s in((i,-1),(j,1)):
            if q is None: continue
            f=s*d; rows.extend([3*q,3*q+1,3*q+2]);cols.extend([c]*3);val.extend([f[0],f[1],((p[0]-zc[q][0])*f[1]-(p[1]-zc[q][1])*f[0])*F])
    nv=0; meta=[]
    for (i,j,p,q,t,nn) in C+[(i,None,*x) for i,x in fix]:
        if openvert and abs(nn[0])>.99: continue
        m=(p+q)/2;p=m+(p-m)*shr;q=m+(q-m)*shr
        for e in(p,q):       # force on j along: N*n + T(+/-) as rays
            for s in(1,-1): var(i,j,e,nn+s*mu*t,nv); meta.append((i,j,np.hypot(*(q-p)),nn)); nv+=1
    if pier: # compression-only props: (y,z,cap): reaction on the block, pushing against sg
        for y,z,cap in pier:
            i=min(range(n),key=lambda i:np.hypot(B[i][1].centroid.x-y,B[i][1].centroid.y-z)); d=np.array([1. if y<25 else -1.,0]); var(None,i,np.array([y,z]),d,nv); meta.append(('prop',i,cap,d)); nv+=1
    A=coo_matrix((val,(rows,cols)),shape=(3*n,nv)).tocsr()
    from scipy.sparse import hstack,csr_matrix
    ub=[(0,m[2]) if m[0]=='prop' else (0,None) for m in meta]
    E=hstack([A,csr_matrix(lam[:,None])]).tocsr(); o=np.zeros(nv+1);o[-1]=-1
    q=linprog(o,A_eq=E,b_eq=-r,bounds=ub+[(0,20)],method='highs')
    if q.status: return (None,None) if ret else None
    return (q.x[-1],(q,meta,B)) if ret else q.x[-1]
def ready(S,w):
    B=[b for b in blocks(S,w) if not (b[1].bounds[2]-b[1].bounds[0]<.6 and (b[1].bounds[0]>49.9 or b[1].bounds[2]<.1))]; C=contacts(B); zmin=min(b[1].bounds[1] for b in B); fix=[]
    for i,b in enumerate(B):
        g=b[1].bounds
        if g[1]<zmin+.05 or (w=='E' and g[2]<.01 and abs(g[1]+5.25)<.01): fix.append((i,(np.array([g[0],g[1]]),np.array([g[2],g[1]]),np.array([1.,0]),np.array([0,-1.]))))
    return B,C,fix
