"""The all-stone rib (one solid 36 in rib, the wall and the granite pier of a frame line) as rigid blocks: a linear program on every real bed and joint, no
tension, friction at each. Roof loads course by course, no steel. Written in the review of 2026-12-22 (concepts/allstone), run by concepts/allstone/calc.py.
A static answer: it says that a safe line of force exists inside the stone at this friction, not that the stone will find it."""
from rockhouse.stonedata import GAMMA as GS
import math, numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, hstack, csr_matrix
from ..model import House
from .thrust import Arch
from ..stone import rib_stones, pier_edge
h = House(); St, Jn, info = rib_stones(h); I = .0254; FT = .3048; c = math.cos(h.pitch); base = Arch(h, 10, 7.5, 7.5)
NR = len(St); I20 = [i for i, q in enumerate(St) if q['code'] == 'RK20'][0]
def area(q): P=np.array(q['poly'],float); x,y=P.T; X,Y=np.roll(x,-1),np.roll(y,-1); cr=x*Y-X*y; a=cr.sum()/2; return abs(a),((x+X)*cr).sum()/6/a,((y+Y)*cr).sum()/6/a
top=lambda y: next(i for i,q in enumerate(St) if q['code']=='RC%d'%(1 if y<236.2 else 2 if y<271.6 else 3))
def build(trib=10,dS=7.5,dN=7.5,win=.35,wr=36,mu=.6,shrink=1.,snow=(0,0),gd=1.,ah=None,amp=1.,wind=0.,SG=1,planks=(99,99),bars=(99,99),crown=True,walls=True,deck=True,decto=None,pw_in=36,cap=None,hook=True,rib_top=None,er=0.,keyed=(),muk=2.,cuts={},floor=(),rods=(),hties=(),fz=None):
    b=trib*FT; pw=pw_in*I; F=[]; t_pl=15 if trib>10.01 else 14; decto=decto if decto is not None else I20; w_=wr*I; bl={}
    n_=NR if rib_top is None else rib_top
    for s in 'SN':
        for k in range(-2,11): bl[s,'A',k]=1
        for i in range(n_): bl[s,'R',i]=1
        for k in range(-2,18): bl[s,'P',k]=1
    A=lambda k:(s,'A',k) if k<11 else (s,'R',k-11)
    H=[]                                                                       # fixed horizontal loads (block,y,z,fy to south)
    for s,d in (('S',dS),('N',dN)):
        nose=-(3.5+d)*12+er/25.4
        def load(B,y,z,w,wh=None,a=1.):
            if fz: a=fz(z)
            F.append((B,y*I,z*I,(w if wh is None else wh)*a,w,s))
        for i,q in enumerate(St[:n_]): a_,y,z=area(q); load((s,'R',i),y,z,gd*a_*I*I*w_*GS,None,amp if z>399 else 1.)
        if crown and n_==NR:
            for k in range(32,36):
                e=np.linspace(18*k-348,300,12)
                for u,v in zip(e,e[1:]): load((s,'R',top((u+v)/2)),(u+v)/2,21*k+10.5,gd*(v-u)*21*I*I*w_*GS,None,amp)
        for k in range(-2,19):
            if A(k)[1]=='R' and A(k)[2]>=n_: continue
            f=.5 if k==18 else 1; bay=(b-max(pw,w_))*(1-win); w=24*21*I*I*bay*f*GS
            if k<11: w+=24*21*I*I*w_*GS
            Bw=A(k) if k<15 else (s,'R',2)                                  # wall over the heads stands on the lintels: it reaches the rib at course 13
            if Bw[1]=='R' and Bw[2]>=n_: Bw=A(k)
            load(Bw,-12,21*k+10.5,gd*w)
            if k<18:
                load(A(k),-(24+6.875+5.56),21*k+10.5,0,11.125*21*I*I*.9554*bay*26.5)
                o=max(nose,pier_edge(-(3.5+d)*12,k)); load((s,'P',k),(o-30)/2,21*k+10.5,gd*(-30-o)*21*I*I*pw*26.5)
        eave=-(3.5+d+1.5)*12; j0=math.ceil((eave+372)/18-1e-9); first=min(k for k in range(-2,18) if pier_edge(-(3.5+d)*12,k)>nose-er/25.4+1) if d<20 else 0
        sn=snow[0 if s=='S' else 1]; pl,br=planks['SN'.index(s)],bars['SN'.index(s)]; up=1 if (s=='S')==(SG<0) else -1   # windward slope: the one the push comes from
        ys=np.linspace(eave,300,int((300-eave)/2)+1)
        for u,v in zip(ys,ys[1:]):
            y=(u+v)/2; j=int((y+372)//18); g=26.5 if j<=j0 else GS; dy=(v-u)*I*b
            wp=(t_pl*I*.96*g/c*dy if j>=j0 and j<=pl else 0); wg=((18*I*1.0067-er/1000)*26.5/c+13*I*1.65/c)*dy if j<=br else 0; w=wp+wg
            if w==0 and sn==0 and not wind: continue
            B=(s,'P',min(17,max(j-1,first-1))) if y<-30 else A(j-1) if j<=20 else (s,'R',I20) if j==21 else (s,'R',j-12) if j<=31 else (s,'R',top(y))
            if B not in bl: continue
            z=(h.z_plank(y/12)+h.roof_dz/2)*12; full=gd*w+sn*dy
            if B[1]=='P' and deck: load(B,y,z,full,0); load((s,'R',decto),y,z,0,w,amp)
            else: load(B,y,z,full,w,amp)
            if wind and j<=br: q=.5*wind*dy; tgt=(s,'R',decto) if (B[1]=='P' and deck) else B; H.append((tgt,y,z,q*h.tan)); load(B,y,z,-up*-q if False else (q if up>0 else -q),0)
        for y,v_,g in ((eave+9,1.4,26.5),(294,4.368/2,26.5),(297,2.352/2,GS)):
            if (y<0 and br<99 and br<j0) or (y>0 and br<36): continue
            w=v_*FT*FT*g*b; z=(h.z_plank(y/12)+h.roof_dz)*12; B=(s,'P',first-1) if y<0 else (s,'R',NR-1)
            if y<0 and deck: load(B,y,z,gd*w,0); load((s,'R',decto),y,z,0,w,amp)
            else: load(B,y,z,gd*w,w,amp)
        if wind and up>0:
            for k in range(-1,18): q=.6*wind*21*I; H.append(((s,'P',k),nose,21*k+10.5,q*pw)); H.append((A(k),-24,21*k+10.5,q*(b-pw)))
    ids={k:i for i,k in enumerate(bl)}; con=[]; ya=-(24-4.375)
    for s in 'SN':
        for k in range(-2,11): con.append(((s,'A',k),(s,'A',k-1) if k>-2 else None,(0,21*k),(ya,21*k)))
        con.append(((s,'R',0),(s,'A',10),(0,231),(ya,231)))
        for i in range(1,n_):
            f,o=Jn[i-1]; o=(ya if i<=8 else max(o[0],ya),o[1]) if i<10 else o; con.append(((s,'R',i),(s,'R',i-1),f,o))      # courses 13, 14: the lintel ends fill the springer's place, the bed runs on
        d=dS if s=='S' else dN
        for k in range(-2,18): con.append(((s,'P',k),(s,'P',k-1) if k>-2 else None,(-30,21*k),(max(-(3.5+d)*12+er/25.4,18*k-348),21*k)))
    if n_==NR: con.append((('S','R',NR-1),('N','R',NR-1),Jn[NR-1][0],Jn[NR-1][1]))
    con=[(u,l,((cuts[u[1],u[2]] if p[0]>=cuts[u[1],u[2]] else p[0]),p[1]) if (u[1],u[2]) in cuts else p,q) for u,l,p,q in con]
    for (B,y,z,wv,wh) in floor:                                                  # floor reactions kN (vertical, seismic mass) on both walls
        for s in 'SN': F.append(((s,*B),y*I,z*I,wh,wv,s))
    nb=len(ids); ns=len(base.struts); nv=3*len(con)+2*ns+2*len(rods)+len(hties)+1; E=lil_matrix((3*nb,nv)); rhs=np.zeros(3*nb); G=[]; bd=[]
    Y=lambda s,y:y if s=='S' else 50*.3048-y
    def put(B,col,y,z,fy,fz): i=3*ids[B]; E[i,col]+=fy; E[i+1,col]+=fz; E[i+2,col]+=y*fz-z*fy
    for j,(u,l,p,q) in enumerate(con):
        s=u[0]; P=np.array([Y(s,p[0]*I),p[1]*I]); Q=np.array([Y(s,q[0]*I),q[1]*I]); M_=(P+Q)/2; P,Q=M_+(P-M_)*shrink,M_+(Q-M_)*shrink
        t=(Q-P)/np.linalg.norm(Q-P); n=np.array([-t[1],t[0]])
        if l and l[0]!=u[0]: n=np.array([-1.,0]); t=np.array([0,1.])
        elif n[1]<0: n=-n
        for a,(pt,dv) in enumerate(((P,n),(Q,n),(P,t))):
            put(u,3*j+a,*pt,*dv)
            if l: put(l,3*j+a,*pt,*(-dv))
        bd+=[(0,None),(0,None),(None,None)]
        m_=muk if (u[1],u[2]) in keyed else mu
        for sg in (1,-1): r=np.zeros(nv); r[3*j]=r[3*j+1]=-m_; r[3*j+2]=sg; G.append(r)
    for si,s in enumerate('SN'):
        for j,(k,kind) in enumerate(base.struts):
            t,hd=base.toe[j],base.head[j]; u=np.array([Y(s,hd[0]),hd[1]])-np.array([Y(s,t[0]),t[1]]); u/=np.linalg.norm(u); col=3*len(con)+si*ns+j
            kt=int(t[1]/I//21); kh=int(hd[1]/I//21); B2=(s,'A',kh) if kh<11 else (s,'R',kh-11)
            if B2 not in ids: bd.append((0,0)); continue
            put((s,'P',kt),col,Y(s,t[0]),t[1],*(-u)); put(B2,col,Y(s,hd[0]),hd[1],*u); bd.append((base.lo[j] if hook else 0,base.cap[j]))
    c0=3*len(con)+2*ns
    for (B,y,Tm,lo) in rods:                                                     # upright rod: top plate on block B at y, foot in the rock
        for s in 'SN': put((s,*B),c0,Y(s,y*I),0,0,-1); bd.append((lo,Tm)); c0+=1
    for (B1,z1,B2_,z2,Tm,lo) in hties:                                           # level tie between block B1 and B2 (full keys), pulls them together
        a_,b_=(1,-1) if B1[0]=='N' else (-1,1); put(B1,c0,0,z1*I,-1 if B1[0]=='N' else 1,0); put(B2_,c0,0,z2*I,1 if B1[0]=='N' else -1,0); bd.append((lo,Tm)); c0+=1
    bd.append((0,None))
    for B,y,z,wh,w,s in F:
        i=3*ids[B]; y=Y(s,y); rhs[i+1]+=w; rhs[i+2]+=y*w; E[i,nv-1]+=-wh*SG; E[i+2,nv-1]+=z*wh*SG
    for B,y,z,q in H:
        s=B[0]; i=3*ids[B]; rhs[i]+=q*SG; rhs[i+2]-=z*I*q*SG                    # push: south for SG=1
    return E.tocsr(),rhs,np.array(G),bd,con
def solve(ah=0.,obj=None,**k):
    E,r,G,bd,con=build(**k); bd=bd[:-1]+[(ah,ah)]; o=np.zeros(E.shape[1]) if obj is None else obj(E.shape[1],con)
    q=linprog(o,A_ub=G,b_ub=np.zeros(len(G)),A_eq=E,b_eq=r,bounds=bd,method='highs'); return q,con
def cap(**k):
    E,r,G,bd,con=build(**k); o=np.zeros(E.shape[1]); o[-1]=-1; q=linprog(o,A_ub=G,b_ub=np.zeros(len(G)),A_eq=E,b_eq=r,bounds=bd,method='highs'); return round(-q.fun,3) if q.status==0 else None
def gsf(ah=0.,**k):
    lo,hi=0.,1.
    if solve(ah,**k)[0].status!=0: return 0.
    for _ in range(9):
        m=(lo+hi)/2
        if solve(ah,shrink=m,**k)[0].status==0: hi=m
        else: lo=m
    return round(1/hi,2)
WING = dict(trib=10, dS=7.5, dN=7.5, win=.35); HALL = dict(trib=13, dS=15, dN=7.5, win=.6)


def need(a,mu,ah,amp,sg,keyed=(),rods=(),decto=8,cuts={},snow=(.8,.8),**kw):
    best=None
    for d in (4,6,8,I20):
        E,r,G,bd,con=build(**a,mu=mu,SG=sg,amp=amp,snow=snow,decto=d,keyed=keyed,rods=rods,cuts=cuts,**kw); bd=bd[:-1]+[(ah,ah)]
        ids={}; i=0                                                             # same block order as build()
        for s in 'SN':
            for x,rg in (('A',range(-2,11)),('R',range(NR)),('P',range(-2,18))):
                for k in rg: ids[s,x,k]=i; i+=1
        at=[(s,k) for s in 'SN' for k in range(9,20)]; H=np.zeros((E.shape[0],len(at)))
        for j,(s,k) in enumerate(at): _,y,z=area(St[k]); b=3*ids[s,'R',k]; H[b,j]=sg; H[b+2,j]=-(z+15)*I*sg     # against the push (push is -y for SG=1)
        E2=hstack([E,csr_matrix(H)]).tocsr(); n=E.shape[1]; o=np.r_[np.zeros(n),np.ones(len(at))]
        q=linprog(o,A_ub=np.hstack([G,np.zeros((len(G),len(at)))]),b_ub=np.zeros(len(G)),A_eq=E2,b_eq=r,bounds=bd+[(0,60)]*len(at),method='highs')
        if q.status==0 and (best is None or q.fun<best[0]): best=(round(q.fun),round(max(q.x[n:])),d)
    return best


def least_friction(**k):
    """The lowest friction at which the stone still has a safe line of force."""
    lo, hi = 0.0, 1.0
    for _ in range(8):
        m = (lo + hi) / 2
        if solve(0., mu=m, **k)[0].status == 0: hi = m
        else: lo = m
    return round(hi, 3)
