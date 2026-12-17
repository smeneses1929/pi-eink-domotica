"""Demostracion de disenos, grises y precision. No manda nada a las luces. Al terminar, el servicio vuelve a abrir el panel."""
import json, os, signal, sys, time
import numpy as np
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'luces')]
import disenos as D, panel
from PIL import Image
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'resultados.json'); R={'empezo':time.strftime('%F %T'),'vistas':[]}
def save():
    with open(OUT,'w') as f: json.dump(R,f)
class Fin(Exception): pass
class Dedo(panel.Touch):
    def run(self): pass                           # aqui se lee desde el programa, con todas las muestras del toque
    def tap(self,wait):
        """Espera un toque completo. Mantener 1,5 s = salir. Devuelve las muestras crudas."""
        end=time.time()+wait; n=[]; t0=last=0
        while True:
            p=self.poll(); now=time.time()
            if p:
                if not n: t0=now
                n.append(p); last=now
            if n and now-t0>1.5: raise Fin('mantuvo oprimido')
            if n and (p==[] or now-last>.3): return n
            if not n and now>end: raise Fin('sin uso')
            time.sleep(.01)
def gris(s,lv,t):
    """4 grises: limpia a blanco y luego oscurece cada tono durante un tiempo distinto (lv 0 negro .. 3 blanco)."""
    e=s.e; e.init(e.FULL_UPDATE)
    lut=[]
    for v in (0x54,0x50,0x40,0x00,0x00): lut+=[0x10,0x60,0x20,v,0,0,0]
    lut[28:35]=[0]*7
    lut+=[3,3,0,0,2, 9,9,0,0,2, 3,3,0,0,2, t[0],t[1],t[2],0,0]+[0]*15
    assert len(lut)==70
    e.send_command(0x32); e.send_data2(bytes(lut))
    plano=lambda m: s.buf(Image.fromarray(np.where(m,255,0).astype('uint8')))
    e.send_command(0x24); e.send_data2(plano(lv&1)); e.send_command(0x26); e.send_data2(plano(lv&2))
    e.TurnOnDisplay(); s.mode='full'; s.parts=0
def precision(s,d):
    c=d.c; pts=[(125,61),(25,18),(225,104),(225,18),(25,104),(80,40),(170,82),(170,40),(80,82)]; raw=[]; first=[]
    for i,p in enumerate(pts):
        m=D.bw(D.cruz(p,i+1,len(pts))); (s.full if i==0 else s.show)(m); n=d.tap(120); raw.append(np.median(n,0).tolist()); first.append(list(n[0]))
    P=np.array(pts,float); F=np.array(first,float); M=np.array(raw)
    now=np.c_[c['kx']*F[:,c['ax']]+c['ox'],c['ky']*F[:,c['ay']]+c['oy']]; e0=np.hypot(*(now-P).T)
    def loo(X):                                   # cada punto se juzga con un ajuste que no lo uso
        A=np.c_[X,np.ones(len(X))]; return np.array([np.hypot(*(A[k]@np.linalg.lstsq(np.delete(A,k,0),np.delete(P,k,0),rcond=None)[0]-P[k])) for k in range(len(P))])
    e1=loo(F); e2=loo(M)
    R['toque']=dict(puntos=pts,primero=first,mediana=raw,actual=e0.round(1).tolist(),desvio=(now-P).mean(0).round(1).tolist(),afin_primero=e1.round(1).tolist(),afin_mediana=e2.round(1).tolist()); save()
    s.full(D.bw(D.mensaje(('Precisión de tu toque',17),(f'Ahora: {e0.mean():.1f} puntos de error',14),(f'Afinando: {min(e1.mean(),e2.mean()):.1f}',14),('Toca para volver a las luces',12)))); d.tap(60)
def main():
    signal.signal(signal.SIGTERM,lambda *a: sys.exit(0)); s=panel.Screen(); d=Dedo(None)
    try:
        s.full(D.bw(D.mensaje(('Diseños nuevos',20),('Toca para ver el siguiente',13),('Deja el dedo 2 segundos para salir',12),('Son muestras: no mueven las luces',11)))); save()
        bw=[D.bw(f()) for f in (D.a_inicio,D.a_menu,D.b_inicio,D.b_menu,D.c_luz)]; luz,ini=D.four(D.c_luz()),D.four(D.b_inicio()); ban=[D.four(D.c_bandas(n)) for n in (1,2,3)]
        d.tap(900); T=((1,1,8),(2,2,8),(3,3,6))
        def titulo(a,b): s.full(D.bw(D.mensaje((a,22),(b,13)))); time.sleep(1.2)
        def ver(n,f,*a): f(*a); R['vistas'].append(n); save(); print('vista',n,flush=True); d.tap(300)
        titulo('Diseño A','Minimal: limpio y con curvas'); ver('A inicio',s.full,bw[0]); ver('A menu',s.full,bw[1])
        titulo('Diseño B','Tramas: grises con puntitos'); ver('B inicio',s.full,bw[2]); ver('B menu',s.full,bw[3]); ver('B reposo',s.full,bw[4])
        titulo('Grises de verdad','3 pruebas: ¿cuál se ve mejor?')
        for k in range(3): ver(f'gris {k+1}',gris,s,ban[k],T[k])
        ver('gris inicio',gris,s,ini,T[1]); ver('gris reposo',gris,s,luz,T[1])
        titulo('Precisión','Ahora toca 9 cruces pequeñas'); precision(s,d)
    except Fin as e: R['fin']=str(e); print('fin',e,flush=True)
    finally: save(); s.sleep()
if __name__=='__main__': main()
