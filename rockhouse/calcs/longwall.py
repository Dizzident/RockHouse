"""East-west sway of a whole long wall in elevation: every sandstone stone a rigid block, the roof on its rib heads as keyed bodies (review of 2026-12-22,
concepts/allstone; run by calc.py). wall() returns the ground acceleration (g) it stands, the roof shaken amp times as hard."""
from rockhouse.stonedata import GAMMA as GS
import collections, numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
FT = .3048; G = {'granite': 26.5, 'granite_smooth': 26.5, 'granite_roof': 26.5, 'sandstone': GS}; FR = [9, 18, 27, 50, 62, 85, 94, 103]; TH = 2.
ROOF = {'granite_ridge', 'granite_roof_N', 'granite_roof_S', 'granite_struts', 'deck_keys', 'sandstone_planks'}
gable = lambda p: p[1] == 'sandstone_walls' and p[3][2] in 'WE'
cross = lambda p: p[1] == 'sandstone_walls' and p[3][2] in ('CW', 'CE')
rib = lambda p: p[1] == 'sandstone_ribs'
rf = lambda p: p[1] in ROOF


def centroid(m):
    q = m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype(float); t = v[np.asarray(q.tri_verts)]; d = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])); return (t.sum(1) * d[:, None]).sum(0) / 4 / d.sum()


def pieces(S):
    """(code, part, kind, key, box, weight kN, centre) of every stone of the shell."""
    return [(p.code, p.part, p.kind, p.key, tuple(p.m.bounding_box()), p.m.volume() * FT ** 3 * G[p.mat], centroid(p.m)) for p in S.P if p.mat in G]


def wall(P,face,mu=.6,amp=1.5,shr=.95,heads=True,rod=0.,rodtop=16,push=1,z0k=0,distr=None,keys=False,out=False,split=True,lost=0.):
    B=[]
    for p in P:
        if p[1]!='sandstone_walls' or p[3][2]!=face: continue
        b=p[4]; k=round(b[2]*12/21)
        if k<z0k: continue
        x0,x1=b[0],b[3]
        for g in FR:
            if abs(x1-(g-.5))<.05: x1=g
            if abs(x0-(g+.5))<.05: x0=g
        B.append([k,x0,x1])
    ks=max(b[0] for b in B)
    for k in range(11,19):                                                     # springers: 36 in blocks on the rib line
        for g in FR:
            if not any(b[0]==k and b[1]<g-.1 and b[2]>g+.1 for b in B):
                l=[b for b in B if b[0]==k and abs(b[2]-g)<1.6 and b[1]<g and b[2]<=g+.01]; r_=[b for b in B if b[0]==k and abs(b[1]-g)<1.6 and b[1]>=g-.01]
                xl=max([b[2] for b in l] or [g-1.5]); xr=min([b[1] for b in r_] or [g+1.5]); xl=max(xl,g-1.5); xr=min(xr,g+1.5)
                if xr-xl>.3: B.append([k,xl,xr])
    M=[]                                                                       # merge the two halves of each jamb
    for b in sorted(B):
        if M and M[-1][0]==b[0] and any(abs(b[1]-g)<.02 for g in FR) and abs(M[-1][2]-b[1])<.02 and M[-1][2]-M[-1][1]<1.6 and b[2]-b[1]<1.6: M[-1][2]=b[2]
        else: M.append(list(b))
    B=M; n=len(B); H=1.75; W=[ (b[2]-b[1])*H*TH*FT**3*GS*(1.5 if b[0]>=11 and any(abs((b[1]+b[2])/2-g)<.8 for g in FR) else 1.) for b in B]
    topk=max(b[0] for b in B); zt=(topk+1)*H; half=lambda f:sum(p[5] for p in P if f(p))/2
    Wr=half(lambda p:rf(p) and p[6][2]>34)+half(rib)*1.5*.8; zr=sum(p[5]*p[6][2] for p in P if rf(p))/sum(p[5] for p in P if rf(p))
    # what gables, cross walls, skin and piers add at the wall head per side (demand less their own rocking resistance)
    Dx=Rx=0.
    for p in P:
        z=p[6][2]; w=p[5]
        if z<0: continue
        s_=1. if p[1] in('granite_piers','granite_wall') and ((p[6][1]<25)==(face=='S')) else .5 if gable(p) or cross(p) else 0
        if not s_: continue
        a=1. if distr is None else distr(z)
        if distr is None and z>33.25: a=amp
        if gable(p) or cross(p): r,du=(1.9/33.25,1) if z>33.25 else (.95/33.25,z/33.25)
        elif p[1]=='granite_piers': r,du=1.8/35,(z+3.5)/35
        else: r,du=0,min(1,z/33.25)
        Dx+=s_*w*du*a; Rx+=s_*w*r
    rows=[];cols=[];vals=[]; nv=0; Gt=[]
    def put(b,col,x,z,fx,fz):
        for i,v in ((0,fx),(1,fz),(2,x*fz-z*fx)):
            if v: rows.append(3*b+i); cols.append(col); vals.append(v)
    SUP=[(1,1)]+[(g,1.5) for g in (9,18,27)]+[(37,1.5)]+[(g,1.5) for g in(50,62)]+[(75,1.5)]+[(g,1.5) for g in(85,94,103)]+[(111,1)]; xs=[0]+[(SUP[i][0]+SUP[i+1][0])/2 for i in range(len(SUP)-1)]+[112]; TR=[(xs[i+1]-xs[i])/112 for i in range(len(SUP))]; nb=n+(len(SUP) if split else 1); R_=n; con=[]
    by=collections.defaultdict(list)
    for i,b in enumerate(B): by[b[0]].append(i)
    J=[]
    for k in by:
        for i in by[k]:
            if k==z0k: J.append((i,None,B[i][1],B[i][2],k*H,0))
            else:
                for j in by.get(k-1,()):
                    lo,hi=max(B[i][1],B[j][1]),min(B[i][2],B[j][2])
                    if hi-lo>.08: J.append((i,j,lo,hi,k*H,0))
            if heads:
                for j in by[k]:
                    if abs(B[i][1]-B[j][2])<.04 and i!=j: J.append((i,j,k*H,(k+1)*H,B[i][1],1))
    for i in by[topk]:                                                         # roof body sits on rib heads, cross walls, gables only
        for si,(g,hw) in enumerate(SUP):
            lo,hi=max(B[i][1],g-hw),min(B[i][2],g+hw)
            if hi-lo>.08: J.append((R_+(si if split else 0),i,lo,hi,zt,0))
    A=[]; 
    for (u,l,a,b,c,v) in J:
        m_=(a+b)/2; a,b=m_+(a-m_)*shr,m_+(b-m_)*shr
        pts=((a,c),(b,c)) if not v else ((c,a),(c,b)); N_=(0,1) if not v else (1,0); T_=(1,0) if not v else (0,1)
        for q,(pt,d) in enumerate(((pts[0],N_),(pts[1],N_),(pts[0],T_))):
            put(u,nv+q,*pt,*d)
            if l is not None: put(l,nv+q,*pt,-d[0],-d[1])
        A.append(nv); nv+=3
    nr=0
    if rod:
        for g in FR:
            i=next(i for i in by[rodtop] if B[i][1]<g+.01 and B[i][2]>g-.01); put(i,nv,g,0,0,-1); nv+=1; nr+=1
    S=nv; nv+=1; rhs=np.zeros(3*nb)
    for i,b in enumerate(B):
        z=(b[0]+.5)*H; a=(distr(z) if distr else (amp if z>33.25 else 1.)); rhs[3*i+1]+=W[i]; rhs[3*i+2]+=W[i]*(b[1]+b[2])/2; f=push*W[i]*a
        put(i,S,0,z,-f,0)
    ar=distr(zr) if distr else amp; links=[]
    for si,(g,hw) in enumerate(SUP if split else [(56,0)]):
        t=TR[si] if split else 1.; r=R_+si; rhs[3*r+1]+=Wr*t*(1-lost); rhs[3*r+2]+=Wr*t*g*(1-lost); put(r,S,0,zt if split else zr,-push*Wr*t*ar,0); put(r,S,0,zt,-push*Dx*t,0); rhs[3*r]+=-push*Rx*t; rhs[3*r+2]+=zt*push*Rx*t
    if split:
        for si in range(len(SUP)-1): put(R_+si,nv,0,zt,1,0); put(R_+si+1,nv,0,zt,-1,0); nv+=1; links.append(1)
    g_r=[];g_c=[];g_v=[]; e=0
    for a in A:
        for s in (1,-1): g_r+=[e]*3; g_c+=[a,a+1,a+2]; g_v+=[-mu,-mu,s]; e+=1
    bd=[(0,None),(0,None),(None,None)]*len(A)+[(0,rod)]*nr+[(0,None)]+[(None,None)]*len(links); o=np.zeros(nv); o[S]=-1
    q=linprog(o,A_ub=coo_matrix((g_v,(g_r,g_c)),shape=(e,nv)).tocsr(),b_ub=np.zeros(e),A_eq=coo_matrix((vals,(rows,cols)),shape=(3*nb,nv)).tocsr(),b_eq=rhs,bounds=bd,method='highs')
    if out: print("blocks",n,"joints",len(A),"Wr %.0f Dx %.0f Rx %.0f wall %.0f zr %.1f"%(Wr,Dx,Rx,sum(W),zr))
    return round(-q.fun,3) if q.status==0 else q.message[:60]


def gable_strip(H, t=.58, ws=14.02, wl=21.02, N=79., amp=1.5, top=33.25, z0=-14.):
    """Out-of-plane start of rocking (g) of a strip of gable H ft high between level supports: three hinges, the middle one where it is worst."""
    b = 9.; L = H * FT; za = (top - z0) * FT; zs = (np.arange(400) + .5) * L / 400
    for x in np.linspace(.15, .9, 76):
        k = x / (1 - x); r = ws * L * x * t / 2 + ws * L * (1 - x) * (t + t / 2 * k) + N * (t + t * k); v = np.where(zs < L * x, zs, L * x * (L - zs) / (L * (1 - x))); a = np.where(zs > za, amp, 1.); b = min(b, r / ((wl * v * a).sum() * L / 400))
    return b
