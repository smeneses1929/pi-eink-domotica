import os, sys, time, json, signal, socket, smbus
from statistics import mean, median
W,H=250,122; TOP=22; AQUI=os.path.dirname(os.path.abspath(__file__)); CFG=os.path.join(AQUI,'calibracion.json')
TARGETS=[(25,32),(225,32),(225,100),(25,100)]; NAMES=['arriba izq.','arriba der.','abajo der.','abajo izq.']
def fit1(r,s):
    mr,ms=mean(r),mean(s); v=sum((a-mr)**2 for a in r)
    if v<1: return None
    k=sum((a-mr)*(b-ms) for a,b in zip(r,s))/v; o=ms-k*mr
    return k,o,max(abs(k*a+o-b) for a,b in zip(r,s))
def solve(raws, tg):
    """Elige que eje crudo corresponde a cada eje de pantalla, con su sentido y escala."""
    best=None
    for ax,ay in ((0,1),(1,0)):
        fx=fit1([p[ax] for p in raws],[t[0] for t in tg]); fy=fit1([p[ay] for p in raws],[t[1] for t in tg])
        if fx and fy:
            e=max(fx[2],fy[2])
            if best is None or e<best['error']: best=dict(ax=ax,kx=fx[0],ox=fx[1],ay=ay,ky=fy[0],oy=fy[1],error=e)
    return best
def apply(c,p):
    x=c['kx']*p[c['ax']]+c['ox']; y=c['ky']*p[c['ay']]+c['oy']
    return min(W-1,max(0,round(x))), min(H-1,max(0,round(y)))
def cell(x,y): return 1+(x>=125)+2*(y>=TOP+50)
if '--selftest' in sys.argv:
    for nm,f in {'a':lambda x,y:(y,249-x),'b':lambda x,y:(121-y,x),'c':lambda x,y:(y,x),'d':lambda x,y:(121-y,249-x)}.items():
        c=solve([f(*t) for t in TARGETS],TARGETS)
        assert c['error']<1 and all(max(abs(a-b) for a,b in zip(apply(c,f(*q)),q))<=1 for q in [(60,45),(200,110)]), nm
    assert solve([(60,60),(62,61),(60,62),(61,60)],TARGETS)['error']>25
    print('selftest ok'); sys.exit()
sys.path.insert(0,os.path.join(AQUI,'lib'))
from gpiozero import DigitalOutputDevice
from PIL import Image, ImageDraw, ImageFont
from waveshare_epd import epd2in13_V4
F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; ft=lambda n: ImageFont.truetype(F,n)
signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
A=0x14; bus=smbus.SMBus(1); end=time.time()+3600
rst=DigitalOutputDevice(22, initial_value=True); time.sleep(.1); rst.off(); time.sleep(.1); rst.on(); time.sleep(.2)
def rd(reg,n): bus.write_i2c_block_data(A,reg>>8,[reg&255]); return [bus.read_byte(A) for _ in range(n)]
def poll():
    """None = sin novedad, [] = dedo levantado, (a,b) = toque"""
    try:
        st=rd(0x814E,1)[0]
        if not st&0x80: return None
        n=st&15; p=rd(0x814F,8) if 1<=n<=5 else None
        bus.write_i2c_block_data(A,0x81,[0x4E,0])
        return (p[1]|p[2]<<8, p[3]|p[4]<<8) if p else []
    except OSError: time.sleep(.1); return None
def tap():
    t=time.time()                                   # descarta toques hechos mientras la pantalla cambiaba
    while time.time()-t<0.4:
        if poll(): t=time.time()
        time.sleep(.01)
    s=[]; t0=None
    while time.time()<end:
        p=poll()
        if p: s.append(p); t0=t0 or time.time()
        if s and (p==[] or time.time()-t0>0.5): return median(a for a,_ in s), median(b for _,b in s)
        time.sleep(.01)
    sys.exit(0)
epd=epd2in13_V4.EPD()
def canvas(): im=Image.new('1',(W,H),255); return im,ImageDraw.Draw(im)
def full(im): epd.init(); epd.displayPartBaseImage(epd.getbuffer(im))
def part(im): epd.displayPartial(epd.getbuffer(im))
def target(i,msg):
    im,d=canvas(); x,y=TARGETS[i]
    d.ellipse((x-13,y-13,x+13,y+13),outline=0,width=2); d.ellipse((x-5,y-5,x+5,y+5),fill=0)
    d.text((125,60),msg,font=ft(16),fill=0,anchor='mm'); d.text((125,80),f'{i+1} de 4',font=ft(13),fill=0,anchor='mm'); return im
def boxes(title,sel=None,dot=None):
    im,d=canvas(); d.text((4,2),title,font=ft(14),fill=0)
    for i in range(4):
        x0=(i%2)*125; y0=TOP+(i//2)*50; on=sel==i+1
        d.rectangle((x0+2,y0+1,x0+122,y0+47),outline=0,width=2,fill=0 if on else 255)
        d.text((x0+62,y0+24),str(i+1),font=ft(30),fill=255 if on else 0,anchor='mm')
    if dot: x,y=dot; d.ellipse((x-5,y-5,x+5,y+5),fill=255,outline=0,width=2)
    return im
try:
    epd.init(); epd.Clear(0xFF); msg='Toca el punto'
    while True:
        raws=[]
        for i in range(4):
            (full if i==0 else part)(target(i,msg)); print('TARGET',i+1,NAMES[i],flush=True)
            raws.append(tap()); print('  raw',raws[-1],flush=True)
        c=solve(raws,TARGETS); print('FIT',c,flush=True)
        if c and c['error']<=25: break
        msg='Otra vez: toca el punto'
    json.dump(c,open(CFG,'w')); print('SAVED',flush=True)
    full(boxes('Listo! Toca un numero')); n=0
    while True:
        r=tap(); x,y=apply(c,r); k=cell(x,y); n+=1
        print(time.strftime('%H:%M:%S'),'test',n,'raw',r,'screen',x,y,'cell',k,flush=True)
        part(boxes(f'Tocaste el {k}  (toque {n})',k,(x,y)))
finally:
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try: s.connect(('8.8.8.8',1)); a=s.getsockname()[0]
    except OSError: a='sin red'
    im,d=canvas(); d.text((10,45),'IP: '+a,font=ft(22),fill=0)
    epd.init(); epd.display(epd.getbuffer(im)); epd.sleep(); print('END',flush=True)