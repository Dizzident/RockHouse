"""How many crane crews can really work at once? List scheduling of every piece: a piece waits for what it rests on; crews keep SEP ft apart."""
import bisect,sys,json,heapq,pickle,os
import numpy as np
R=str(__import__("pathlib").Path(__file__).resolve().parents[2]); S=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[R,R+"/concepts/transport"]; os.chdir(R); sys.dont_write_bytecode=True
C=S+"/d.pkl"
if not os.path.exists(C):
    import takeoff,yaml
    cfg=yaml.safe_load(open(R+"/concepts/transport/inputs.yaml")); bill=json.load(open(R+"/out/v2/bill.json")); rows,B,P,h=takeoff.stone_and_steel(cfg,bill); H=cfg["schedule"]["setting_h"]
    hr=[(r["hours"] if r["hours"] is not None else (H["hand_piece"][1] if r["t"]*1000<=H["hand_kg"] else H["piece"][1]+H["tonne"][1]*r["t"])) for r in rows]
    pickle.dump(dict(id=[r["piece"] for r in rows],kind=[r["kind"] for r in rows],stage=[r["part"] for r in rows],sname=[r["stage"] for r in rows],extra=[r["extra_h"]+(cfg["site"]["crane_lift_h"] if r["t"]*1.1>cfg["site"]["forklift_t"] else 0) for r in rows],h=hr,t=[r["t"] for r in rows],B=np.array(B)[[r["piece"] for r in rows]],key=[P[r["piece"]].key for r in rows]),open(C,"wb"))
D=pickle.load(open(C,"rb")); B=D["B"]; n=len(B); hr=np.array(D["h"]); ex=np.array(D["extra"]); st=np.array(D["stage"]); kd=np.array(D["kind"]); cx=(B[:,:3]+B[:,3:])/2
# rests on: boxes touch and the other one's middle is lower
tol=.12; pre=[set() for _ in range(n)]; o=np.argsort(B[:,0])
cell={}
for i in range(n):
    for a in range(int(B[i,0]//6),int(B[i,3]//6)+1):
        for b in range(int(B[i,1]//6),int(B[i,4]//6)+1): cell.setdefault((a,b),[]).append(i)
for L in cell.values():
    L=np.array(L); 
    for i in L:
        Q=B[L]; m=(Q[:,0]<B[i,3]-.02)&(Q[:,3]>B[i,0]+.02)&(Q[:,1]<B[i,4]-.02)&(Q[:,4]>B[i,1]+.02)&(Q[:,5]>=B[i,2]-tol)&(Q[:,5]<=B[i,2]+.6*(B[i,5]-B[i,2]))&(cx[L,2]<cx[i,2]-.05)
        pre[i]|=set(L[m].tolist())
ring=[i for i in range(n) if kd[i]=="sandstone_rib" and D["key"][i][0]==9]; ribs={}
for i in ring: ribs.setdefault(D["key"][i][1],[]).append(i)
rk=sorted(ribs,key=lambda r:min(ribs[r]))
low=np.where(st<=2)[0]
def deps(frames):
    p=[set(x) for x in pre]
    for f in range(frames):
        seq=rk if frames==1 else (sorted(ribs,key=lambda r:cx[ribs[r][0],0])[:4] if f==0 else sorted(ribs,key=lambda r:-cx[ribs[r][0],0])[:4])
        for a,b in zip(seq,seq[1:]):
            for i in ribs[b]: p[i]|=set(ribs[a])
    for r in rk:                         # the frame stands on the attic floor: walls, piers and steel within 20 ft done first
        q=low[abs(cx[low,0]-cx[ribs[r][0],0])<20]
        for i in ribs[r]: p[i]|=set(q.tolist())
    return p
def run(k,frames=1,sep=20.,move=.25):
    p=deps(frames); need=np.array([len(x) for x in p]); suc=[[] for _ in range(n)]
    for i in range(n):
        for j in p[i]: suc[j].append(i)
    ready=np.where(need==0)[0].tolist(); T=[(0.,c) for c in range(k)]; pos=[None]*k; busy=[None]*k; idle=0.; end=0.; ndone=0; ends={}; fin=[]
    waiting=[]; t=0.
    heapq.heapify(T)
    while ndone<n:
        t=T[0][0]; free=[]
        while T and T[0][0]<=t+1e-9:
            _,c=heapq.heappop(T)
            if busy[c] is not None:
                i=busy[c]; busy[c]=None; ndone+=1; ends[D["sname"][i]]=t
                for j in suc[i]:
                    need[j]-=1
                    if need[j]==0: bisect.insort(ready,j)
            free.append(c)
        if ndone==n: break
        for c in sorted(free):
            r=np.array(ready[:2500],int)
            for e in range(k):
                if e!=c and busy[e] is not None and len(r): r=r[np.hypot(*(cx[r,:2]-cx[busy[e],:2]).T)>=sep]
            if len(r):
                r=r[r<=r[0]+1500]                                   # stay near the planned order
                s=r+(0 if pos[c] is None else 40.*np.hypot(*(cx[r,:2]-pos[c]).T)/10); i=int(r[np.argmin(s)]); d=hr[i]+ex[i]+(move if pos[c] is not None and np.hypot(*(cx[i,:2]-pos[c]))>30 else 0)
                ready.pop(bisect.bisect_left(ready,i)); busy[c]=i; pos[c]=cx[i,:2]; heapq.heappush(T,(t+d,c))
            else:
                nx=min([q[0] for q in T if busy[q[1]] is not None],default=None); 
                if nx is None: raise SystemExit(f"stuck at {ndone}")
                idle+=nx-t+1e-6; heapq.heappush(T,(nx+1e-6,c))
    return t,idle/(k*t),{a:round(b/6.8) for a,b in ends.items()}
print(n,"pieces",round(hr.sum()+ex.sum()),"crew h; pairs",sum(map(len,pre)))
from collections import defaultdict
W=defaultdict(float)
for s,h_,e in zip(D["sname"],hr,ex): W[s]+=h_+e
print(dict((k,round(v)) for k,v in W.items())); sm=np.array(D["t"])*1000<=25; print("hand pieces",sm.sum(),round(float(np.array(D["t"])[sm].sum()),1),"t")
import multiprocessing as mp
J=[tuple(int(v) for v in a.split(",")) for a in sys.argv[1:]]
for j in J: t,i,e=run(*j); print(j,"days",round(t/6.8),"idle %.0f%%"%(100*i),e,flush=True)
