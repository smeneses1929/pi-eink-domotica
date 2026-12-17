"""Maquetas de diseno para la pantalla de 250x122 (datos de muestra, no mandan nada a las luces)."""
import math, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W,H,S=250,122,4
Q='/usr/share/fonts/truetype/quicksand/Quicksand-Bold.ttf'
def font(n): return ImageFont.truetype(Q,n*S)
B4=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]); B8=np.block([[4*B4,4*B4+2],[4*B4+3,4*B4+1]])
BAYER=np.tile((B8+.5)*4,(H//8+1,W//8+1))[:H,:W]
def bw(t,mode='bayer'):
    """Tonos -> blanco/negro. 0 y 255 no se tocan: texto y lineas quedan limpios."""
    if mode=='fs': return t.convert('1')
    a=np.asarray(t).astype(float); return Image.fromarray(np.where(a>BAYER,255,0).astype('uint8')).convert('1')
def four(t):
    """Tonos -> 4 niveles (0..3) con una trama suave entre niveles."""
    a=np.asarray(t).astype(float)/85; f=np.floor(a); return np.clip(f+((a-f)*255>BAYER),0,3).astype('uint8')
def vgrad(a,b): return Image.fromarray(np.repeat(np.linspace(a,b,H)[:,None],W,1).astype('uint8'))
def hgrad(a,b,x0,x1): return Image.fromarray(np.repeat(np.interp(np.arange(W),[x0,x1],[a,b])[None,:],H,0).astype('uint8'))
def halo(cx,cy,r,inner,outer):
    y,x=np.mgrid[0:H,0:W]; d=np.clip(np.hypot(x-cx,y-cy)/r,0,1); return Image.fromarray((inner+(outer-inner)*d**.8).astype('uint8'))
class Lienzo:
    def __init__(s,bg=255): s.t=Image.new('L',(W,H),255) if isinstance(bg,int) and bg==255 else bg.copy()
    def shape(s,fn,tone=0,th=128):
        m=Image.new('L',(W*S,H*S)); fn(ImageDraw.Draw(m)); m=m.resize((W,H),Image.Resampling.BOX).point(lambda v: 255 if v>=th else 0)
        s.t.paste(tone,(0,0,W,H),m) if isinstance(tone,int) else s.t.paste(tone,(0,0),m)
    def rr(s,x,y,w,h,r,tone=0): s.shape(lambda d: d.rounded_rectangle((x*S,y*S,(x+w)*S-1,(y+h)*S-1),r*S,fill=255),tone)
    def card(s,x,y,w,h,r,lw=1.5,fill=255):
        s.rr(x,y,w,h,r,0); s.rr(x+lw,y+lw,w-2*lw,h-2*lw,r-lw,fill)
    def disc(s,x,y,r,tone=0): s.shape(lambda d: d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=255),tone)
    def line(s,pts,w=2,tone=0):
        def f(d):
            p=[(x*S,y*S) for x,y in pts]; d.line(p,fill=255,width=int(w*S),joint='curve')
            for x,y in p: d.ellipse((x-w*S/2,y-w*S/2,x+w*S/2,y+w*S/2),fill=255)
        s.shape(f,tone)
    def arc(s,x,y,r,a,b,w=2,tone=0): s.shape(lambda d: d.arc(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),a,b,fill=255,width=int(w*S)),tone)
    def text(s,x,y,t,n,tone=0,anchor='mm'): s.shape(lambda d: d.text((x*S,y*S),t,font=font(n),fill=255,anchor=anchor),tone,105)
def width(t,n): return font(n).getlength(t)/S
def wifi(c,x,y,tone=0):
    c.disc(x,y,1.4,tone); c.arc(x,y,5.5,225,315,1.7,tone); c.arc(x,y,9.5,225,315,1.7,tone)
def bulb(c,x,y,r,on=True,tone=0,back=255):
    c.disc(x,y,r,tone); c.rr(x-r*.5,y+r*.6,r,r*.75,1,tone)
    if not on: c.disc(x,y,r-1.6,back)
    c.rr(x-r*.5,y+r*1.5,r,1.6,.8,tone); c.rr(x-r*.32,y+r*1.5+2.6,r*.64,1.6,.8,tone)
def rays(c,x,y,r0,r1,tone=0,arc=(150,390)):
    for a in range(arc[0],arc[1]+1,40): k=math.radians(a); c.line([(x+r0*math.cos(k),y+r0*math.sin(k)),(x+r1*math.cos(k),y+r1*math.sin(k))],1.7,tone)
def sofa(c,x,y,tone=0,back=255):
    c.rr(x-15,y-11,30,17,6,tone); c.rr(x-21,y-3,9,15,4,tone); c.rr(x+12,y-3,9,15,4,tone); c.rr(x-14,y+3,28,9,2,tone)
    c.line([(x,y-8),(x,y+1)],1.4,back); c.line([(x-12,y+3),(x+12,y+3)],1.4,back); c.rr(x-17,y+12,3,3,1,tone); c.rr(x+14,y+12,3,3,1,tone)
def bed(c,x,y,tone=0,back=255):
    c.rr(x-21,y-11,4,26,2,tone); c.rr(x-18,y+1,39,9,3,tone); c.rr(x+18,y+4,3.5,11,1.5,tone); c.rr(x-15,y-7,12,7,3,tone); c.rr(x-1,y-5,21,8,4,tone)
    c.line([(x-15,y+1.2),(x+19,y+1.2)],1.4,back)
def barra(c,tone=0,bg=None):
    c.text(8,10,time.strftime('%H:%M'),14,tone,'lm'); c.text(125,10,'3 luces encendidas',11,tone); wifi(c,236,15,tone)
def bar(c,x,y,w,h,v,fill=0):
    """Deslizador de brillo: capsula, relleno hasta v (0..1) y boton redondo."""
    c.card(x,y,w,h,h/2); e=x+h/2+(w-h)*v; c.rr(x+3,y+3,e-x+h/2-6,h-6,(h-6)/2,fill); c.disc(e,y+h/2,h/2+2,255); c.disc(e,y+h/2,h/2,0); c.disc(e,y+h/2,h/2-2.4,255)
def toggle(c,x,y,on=True):
    c.rr(x,y,30,16,8,0)
    if not on: c.rr(x+1.6,y+1.6,26.8,12.8,6.4,255)
    c.disc(x+(22 if on else 8),y+8,5.6,255 if on else 0)
def flecha(c,x,y,tone=0): c.line([(x+3,y-6),(x-3,y),(x+3,y+6)],2.4,tone)
def puntos(c,x,y,n,i):
    for k in range(n): c.disc(x+(k-(n-1)/2)*9,y,3,0); k==i or c.disc(x+(k-(n-1)/2)*9,y,1.7,255)

def a_inicio():
    c=Lienzo(); barra(c); c.line([(8,20),(242,20)],1)
    for x,ic,n,t,inv in ((5,sofa,'Sala','2 encendidas',True),(128,bed,'Habitación','1 encendida',False)):
        if inv: c.rr(x,26,117,92,14,0)
        else: c.card(x,26,117,92,14)
        f,b=(255,0) if inv else (0,255); ic(c,x+58,51,f,b); c.text(x+58,81,n,19,f); c.text(x+58,101,t,12,f)
    return c.t
def menu(c,shadow=False,fill=0,icon=None):
    flecha(c,12,13); c.text(24,12,'Ana',18,0,'lm'); c.text(146,13,'Abejas 20%',12); toggle(c,212,5)
    def card(*a):
        if shadow: c.rr(a[0]+3,a[1]+3,a[2],a[3],a[4],110)
        c.card(*a)
    card(5,27,237,32,11); bulb(c,20,40,5,False); bar(c,38,35,166,16,.2,fill); c.text(223,43,'20%',12)
    card(5,65,115,51,11); c.text(62,76,'Color',11)
    for k,t in enumerate((150,200,90,20)):
        x=25+k*25; c.disc(x,97,9,0); c.disc(x,97,7.6,255); c.disc(x,97,(5.6 if not shadow else 6.6) if k==0 else (3 if not shadow else 6.6),0 if not shadow else t)
        if k==0 and shadow: c.disc(x,97,11,0); c.disc(x,97,9.4,255); c.disc(x,97,7.6,t)
    card(127,65,115,51,11); c.text(184,76,'Ambiente',11); c.text(184,92,'Abejas',17); puntos(c,184,108,4,1)
    return c.t
def a_menu(): return menu(Lienzo())
def b_inicio():
    c=Lienzo(vgrad(120,235)); c.rr(0,0,250,20,0,0); barra(c,255)
    for x,ic,n,t,on in ((5,sofa,'Sala','2 encendidas',.9),(127,bed,'Habitación','1 encendida',.5)):
        c.rr(x+4,30,114,90,14,40); c.rr(x,26,114,90,14,0); c.rr(x+1.5,27.5,111,87,12.5,halo(x+57,48,64,255,int(255-110*on)))
        ic(c,x+57,50); c.rr(x+8,70,98,39,10,255); c.text(x+57,81,n,18); c.text(x+57,99,t,12)
    return c.t
def b_menu(): return menu(Lienzo(Image.fromarray(np.repeat(np.interp(np.arange(H),[24,H],[255,150])[:,None],W,1).astype('uint8'))),True,hgrad(230,20,38,90))
def c_luz():
    """Pantalla de reposo: el bombillo con su resplandor."""
    c=Lienzo(halo(62,52,120,255,0)); bulb(c,62,48,20); c.disc(62,48,17,halo(56,42,26,255,170)); rays(c,62,48,27,35)
    c.rr(128,14,114,94,16,255); c.text(185,42,time.strftime('%H:%M'),34); c.text(185,72,'Ana',15); c.text(185,90,'Abejas 20%',13); return c.t
def c_bandas(n):
    c=Lienzo()
    for k,(v,t) in enumerate(((0,'Negro'),(85,'Oscuro'),(170,'Claro'),(255,'Blanco'))):
        c.shape(lambda d,k=k: d.rectangle((k*62.5*S,22*S,(k+1)*62.5*S,122*S),fill=255),v); c.rr(k*62.5+5,98,52,18,8,255); c.text(k*62.5+31,107,t,12)
    c.text(125,10,f'Grises de verdad: prueba {n} de 3',14); return c.t
def mensaje(*l):
    c=Lienzo(); c.card(3,3,244,116,16); y=61-(len(l)-1)*11
    for k,(t,n) in enumerate(l): c.text(125,y+k*22,t,n)
    return c.t
def cruz(p,i,n):
    c=Lienzo(); x,y=p; c.line([(x-7,y),(x+7,y)],1); c.line([(x,y-7),(x,y+7)],1); ty=61 if abs(y-61)>25 else 95
    c.text(125,ty-9,'Toca el centro de la cruz',13); c.text(125,ty+9,f'{i} de {n}',12); return c.t
if __name__=='__main__':
    L=[bw(a_inicio()),bw(a_menu()),bw(b_inicio()),bw(b_menu()),bw(c_luz()),bw(b_inicio(),'fs')]
    G=[Image.fromarray(four(x())*85) for x in (c_luz,b_inicio,lambda: c_bandas(2))]+[bw(cruz((25,61),4,9))]
    L+=G; o=Image.new('L',(1040,((len(L)+1)//2)*264),128)
    for i,m in enumerate(L): o.paste(m.convert('L').resize((500,244),0),(i%2*520+10,i//2*264+10))
    o.save('/tmp/dis.png')
