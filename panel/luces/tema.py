"""Tema oscuro con tramas para la pantalla de 250x122. Solo dibuja: no sabe nada de luces ni de redes.
Los tonos (0 negro .. 255 blanco) se convierten al final en puntos (bw) o en 4 grises reales (four)."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W,H,S=250,122,4
Q='/usr/share/fonts/truetype/quicksand/Quicksand-Bold.ttf'
B4=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]); B8=np.block([[4*B4,4*B4+2],[4*B4+3,4*B4+1]])
BAYER=np.tile((B8+.5)*4,(H//8+1,W//8+1))[:H,:W]
def bw(t): return Image.fromarray(np.where(np.asarray(t)>BAYER,255,0).astype('uint8')).convert('1')
def four(t):
    a=np.asarray(t).astype(float)/85; f=np.floor(a); return np.clip(f+((a-f)*255>BAYER),0,3).astype('uint8')
@lru_cache(64)
def font(n): return ImageFont.truetype(Q,int(n*S))
def width(t,n): return font(n).getlength(t)/S
@lru_cache(64)
def halo(cx,cy,r,inner,outer=0):
    y,x=np.mgrid[0:H,0:W]; d=np.clip(np.hypot(x-cx,y-cy)/r,0,1); return Image.fromarray((inner+(outer-inner)*d**.8).astype('uint8'))
@lru_cache(16)
def vgrad(a,b): return Image.fromarray(np.repeat(np.linspace(a,b,H)[:,None],W,1).astype('uint8'))
@lru_cache(16)
def hgrad(a,b,x0,x1): return Image.fromarray(np.repeat(np.interp(np.arange(W),[x0,x1],[a,b])[None,:],H,0).astype('uint8'))
@lru_cache(3000)
def mask(kind,a,wide=0):
    """Mascara de bordes suaves pasada a 1 bit, recortada; se guarda para no redibujarla en cada toque."""
    m=Image.new('L',(W*S,H*S)); d=ImageDraw.Draw(m); th=128
    if kind=='rr': x,y,w,h,r=a; d.rounded_rectangle((x*S,y*S,(x+w)*S-1,(y+h)*S-1),r*S,fill=255)
    elif kind=='disc': x,y,r=a; d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=255)
    elif kind=='arc': x,y,r,p,q,w=a; d.arc(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),p,q,fill=255,width=int(w*S))
    elif kind=='line':
        w,pts=a; p=[(x*S,y*S) for x,y in pts]; d.line(p,fill=255,width=int(w*S),joint='curve')
        for x,y in p: d.ellipse((x-w*S/2,y-w*S/2,x+w*S/2,y+w*S/2),fill=255)
    elif kind=='text': x,y,t,n,an=a; d.text((x*S,y*S),t,font=font(n),fill=255,anchor=an); th=105
    m=m.resize((W,H),Image.Resampling.BOX).point(lambda v: 255 if v>=th else 0)
    if wide: m=m.filter(ImageFilter.MaxFilter(wide))
    b=m.getbbox() or (0,0,1,1); return m.crop(b),b
class Lienzo:
    def __init__(s,bg=0): s.t=Image.new('L',(W,H),bg) if isinstance(bg,int) else bg.copy()
    def put(s,kind,a,tone,wide=0):
        m,b=mask(kind,a,wide)
        s.t.paste(tone if isinstance(tone,int) else tone.crop(b),b,m)
    def rr(s,x,y,w,h,r,tone=255): s.put('rr',(x,y,w,h,r),tone)
    def disc(s,x,y,r,tone=255): s.put('disc',(x,y,r),tone)
    def arc(s,x,y,r,a,b,w=2,tone=255): s.put('arc',(x,y,r,a,b,w),tone)
    def line(s,pts,w=2,tone=255): s.put('line',(w,tuple(pts)),tone)
    def card(s,x,y,w,h,r,fill=0,lw=1.6): s.rr(x,y,w,h,r,255); s.rr(x+lw,y+lw,w-2*lw,h-2*lw,r-lw,fill)
    def text(s,x,y,t,n,tone=255,anchor='mm',maxw=None,edge=True):
        while maxw and n>9 and width(t,n)>maxw: n-=1
        a=(x,y,t,n,anchor); edge and s.put('text',a,0 if tone else 255,5); s.put('text',a,tone)
@lru_cache(64)
def _icon(name,x,y,on):
    c=Lienzo(); globals()['i_'+name](c,x,y,on); m=c.t.point(lambda v: 255 if v>127 else 0); return m,m.filter(ImageFilter.MaxFilter(5))
def icon(c,name,x,y,on=True):
    """Icono claro con borde negro, para que se lea encima de cualquier trama."""
    m,e=_icon(name,x,y,on); c.t.paste(0,(0,0),e); c.t.paste(255,(0,0),m)
def i_bulb(c,x,y,on,r=11):
    c.disc(x,y,r); c.rr(x-r*.5,y+r*.6,r,r*.75,1)
    if not on: c.disc(x,y,r-1.7,0)
    c.rr(x-r*.5,y+r*1.5,r,1.8,.9); c.rr(x-r*.32,y+r*1.5+3,r*.64,1.8,.9)
def i_sofa(c,x,y,on):
    c.rr(x-15,y-11,30,17,6); c.rr(x-21,y-3,9,15,4); c.rr(x+12,y-3,9,15,4); c.rr(x-14,y+3,28,9,2)
    c.line([(x,y-8),(x,y+1)],1.4,0); c.line([(x-12,y+3),(x+12,y+3)],1.4,0); c.rr(x-17,y+12,3,3,1); c.rr(x+14,y+12,3,3,1)
def i_bed(c,x,y,on):
    c.rr(x-21,y-11,4,26,2); c.rr(x-18,y+1,39,9,3); c.rr(x+18,y+4,3.5,11,1.5); c.rr(x-15,y-7,12,7,3); c.rr(x-1,y-5,21,8,4); c.line([(x-15,y+1.2),(x+19,y+1.2)],1.4,0)
def i_tub(c,x,y,on):
    c.rr(x-15,y,30,12,6); c.rr(x-17,y-2,34,4,2); c.rr(x-10,y+11,3,4,1); c.rr(x+7,y+11,3,4,1); c.line([(x-12,y-1),(x-12,y-9)],2.2); c.arc(x-8,y-9,5,180,320,2.2)
    c.disc(x+1,y-7,1.6); c.disc(x+7,y-10,2.2)
def wifi(c,x,y): c.disc(x,y,1.4); c.arc(x,y,5.5,225,315,1.7); c.arc(x,y,9.5,225,315,1.7)
def check(c,x,y): c.line([(x-4,y),(x-1,y+3.5),(x+5,y-4)],2.2)
def cross(c,x,y): c.line([(x-4,y-4),(x+4,y+4)],2.2); c.line([(x+4,y-4),(x-4,y+4)],2.2)
def back(c,x,y): c.line([(x+3,y-6),(x-3,y),(x+3,y+6)],2.4)
def dots(c,x,y,n,i,fg=255,gap=10):
    for k in range(n): a=x+(k-(n-1)/2)*gap; c.disc(a,y,5,255-fg); c.disc(a,y,3.8,fg); k==i or c.disc(a,y,2.4,255-fg)
def bar(c,x,y,w,h,v,on=True):
    """Barra de brillo: degradado hasta el nivel y perilla."""
    c.rr(x-1.5,y-1.5,w+3,h+3,h/2+1.5,0); c.card(x,y,w,h,h/2); e=x+h/2+(w-h)*v
    if on: c.rr(x+3,y+3,e-x+h/2-6,h-6,(h-6)/2,hgrad(50,255,x,max(x+30,int(e))))
    c.disc(e,y+h/2,h/2+3,0); c.disc(e,y+h/2,h/2+1.2,255); on or c.disc(e,y+h/2,h/2-1,0)
def toggle(c,x,y,on):
    c.rr(x-1.5,y-1.5,35,20,10,0); c.rr(x,y,32,17,8.5)
    if not on: c.rr(x+1.7,y+1.7,28.6,13.6,6.8,0)
    c.disc(x+(23.5 if on else 8.5),y+8.5,5.8,0 if on else 255)
def fondo(): return Lienzo(vgrad(10,120))
def glow(x,y,v,reach=62):
    """Resplandor de una luz con brillo v (0 apagada .. 1)."""
    return 0 if not v else halo(x,y,int(24+reach*math.sqrt(v)),int(150+105*v))
def header(c,title,right='',arrow=True,w=250):
    c.rr(-9,-9,268,30,0,0); c.line([(0,21.5),(250,21.5)],1)
    if arrow: back(c,12,10.5)
    c.text(24 if arrow else 9,10.5,title,16,anchor='lm',edge=False); x=24+width(title,16)+8
    if right: c.text(w-8,10.5,right,12,anchor='rm',maxw=w-8-x,edge=False)
def rays(c,x,y,r0,r1,n,tone=255):
    for k in range(n): a=math.radians(150+k*240/7); c.line([(x+r0*math.cos(a),y+r0*math.sin(a)),(x+r1*math.cos(a),y+r1*math.sin(a))],2,tone)

BARS={'menu':(14,34,176,18),'bano':(12,96,102,15)}             # x,y,ancho,alto
def bar_value(kind,x):
    bx,_,w,h=BARS[kind]; return max(10,min(100,10*round(10*(x-bx-h/2)/(w-h))))
def inicio(salas,nsala,nhab,gs,gh,red=True):
    c=fondo(); header(c,salas,arrow=False); red and wifi(c,236,15)
    for x,ic,t,n,g in ((4,'sofa','Sala',nsala,gs),(127,'bed','Habitación',nhab,gh)):
        c.card(x,26,119,93,14,glow(x+59,52,g)); icon(c,ic,x+59,52); c.text(x+59,83,t,19); c.text(x+59,103,'Apagado' if not n else '1 encendida' if n==1 else f'{n} encendidas',12)
    return c.t
def sala(cards):
    """cards: [(nombre, estado, brillo 0..1, nota, pendiente)]"""
    c=fondo(); header(c,'Sala','Elige una luz'); w=(246-4*(len(cards)-1))//max(1,len(cards))-1
    for k,(n,t,v,note,hot) in enumerate(cards):
        x=4+k*(w+4); m=x+w//2; c.card(x,26,w,93,14,glow(m,50,v)); icon(c,'bulb',m,47,v>0); c.text(m,81,n,17,maxw=w-10); c.text(m,102,note or t,13,maxw=w-10)
    return c.t
def habitacion(bano,luz):
    c=fondo(); header(c,'Habitación','')
    for x,ic,card in ((4,'tub',bano),(127,'bulb',luz)):
        if not card: continue
        n,t,v,note,hot,pos=card; c.card(x,26,119,93,14,glow(x+28,55,v,50)); icon(c,ic,x+28,55 if ic=='tub' else 51,v>0); c.text(x+80,47,n,17,maxw=64); c.text(x+80,67,note or t,13,maxw=66)
        if ic=='tub': bx,by,bw_,bh=BARS['bano']; bar(c,bx,by,bw_,bh,pos,v>0)
        else:
            for i in range(4): a=x+11+i*25; c.rr(a-1.5,94.5,25,18,8,0); c.card(a,96,22,15,7.5,0); (i==pos) and c.rr(a+3,99,16,9,4.5,(255 if i else 130))
    return c.t
def menu(name,state,on,bri,color,mood,hot):
    """color y mood: (nombre, posicion o None)"""
    c=fondo(); header(c,name,state,w=206); toggle(c,211,2,on)
    c.card(4,25,242,35,12,0); bar(c,*BARS['menu'],bri/100,on); c.text(218,43,f'{bri}%',15,edge=False)
    for x,t,(v,i),k in ((4,'Color',color,2),(127,'Ambiente',mood,3)):
        h=k in hot; f=0 if h else 255; c.card(x,64,119,55,12,255 if h else halo(x+119,120,95,170 if on else 60)); c.text(x+59,74,t,11,f); c.text(x+59,91,v,18,f,maxw=106); dots(c,x+59,109,4,i,f)
    return c.t
def reposo(hora,fecha,linea,v):
    """Se dibuja con 4 grises. El lado derecho es negro puro para poder cambiar la hora sin repintar los grises."""
    c=Lienzo(halo(58,56,66,255 if v else 110)); x,y=58,48
    c.disc(x,y,23,0); c.rr(x-12,y+12,24,20,3,0)
    c.disc(x,y,20,255); c.disc(x,y,17.6,halo(x-6,y-6,30,255,150) if v else halo(x-6,y-6,26,90,0)); c.rr(x-9,y+18,18,4,2); c.rr(x-9,y+24,18,3,1.5); c.rr(x-6,y+29,12,3,1.5)
    if v: rays(c,x,y,29,36,8,0)
    c.rr(124,0,140,122,0,0); c.text(185,42,hora,40,edge=False); c.text(185,73,fecha,14,maxw=118,edge=False); c.text(185,95,linea,13,maxw=118,edge=False); return c.t
def arranque(rows,foot,lit):
    """Inicio: el bombillo se va encendiendo con cada comprobacion. lit = 0..8 rayos."""
    v=lit>=8; x,y=50,50; c=Lienzo(halo(x,y,58,255 if v else 130)); c.disc(x,y,23,0); c.rr(x-12,y+12,24,20,3,0)
    c.disc(x,y,20,255); c.disc(x,y,17.6,halo(x-6,y-6,30,255,150) if v else halo(x-6,y-6,26,110,0)); c.rr(x-9,y+18,18,4,2); c.rr(x-9,y+24,18,3,1.5); c.rr(x-6,y+29,12,3,1.5)
    rays(c,x,y,29,37,lit,0 if v else 255)
    c.rr(108,0,150,122,0,0)
    for k,(n,ok,t) in enumerate(rows):
        yy=17+k*22
        if ok is None: c.disc(117,yy,2)
        else: (check if ok else cross)(c,117,yy)
        c.text(128,yy,n,14,anchor='lm',edge=False); c.text(246,yy,t,11,anchor='rm',maxw=62,edge=False)
    c.text(178,108,foot,14,maxw=134,edge=False); return c.t
