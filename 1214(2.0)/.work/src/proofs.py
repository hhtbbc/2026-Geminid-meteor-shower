from relocate import *
TEST_P={**P,'meteor':.61,'mpow':1.12,'mcolor':.81}
def compare():
    for label,z,s in [('gem',-10,.485),('twin',0,.453),('close',0,.499),('east',19,.532),('far',-18,.615),('clear',-10,.612),('simple',-9.5,.474)]:
        stats=metadata(z,s)
        ids=[k for k,t in stats.items() if t['percentage']>95 and k not in ('0048','0316b')]
        try:produce(label,z,s,ids,n=49 if s<.55 else 65,params=TEST_P)
        except AssertionError as err: print('Dropped test',err)
if __name__=='__main__': compare()
def second():
    p={**P,'meteor':.70,'mpow':1.05,'mcolor':.70}
    for label,z,s in [('ray',0,.428),('fall',-18,.487),('high',-25,.47),('fade',-12.2,.566),('dark',-4,.443),('strong',0,.631),('shade',-22,.463),('pink',-2,.425)]:
        q,e,d=landscape(z,s)
        ids=[k for k,x in zip(EVENTS,e) if x.min()>8 and k!='0048']
        print('label',label,ids)
        try:produce(label,z,s,ids,n=55,params=p)
        except Exception as exc:print('FAIL',exc)
