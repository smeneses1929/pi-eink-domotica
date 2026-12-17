"""Tema v2: cara blanca de instrumentos y, por dentro, terminal negra. Letra Terminus de consola (con cirilico)."""
import gzip, math, struct
from functools import lru_cache
import numpy as np
from PIL import Image, ImageFilter
from tema import Lienzo as Base, W, H, bw, four, halo, vgrad
D='/usr/share/consolefonts/Uni2-Terminus'
@lru_cache(None)
def psf(n):
    b=gzip.open(D+{12:'12x6',14:'Bold14',16:'Bold16',20:'Bold20x10',24:'Bold24x12',32:'Bold32x16'}[n]+'.psf.gz').read(); m={}
    if b[:2]==b'\x36\x04':
        k=512 if b[2]&1 else 256; w,h,cs,o=8,b[3],b[3],4; t=b[o+k*cs:]; g=0; seq=False
        for i in range(0,len(t)-1,2):
            c=t[i]|t[i+1]<<8
            if c==0xffff: g+=1; seq=False
            elif c==0xfffe: seq=True
            elif not seq: m.setdefault(chr(c),g)
    else:
        _,o,_,k,cs,h,w=struct.unpack('<7I',b[4:32])
        for g,e in enumerate(b[o+k*cs:].split(b'\xff')[:k]):
            for c in e.split(b'\xfe')[0].decode('utf8','ignore'): m.setdefault(c,g)
    a=np.unpackbits(np.frombuffer(b[o:o+k*cs],np.uint8).reshape(k,h,-1),axis=2)[:,:,:w]; return w,h,m,a
@lru_cache(800)
def letras(t,n,scale=1):
    w,h,m,a=psf(n); g=np.hstack([a[m.get(c,m['?'])] for c in t]) if t else np.zeros((h,1),np.uint8)
    return Image.fromarray(np.kron(g,np.ones((scale,scale),np.uint8))*255)
class Lienzo(Base):
    def term(s,x,y,t,n=14,tone=255,anchor='l',scale=1,edge=None):
        """Texto de consola; y = centro. edge = tono del borde que lo separa del fondo."""
        m=letras(t,n,scale); x=int(x-(0 if anchor=='l' else m.width/2 if anchor=='m' else m.width)); y=int(y-m.height/2)
        if edge is not None:
            b=Image.new('L',(m.width+2,m.height+2)); b.paste(m,(1,1)); b=b.filter(ImageFilter.MaxFilter(3)); s.t.paste(edge,(x-1,y-1),b)
        s.t.paste(tone,(x,y),m); return x+m.width
    def box(s,x,y,w,h,tone=255): s.t.paste(tone,(int(x),int(y),int(x+w),int(y+h)))
    def frame(s,x,y,w,h,lw=1,tone=0,fill=255): s.box(x,y,w,h,tone); s.box(x+lw,y+lw,w-2*lw,h-2*lw,fill)
    def barrido(s,x,y,w,h):
        """Lineas de barrido de tubo sobre un bloque blanco."""
        a=np.array(s.t); v=a[y:y+h,x:x+w]; v[2::3,::2]=0; s.t=Image.fromarray(a)

# ---------- cara: panel de instrumentos (fondo blanco) ----------
def remache(c,x,y): c.disc(x,y,3.2,0); c.disc(x,y,2.2,255); c.disc(x,y,.9,0)
def aguja(c,x,y,r,v,tone=0,w=2.2):
    a=math.radians(200+140*v); c.line([(x-7*math.cos(a),y-7*math.sin(a)),(x+r*math.cos(a),y+r*math.sin(a))],w,tone)
def escala(c,x,y,r,tone=0):
    c.arc(x,y,r,200,340,1.6,tone); c.arc(x,y,r-3.5,312,340,3.4,tone)          # arco y zona alta gruesa
    for k in range(15):
        a=math.radians(200+10*k); l=8 if k%7==0 else 4.5; c.line([(x+(r-.5)*math.cos(a),y+(r-.5)*math.sin(a)),(x+(r-l)*math.cos(a),y+(r-l)*math.sin(a))],2 if k%7==0 else 1.1,tone)
def instrumento(c,x,name,v,pilots):
    c.frame(x,21,115,96,2); c.frame(x+4,25,107,88,1); m=x+57; y=88
    c.term(m,31,'ЯРКОСТЬ %',12,0,'m'); escala(c,m,y,48)
    c.term(x+9,82,'0',12,0); c.term(x+107,82,'100',12,0,'r'); aguja(c,m,y,41,v)
    c.disc(m,y,6.5,0); c.disc(m,y,2.2,255); c.box(x+5,y+3,105,22,255); c.box(m-9,y+2,18,2,0)
    c.box(x+7,96,82,15,0); c.term(x+48,103.5,name,14,255,'m')
    for k,on in enumerate(pilots[:2]):                                            # un piloto por luz: lleno = encendida
        a=x+(100 if len(pilots)<2 else 95+k*9); c.disc(a,103.5,4,0); on or c.disc(a,103.5,2.6,255)
def inicio(n,psala,phab,gs,gh,red=True):
    c=Lienzo(255); c.frame(0,0,W,H,2); c.frame(4,4,W-8,H-8,1)
    for x in (10,239):
        for y in (12,): remache(c,x,y)
    c.term(125,12.5,'ИЗДЕЛИЕ №213 · CONTROL DE LUZ' if red else 'СБОЙ · SIN RED WIFI',12,0,'m')
    instrumento(c,8,'SALA',gs,psala); instrumento(c,127,'HABITACIÓN',gh,phab); return c.t

# ---------- adentro: terminal (fondo negro) ----------
X,PASO=54,13                                      # barra de brillo: 10 bloques de 10 %
def bar_value(x): return max(10,min(100,10*(int((x-X)//PASO)+1)))
def pantalla(path):
    c=Lienzo(0); c.rr(0,0,W,H,12,255); c.rr(1.6,1.6,W-3.2,H-3.2,10.5,0); e=c.term(10,12.5,'> '+path,14); c.box(e+3,7,7,11,255)
    c.term(240,12.5,'[X] ATRÁS',14,255,'r'); c.box(8,22,234,1,255); return c
def etiqueta(c,y,t,h=17):
    y=int(y-h/2); c.box(8,y,38,h,255); c.barrido(8,y,38,h); c.term(27,y+h/2+.5,t,14,0,'m',edge=255)
def bloques(c,y,b,on=True,h=13,x=X):
    y=int(y-h/2)
    for k in range(10):
        a=x+k*PASO
        if k*10<b:
            c.box(a,y,11,h,255)
            if not on: c.box(a+1,y+1,9,h-2,90)
        else: c.box(a,y,11,h,42)
def valor(c,y,t,hot,right='',h=20):
    f=0 if hot else 255
    if hot: c.box(50,int(y-h/2),192,h,255)
    c.term(X,y+.5,t,16,f); right and c.term(238,y+.5,right,14,f,'r')
def pwr(c,y,on,hot,nota=''):
    hot and c.box(50,int(y-10),192,20,255); f=0 if hot else 255
    for x,t,s in ((X,' ON ',on),(X+42,' OFF ',not on)):
        if s: c.box(x,int(y-8),len(t)*8,17,f); c.term(x,y+.5,t,16,255-f)
        else: c.term(x,y+.5,t.lower(),16,f)
    nota and c.term(238,y+.5,nota,12,f,'r')
def opcion(v,i): return f'<{v.upper():^10}>' if i is not None else f'<{v.upper() if v not in ("Ninguno","...") else "----":^10}>'
def menu(name,state,on,bri,color,mood,hot):
    c=pantalla('SALA/'+name.upper()); y=[35,59,83,107]
    for a,t in zip(y,('PWR','BRI','COL','AMB')): etiqueta(c,a,t)
    pwr(c,y[0],on,0 in hot,state); bloques(c,y[1],bri,on); c.term(240,y[1]+.5,f'{bri}%',16,255,'r')
    for a,(v,i),k in ((y[2],color,2),(y[3],mood,3)): valor(c,a,opcion(v,i),k in hot,f'{i+1}/4' if i is not None else '-/4')
    return c.t
def habitacion(bano,luz):
    c=pantalla('HABITACIÓN'); y=[40,73,105] if bano else [0,0,70]
    if bano:
        n,state,on,b,hot=bano; etiqueta(c,y[0],n.upper()[:4]); pwr(c,y[0],on,0 in hot,state); etiqueta(c,y[1],'BRI'); bloques(c,y[1],b,on,15); c.term(240,y[1]+.5,f'{b}%',16,255,'r')
        for a in (56,89): c.t.paste(255,(8,a,242,a+1),Image.fromarray(np.tile(np.array([[255,0,0,0]],np.uint8),(1,59))[:,:234]))
    v,i,hot,nota=luz; etiqueta(c,y[2],'LUZ'); valor(c,y[2],f'<{v.upper():^9}>',hot,nota)
    if not nota:
        for k in range(3): a=196+k*15; h=7+k*4; c.box(a,y[2]+8-h,12,h,(0 if hot else 255)) if i and k<i else c.frame(a,y[2]+8-h,12,h,1,0 if hot else 255,255 if hot else 0)
    return c.t
def sala(rows):
    """rows: [(nombre, estado, encendida, brillo, nota)]"""
    c=pantalla('SALA'); h=97/max(1,len(rows))
    for k,(n,t,on,b,nota) in enumerate(rows):
        y=24+k*h; tit=f'[{k+1}] {n.upper()}'; t=(nota or t).upper()
        if h<40: c.term(10,y+h/2,tit[:14],16); c.term(240,y+h/2,t,14,255,'r')
        else:
            c.term(10,y+14,tit,16); c.term(240,y+13,t,14,255,'r'); bloques(c,y+34,b,on,12,42); c.term(240,y+34.5,f'{b}%' if on else 'OFF',16,255,'r'); c.term(14,y+34,'└─',16)
        if k: c.t.paste(255,(8,int(y),242,int(y)+1),Image.fromarray(np.tile(np.array([[255,0,0,0]],np.uint8),(1,59))[:,:234]))
    return c.t

# ---------- grises: reposo y arranque ----------
def reposo_osciloscopio(hora,fecha,linea,v):
    """Osciloscopio: la onda crece con el brillo; linea plana = todo apagado. A la derecha, negro puro para cambiar la hora sin parpadeo."""
    c=Lienzo(0); x,y=60,61; c.disc(x,y,57,halo(x-25,y-30,110,230,60)); c.disc(x,y,50,0); c.disc(x,y,48,halo(x,y,50,130 if v else 80,20))
    for k in (-32,-16,0,16,32):
        r=math.sqrt(47**2-k*k); c.line([(x+k,y-r),(x+k,y+r)],1,0); c.line([(x-r,y+k),(x+r,y+k)],1,0)
    a=5+25*v if v else 0; p=[(x+t,y-a*math.sin(t/46*2*math.pi*1.5)*(1-(t/50)**2)**.5) for t in range(-46,47,2)]; c.line(p,5,0); c.line(p,2.4,255)
    for k in range(4): b=math.radians(45+90*k); remache(c,x+53.5*math.cos(b),y+53.5*math.sin(b))
    c.term(185,36,hora,24,255,'m',2); c.box(126,66,118,1,255); c.term(185,80,fecha.upper(),14 if len(fecha)<15 else 12,255,'m'); c.term(185,101,linea.upper(),12,255,'m'); return c.t
def arranque(rows,foot,lit):
    """Arranque de terminal; la aguja sube con cada comprobacion y al final se enciende la esfera."""
    v=lit>=8; c=Lienzo(0); x,y=52,66; c.disc(x,y,51,halo(x-22,y-28,100,235,60)); c.disc(x,y,44,0); v and c.disc(x,y,43,halo(x,y+4,48,190,20))
    if v: c.put('arc',(x,y+8,39,200,340,1.6),0,5)
    escala(c,x,y+8,39,255); c.term(x,y+26,'ПУСК',12,255,'m',edge=0 if v else None); v and aguja(c,x,y+8,33,1,0,5); aguja(c,x,y+8,33,lit/8,255); c.disc(x,y+8,5,255); c.disc(x,y+8,1.8,0)
    for k in range(4): b=math.radians(45+90*k); remache(c,x+47.6*math.cos(b),y+47.6*math.sin(b))
    c.term(112,11,'> ИЗДЕЛИЕ №213',14); c.box(112,21,132,1,255)
    for k,(n,ok,t) in enumerate(rows):
        yy=32+k*17; c.term(112,yy,n.upper() if n!='Internet' else 'RED',12); c.term(222,yy,(t if ok is not None else '......').upper(),12,255,'r')
        if ok is not None: c.box(226,yy-6,18,13,255 if ok else 0); c.term(235,yy+.5,'OK' if ok else 'ERR',12,0 if ok else 255,'m')
    e=c.term(112,108,foot.upper(),14); c.box(e+3,102,7,12,255); return c.t
@lru_cache(8)
def debye(v):
    """Pelicula de Debye-Scherrer de un polvo FCC, en camara cilindrica (360 grados a lo ancho).
    v 0..1 = brillo de la casa: con mas luz, mas exposicion; con todo apagado, anillos tenues y mas grano."""
    R=W/(2*math.pi); y,x=np.mgrid[0:H,0:W]; phi=(x+.5-W/2)/R; psi=np.arctan((y+.5-H/2)/R)
    tt=np.degrees(np.arccos(np.clip(np.cos(phi)*np.cos(psi),-1,1))); mult={}
    for h in range(9):
        for k in range(9):
            for l in range(9):
                if h+k+l and h%2==k%2==l%2: n=h*h+k*k+l*l; mult[n]=mult.get(n,0)+1
    I=np.zeros((H,W))
    for n,m in sorted(mult.items()):
        q=.32*math.sqrt(n)/2
        if q<1: I+=min(1,.25+m/12)*math.exp(-n/120)*np.exp(-((tt-2*math.degrees(math.asin(q)))/.8)**2)
    I=I/I.max()*(.55 if not v else .95+.5*v)+(.09 if not v else .045); g=np.random.default_rng(213).random((H,W))       # g = grano de la emulsion
    c=Lienzo(Image.fromarray((85*np.clip(np.floor(3*(1-np.clip(I,0,1))+g),0,3)).astype('uint8')))
    c.disc(W/2,H/2,7,0); c.disc(W/2,H/2,5.6,255)                              # salida del haz
    for a in (0,W): c.disc(a,H/2,9,0); c.disc(a,H/2,7.6,255)                  # entrada del haz, en los bordes de la pelicula
    c.box(0,0,W,6,255); c.box(0,H-6,W,6,255)
    for a in range(3,W,8): c.box(a,1,4,4,0); c.box(a,H-5,4,4,0)
    c.box(0,0,W,1,0); c.box(0,H-1,W,1,0); c.box(0,0,1,H,0); c.box(W-1,0,1,H,0); return c.t
def reposo(hora,fecha,v):
    """El patron queda en grises; las dos placas son negro y blanco puros para cambiar la hora sin parpadeo."""
    c=Lienzo(debye(v)); c.box(3,88,70,27,255); c.box(4,89,68,25,0); c.term(38,101.5,hora,24,255,'m')
    f='Cu Kα · '+fecha; w=len(f)*6+6; c.frame(W-4-w,100,w,15,1,0,255); c.term(W-4-w/2,108,f,12,0,'m'); return c.t
