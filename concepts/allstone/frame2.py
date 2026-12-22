import re
s=open('concepts/allstone/frame.py').read()
s=s.replace("for y,w in loads:","for q_ in loads:\n        y,w=q_[:2]; hx=q_[2] if len(q_)>2 else 0").replace("f[2*j+3]-=w*r","f[2*j+3]-=w*r; f[2*j]+=hx*(1-r); f[2*j+2]+=hx*r")
s=s.replace("('one side 3 ahead',one)","('one side 3 ahead',one),('full crown courses 506 kN',full),('one half alone, no friction',alone)")
s=s.replace("Fy=.350e6;","tw=sum(w for _,w in half); full=[(y,w*253/tw) for y,w in both]; alone=[(y,w*202/tw,w*81/tw) for y,w in half]\nFy=.350e6;",1)
s=s.replace("solve([(y,1.5*w) for y,w in lo])","solve([tuple([q[0]]+[1.5*v for v in q[1:]]) for q in lo]); print('  sideways at the feet, kN',round(-R[2*b0]/1.5))")
exec(s)
