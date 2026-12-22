import yaml
K=yaml.safe_load(open('kit/costs.yaml')); C=K['stone_handling']; S=yaml.safe_load(open('kit/stones.yaml'))['stones']
sp=next(k for k in S if S[k]['class']=='sandstone'); gr=next(k for k in S if S[k]['class']=='granite')
for lab,i in (('low',0),('mid',None),('high',1)):
    g=lambda p:(p[0]+p[1])/2 if i is None else p[i]
    saw=lambda c:g(C['sawn_m2']['v'][c]); ps=lambda c:g(C['pass']['v'][c]); ft=lambda c:g(C['feature']['v'][c]); s=C['setting']; crew=g(s['crew_h']); hp=g(s['h_piece']); hh=g(s['h_hand']); ht=g(s['h_tonne'])
    raw=lambda k,v:v/g(S[k]['yield'])*g(S[k]['price'])+v*S[k]['gamma']/9.81*g(C['freight_t']['v'])
    L={'steel out':-51.9*g(K['steel_t']['v'])}
    L['extra stone +130 m3']=raw(sp,130)
    L['rib, jamb, verge: pieces and sawing']=(-80+130*4*.35)*saw('sandstone')+(-544+130-46)*hp*crew+300*ht*crew
    L['44 beam seats']=44*(5*ft('sandstone')+hp*crew)
    L['1,060 keys and 2,120 through grooves']=345*saw('sandstone')+2120*3*ps('sandstone')+raw(gr,9.6)+1060*(.36*saw('granite')+8*ps('granite'))+1060*hh*crew
    L['leaning strut slots']=543*2*ft('sandstone')+900*2*ps('granite')
    f=g([150e3,300e3]); t=sum(v for k,v in L.items() if k!='steel out')*(1+g(C['temporary']['v']))+L['steel out']+f; m={'low':1.28,'mid':1.43,'high':1.59}[lab]
    print(lab,{k:round(v/1e3) for k,v in L.items()},'frame',round(f/1e3),'| net direct k$',round(t/1e3),'with markups',round(t*m/1e3),'| steel alone',round(L['steel out']*m/1e3))
