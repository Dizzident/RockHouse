"""Take out every stone of the cross walls and gables: eight far-apart stones a run, and alone again wherever more than two others move.
  WH_OUT=DIR .venv/bin/python concepts/whole_house/every.py 0 1"""
import json,sys,time; sys.path.insert(0,__file__.rsplit("/",1)[0])
import numpy as np, sim
M,st=sim.settled(); f=M.cen/.3048; kd=M.kind.astype(str)
def go(i,n):
    i=np.atleast_1d(i)
    r=M.run(np.zeros((n,3)),dr=.005,settle=0,tail=0,state=st,drop=[int(q) for q in i],stop=False); d=np.linalg.norm(r["left"],axis=1); d[i]=0; return d
k,n=int(sys.argv[1]),int(sys.argv[2]); sw=kd=="sandstone_wall"; wall=np.select([sw&(abs(f[:,0]-c)<1.2) for c in (-1,37,75,113)],[0,1,2,3],-1); L=np.nonzero(wall>=0)[0]; print(len(L),"stones",flush=True)
# groups of up to 8: two in each wall, at least 16 ft apart
rng=np.random.default_rng(1); G=[]
for w in range(4):
    left=list(rng.permutation(np.nonzero(wall==w)[0])); g=[]
    while left:
        a=left.pop(); b=next((q for q in left if np.linalg.norm(f[q]-f[a])>16),None); g.append([a]) if b is None else (left.remove(b),g.append([a,b]))
    for j,x in enumerate(g):
        if j>=len(G): G.append([])
        G[j]+=x
O=open(sim.OUT/f"every_{k}.jsonl","w"); print(len(G),"runs",flush=True)
for g in G[k::n]:
    d=go(g,60); who=np.array(g)[np.argmin(np.linalg.norm(f[:,None]-f[g][None],axis=2),axis=1)]
    for i in g:
        s=int(((d>.02)&(who==i)).sum()); full=s>2; e=np.where(who==i,d,0)
        if full: e=go(i,400)
        q=e>.3; h_=e>.1; O.write(json.dumps(dict(code=str(M.code[i]),at=f[i].round(1).tolist(),moving=s,full=full,fell=int(q.sum()),down100=int(h_.sum()),t100=round(float(M.m0[h_].sum())/1000,1),top=round(float(f[h_][:,2].max()),1) if h_.any() else None))+"\n")
    O.flush()
