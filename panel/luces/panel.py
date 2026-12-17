"""Panel tactil: 4 bombillos Govee (nube) y el de la habitacion por rutinas de Alexa (enlaces en config.json)."""
import json, os, queue, signal, socket, subprocess, sys, threading, time, urllib.parse, urllib.request
HERE=os.path.dirname(os.path.abspath(__file__)); BASE=os.path.dirname(HERE)
CFG=os.path.join(HERE,'config.json'); CAL=os.path.join(BASE,'calibracion.json')
W,H=250,122
SETTLE=.7                 # espera tras el ultimo toque en Habitacion antes de enviar solo el estado final
IDLE=60                   # sin uso: pantalla de reposo
CLEAN=15; CLEAN_QUIET=3   # tras tantos cambios rapidos, refresco completo en cuanto haya una pausa
sys.path.insert(0,os.path.join(BASE,'lib'))
import numpy as np
from PIL import Image
import govee, tema_crt as T

def alive():
    """Avisa a systemd que el panel sigue vivo; si deja de avisar 60 s, lo reinicia."""
    a=os.environ.get('NOTIFY_SOCKET')
    if a:
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as k: k.sendto(b'WATCHDOG=1','\0'+a[1:] if a[0]=='@' else a)
def config():
    with open(CFG) as f: return json.load(f)
def accepted(body):
    """False si el servicio responde 200 pero su JSON dice que fallo."""
    try: data=json.loads(body)
    except ValueError: return True
    def bad(k,v):
        if isinstance(v,dict): return any(bad(a,b) for a,b in v.items())
        if isinstance(v,list): return any(bad(k,b) for b in v)
        if isinstance(v,str): return v.strip().lower() in ('error','failure','failed','fail','false') or ('error' in k.lower() and v.strip().lower() not in ('','none','null','no'))
        return (v is False and k.lower() in ('success','ok')) or (v is True and 'error' in k.lower())
    return not bad('',data)
def scrub(text,url):
    """Quita del registro cualquier valor largo que venga en la URL."""
    for v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).values():
        for x in v:
            if len(x)>=6: text=text.replace(x,'***')
    return ' '.join(text.split())
def call(url):
    """Devuelve el texto de estado. Nunca registra la URL: puede llevar una clave."""
    if not url: return 'Sin enlace'
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'panel-luces'}),timeout=10) as r:
            body=r.read(4000).decode('utf-8','replace'); ok=200<=r.status<300 and accepted(body)
            print('respuesta',r.status,scrub(body,url)[:300],flush=True); return '\u2713' if ok else 'Error'
    except Exception as e:
        print('fallo',type(e).__name__,getattr(e,'code',''),flush=True); return 'Error'
STATE=os.path.join(HERE,'estado.json')
class Screen:
    """La pantalla es una 2.13 V2: con el controlador V4 cada cambio tardaba ~3 s por leer mal el patron de refresco."""
    def __init__(self):
        from waveshare_epd import epd2in13_V2, epdconfig
        self.io=epdconfig; self.e=epd2in13_V2.EPD(); self.e.reset=self.reset; self.e.ReadBusy=self.busy; self.mode=None; self.parts=0
    def reset(self):
        for v,ms in ((1,10),(0,5),(1,10)): self.io.digital_write(self.e.reset_pin,v); self.io.delay_ms(ms)
    def busy(self):
        end=time.time()+10
        while self.io.digital_read(self.e.busy_pin)==1:
            if time.time()>end: raise RuntimeError('pantalla ocupada demasiado tiempo')
            time.sleep(.005)
    @staticmethod
    def buf(im): return im.convert('1').transpose(Image.Transpose.TRANSPOSE).tobytes()
    def full(self,im):
        self.e.init(self.e.FULL_UPDATE); self.e.displayPartBaseImage(self.buf(im)); self.mode='full'; self.parts=0
    def quick(self,a,b):
        """Cambio rapido. a/b = datos de las dos memorias: (1,0) pinta blanco, (0,1) negro, iguales = no tocar ese punto."""
        if self.mode!='part':
            if self.mode is None: self.e.init(self.e.FULL_UPDATE)     # despertar: registros, sin refrescar
            self.e.init(self.e.PART_UPDATE); self.mode='part'
        self.e.send_command(0x24); self.e.send_data2(a); self.e.send_command(0x26); self.e.send_data2(b)
        self.e.TurnOnDisplayPart(); self.parts+=1
    def show(self,im):
        b=self.buf(im); self.quick(b,bytes(x^255 for x in b))
    def plane(self,m): return self.buf(Image.fromarray(np.where(m,255,0).astype('uint8')))
    def gris(self,lv):
        """4 grises reales (0 negro .. 3 blanco), ~2 s: limpia a blanco y oscurece cada tono un tiempo distinto."""
        e=self.e; e.init(e.FULL_UPDATE); lut=[]
        for v in (0x54,0x50,0x40,0): lut+=[0x10,0x60,0x20,v,0,0,0]
        lut+=[0]*7+[3,3,0,0,2, 9,9,0,0,2, 3,3,0,0,2, 3,3,6,0,0]+[0]*15
        e.send_command(0x32); e.send_data2(bytes(lut)); e.send_command(0x24); e.send_data2(self.plane(lv&1)); e.send_command(0x26); e.send_data2(self.plane(lv&2))
        e.TurnOnDisplay(); self.mode='full'; self.parts=0; self.lv=lv
    def local(self,lv):
        """Sobre una imagen con grises, cambia rapido solo los puntos distintos (deben ser blancos o negros)."""
        ch=lv!=self.lv
        if ch.any(): self.quick(self.plane(ch&(lv>1)),self.plane(ch&(lv<2))); self.lv=lv
    def sleep(self):
        if self.mode: self.e.send_command(0x10); self.e.send_data(0x03); time.sleep(.1); self.io.module_exit(); self.mode=None

class Touch:
    """Lee el tactil en un hilo propio y publica ('down',x,y), ('hold',) (repetido) y ('up',): no se pierden toques al dibujar."""
    A=0x14; HOLD=1.0; AGAIN=.9
    def __init__(self,events):
        import smbus
        from gpiozero import DigitalOutputDevice
        with open(CAL) as f: self.c=json.load(f)
        self.bus=smbus.SMBus(1); self.rst=DigitalOutputDevice(22,initial_value=True)
        for v in (1,0,1): self.rst.value=v; time.sleep(.15)
        self.ev=events; self.beat=time.time(); threading.Thread(target=self.run,daemon=True).start()
    def rd(self,reg,n):
        self.bus.write_i2c_block_data(self.A,reg>>8,[reg&255]); return [self.bus.read_byte(self.A) for _ in range(n)]
    def poll(self):
        """None = sin novedad, [] = dedo levantado, (a,b) = contacto"""
        try:
            st=self.rd(0x814E,1)[0]
            if not st&0x80: return None
            p=self.rd(0x814F,8) if 1<=st&15<=5 else None
            self.bus.write_i2c_block_data(self.A,0x81,[0x4E,0])
            return (p[1]|p[2]<<8,p[3]|p[4]<<8) if p else []
        except OSError: time.sleep(.2); return None
    def run(self):
        down=0; last=0; held=0; c=self.c; at=(0,0,0)
        while True:
            self.beat=now=time.time(); p=self.poll()
            if p:
                last=now
                x,y=c['kx']*p[c['ax']]+c['ox'],c['ky']*p[c['ay']]+c['oy']
                if not down: down=now; held=0; at=(x,y,now); self.ev.put(('down',x,y))
                elif abs(x-at[0])+abs(y-at[1])>=4 and now-at[2]>.1: at=(x,y,now); self.ev.put(('move',x,y))
            if down:
                if p==[] or now-last>.3: down=0; self.ev.put(('up',))
                elif now-down>self.HOLD+held*self.AGAIN: held+=1; self.ev.put(('hold',))
            time.sleep(.01 if down else .02)

POLL=60     # 4 bombillos cada 60 s = 5.760 lecturas al dia (limite aprox. 10.000)
def load_room():
    try:
        with open(STATE) as f: n=json.load(f).get('habitacion')
        return n if n in (0,1,2,3) else None
    except (OSError,ValueError,AttributeError): return None
def save_room(n):
    with open(STATE+'.tmp','w') as f: json.dump({'habitacion':n},f)
    os.replace(STATE+'.tmp',STATE)

class Cell:
    """Un espacio de la pantalla. Las ordenes son absolutas: si se acumulan, solo se envia la ultima."""
    def __init__(self,ev,i): self.ev=ev; self.i=i; self.press=False; self.seq=self.done=0; self.msg=''; self.jobs=queue.Queue(); threading.Thread(target=self.work,daemon=True).start()
    def work(self):
        while True:
            j=self.jobs.get()
            while not self.jobs.empty(): j=self.jobs.get()
            n,f=j
            try: st=f()
            except Exception as e: print('fallo',type(e).__name__,getattr(e,'code','') or (e if isinstance(e,RuntimeError) else ''),flush=True); st='Error'
            self.ev.put(('done',self.i,n,st))
    def send(self,f): self.seq+=1; self.msg='Enviando...'; self.jobs.put((self.seq,f))
    def waiting(self): return self.seq!=self.done
    def active(self): return self.press or self.waiting()
    due=None
    def tick(self,now): return False

COLORS=[('Naranja',0xFF7F00),('Rosa',0xFF3090),('Verde-azul',0x00FFB0),('Rojo',0xFF0000)]
def moods(name):
    """(nombre, color RGB, temperatura K, brillo): o color o temperatura."""
    return [('Lectura',0,5000,100),('Abejas',0xFF7F00,0,20),('Gaming',0x8000FF if name.lower() in config().get('gaming_morado',[]) else 0xFF7F00,0,100),('C\u00e1lido',0,2700,80)]
class Lamp(Cell):
    """Bombillo Govee: encender, brillo, color y ambiente. want=(encendido,brillo,rgb,kelvin).
    Los toques seguidos se juntan y se envia solo el resultado."""
    WAIT={0:.35,1:.6,2:1.0,3:1.0}                 # espera tras el ultimo toque de cada boton
    def __init__(self,ev,i,lamp):
        n=lamp['name'].strip(); self.lamp=lamp; self.sala=not n.lower().startswith('ba'); self.name=(n[4:].strip() or n) if n.lower().startswith('sala') else n
        self.moods=moods(self.name); self.real=self.want=self.sent=None; self.online=True; self.settled=0; self.todo={}; self.hot=set(); super().__init__(ev,i)
    def active(self): return self.due is not None or self.waiting()
    def index(self,k):
        """Posicion actual de Color (2) o Ambiente (3); None si el valor no es uno de los suyos."""
        if self.want is None: return None
        _,b,rgb,ct=self.want
        if k==2: return None if ct else next((i for i,(_,v) in enumerate(COLORS) if v==rgb),None)
        return next((i for i,(_,r,c,v) in enumerate(self.moods) if abs(c-ct)<=60 and (c or r==rgb) and abs(v-b)<=2),None)
    def tap(self,k,value=None):
        on,b,rgb,ct=self.want or (False,0,0,0); i=self.index(k) if k>1 else None; self.msg=''; self.hot.add(k)
        if k==0:
            on=not on
            if not on:                            # apagar anula lo que estuviera a medias
                _,b,rgb,ct=self.real or (on,b,rgb,ct); self.todo={}; self.hot={0}
        else:
            on=True
            if k==1: b=value; self.todo['bri']=b
            elif k==2: rgb=COLORS[0 if i is None else (i+1)%4][1]; ct=0; self.todo['color']=('colorRgb',rgb)
            else: _,r,ct,b=self.moods[0 if i is None else (i+1)%4]; rgb=r or rgb; self.todo.update(color=('colorTemperatureK',ct) if ct else ('colorRgb',r),bri=b)
        self.want=(on,b,rgb,ct); self.due=time.time()+self.WAIT[k]
    def tick(self,now):
        if self.due is None or now<self.due: return False
        self.due=None; w=self.sent=self.want; t=dict(self.todo); print(self.name,'ON' if w[0] else 'OFF',t or '',flush=True)
        self.send(lambda: govee.order(self.lamp,w[0],t.get('bri'),t.get('color')) or '\u2713'); return True
    def finish(self,n,st):
        if n!=self.seq: return
        self.done=n; self.settled=time.time(); ok=st=='\u2713'; self.msg='' if ok else 'Error'
        if ok: self.real=self.sent
        if self.due is None:                      # si ya hay otro toque en curso, lo pendiente sale con el
            self.todo={}; self.hot=set(); self.want=self.real
    def seen(self,on,b,online,rgb,ct,asked):
        """Estado leido de Govee; se ignora si se pidio antes de terminar una orden."""
        if self.active() or asked<self.settled+3: return False
        new=((on,b,rgb,ct),online); old=(self.real,self.online); self.real=self.want=new[0]; self.online=online
        if new!=old and self.msg=='Error': self.msg=''
        return new!=old
    def glow(self): return self.want[1]/100 if self.want and self.want[0] else 0
    def note(self): return 'Error' if self.msg=='Error' else '' if self.online else 'Sin se\u00f1al'
    def color(self): i=self.index(2); return ('...' if self.want is None else COLORS[i][0] if i is not None else 'Blanco' if self.want[3] else 'Otro'),i
    def mood(self): i=self.index(3); return (self.moods[i][0] if i is not None else 'Ninguno'),i
    def word(self):
        """Ambiente o, si no coincide con ninguno, el color."""
        if self.want is None: return '...'
        m,i=self.mood(); return 'Apagado' if not self.want[0] else m if i is not None else self.color()[0]

class Room(Cell):
    """Bombillo de la habitacion por rutinas de Alexa: cada toque avanza Off/Bajo/Medio/Alto."""
    name='Luz'; sala=False
    def __init__(self,ev,i): self.real=self.want=load_room(); super().__init__(ev,i)
    def down(self): self.want=((self.want or 0)+1)%4; self.due=time.time()+SETTLE; self.msg=''
    def hold(self): pass
    def up(self): pass
    def active(self): return self.due is not None or self.waiting()
    def tick(self,now):
        if self.due is None or now<self.due: return False
        self.due=None; n=self.want; b=config()['botones'][n]; print('habitacion',b['nombre'],flush=True); self.send(lambda: (n,call(b.get('url','')))); return True
    def finish(self,n,r):
        k,st=r if isinstance(r,tuple) else (None,r)
        if st=='\u2713': self.real=k; save_room(k)
        if n!=self.seq: return
        self.done=n; self.msg='' if st=='\u2713' else st
        if self.due is None: self.want=self.real
    def glow(self): return (0,.15,.5,1)[self.want or 0]
    def note(self): return 'Error' if self.msg=='Error' else 'Sin enlace' if self.msg=='Sin enlace' else ''
    def text(self): return '?' if self.want is None else config()['botones'][self.want]['nombre'] if self.want else 'Apagado'

def lit(c):
    """True/False si se sabe si esta encendido; None si no."""
    return None if c.want is None else c.want>0 if isinstance(c,Room) else c.want[0]
def split(cells):
    """(luces de Sala con la 'primero' de config.json al principio, bano o None, Luz)"""
    l=sorted((c for c in cells if c.sala),key=lambda c: (c.name.lower()!=config().get('primero',''),c.name)); return l,next((c for c in cells[:-1] if not c.sala),None),cells[-1]
def page(cells,name):
    """Zonas tactiles: [(destino, (x,y,ancho,alto))]; destino = pagina, Cell (Luz) o (Lamp, boton). Boton 1 = barra de brillo."""
    l,bano,luz=split(cells); top=24
    if name=='inicio': return [('sala',(0,0,125,H)),('habitacion',(125,0,125,H))]
    if name=='sala': h=(H-top)/max(1,len(l)); return [('inicio',(0,0,W,top))]+[('sala/'+c.name,(0,top+k*h,W,h)) for k,c in enumerate(l)]
    if name=='habitacion': return [('inicio',(0,0,W,top))]+([((bano,0),(0,top,W,32)),((bano,1),(0,56,W,33)),(luz,(0,89,W,33))] if bano else [(luz,(0,top,W,H-top))])
    c=next(c for c in l if 'sala/'+c.name==name)
    return [('sala',(0,0,W,top))]+[((c,k),(0,23+24*k,W,24+2*(k==3))) for k in range(4)]
def medida(q):
    """Lo que marca la aguja: brillo promedio de las luces encendidas."""
    g=[c.glow() for c in q if lit(c)]; return sum(g)/len(g) if g else 0
def draw(cells,name):
    l,bano,luz=split(cells); ha=[c for c in (bano,luz) if c]
    if name=='inicio': p=lambda q: [bool(lit(c)) for c in q]; return T.bw(T.inicio(0,p(l),p(ha),medida(l),medida(ha),bool(my_ip())))
    if name=='sala': return T.bw(T.sala([(c.name,c.word(),bool(lit(c)),(c.want or (0,0))[1],c.note()) for c in l]))
    state=lambda c: c.note() or ('Enviando' if c.waiting() else ''); v=lambda c: (c.want or (False,0))[:2]
    if name=='habitacion': return T.bw(T.habitacion(bano and (bano.name,state(bano),*v(bano),bano.hot),(luz.text(),luz.want or 0,luz.active(),luz.note())))
    c=next(c for c in l if 'sala/'+c.name==name); return T.bw(T.menu(c.name,state(c),*v(c),c.color(),c.mood(),c.hot))
def draw_rest(cells):
    """Reposo en 4 grises: (imagen, exposicion 0..4 segun el brillo de la casa)"""
    t=time.localtime(); n=sum(bool(lit(c)) for c in cells); v=min(4,1+int(4*medida(cells))) if n else 0
    return T.four(T.reposo(time.strftime('%H:%M',t),time.strftime('%d.%m.%y',t),v/4)),v
def my_ip():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as k:
        try: k.connect(('1.1.1.1',53)); return k.getsockname()[0]
        except OSError: return None
def online():
    for h in ('1.1.1.1','8.8.8.8'):
        try: socket.create_connection((h,443),4).close(); return True
        except OSError: pass
    return False
def boot(scr,ev):
    """Inicio animado: el bombillo suma rayos con cada comprobacion y al final se enciende. No mueve ninguna luz. Devuelve (bombillos, estados, espera)."""
    rows=[[n,None,'...'] for n in ('WiFi','Internet','Govee','Alexa')]; good=lambda: sum(bool(r[1]) for r in rows)
    scr.gris(T.four(T.arranque(rows,'Probando',0)))
    def done(i,ok,t): rows[i][1:]=[ok,t]; print('inicio',rows[i][0],'ok' if ok else 'FALLO',t,flush=True); alive(); scr.local(T.four(T.arranque(rows,'Probando',min(7,2*good()))))
    end=time.time()+25; a=my_ip()
    while not a and time.time()<end: alive(); time.sleep(1); a=my_ip()
    done(0,bool(a),a or 'sin red'); net=bool(a) and online(); done(1,net,'conectado' if net else 'no responde')
    l=govee.lamps(); st=[]
    for i,x in enumerate(l):
        alive(); t=time.time()
        try: st.append(('real',i,*govee.state(x),t))
        except Exception as e: print('govee estado',x['name'],type(e).__name__,getattr(e,'code',''),flush=True)
    on=sum(e[4] for e in st); done(2,bool(l) and on==len(l),f'{on} de {len(l)}' if l else 'ninguno')
    n=sum(bool(b.get('url')) for b in config()['botones'][:4]); done(3,n==4,f'{n} de 4')
    if good()==4: scr.gris(T.four(T.arranque(rows,'Todo listo',8)))
    else: scr.local(T.four(T.arranque(rows,'Revisa ERR',min(7,2*good()))))
    return l,st,time.time()+(3 if good()==4 else 10)

class Panel:
    def __init__(self,screen,events,lamps,states=()):
        self.s=screen; self.ev=events; self.cells=[Lamp(events,i,l) for i,l in enumerate(lamps)]; self.cells.append(Room(events,len(self.cells)))
        self.page='inicio'; self.drag=None; self.used=time.time(); self.next=[time.time()+POLL]*len(lamps) if states else [0]*len(lamps); self.last=None; self.rest=None; self.face=None
        for e in states: self.cells[e[1]].seen(*e[2:])
    def start(self,until=0):
        """Dibuja todo una vez en memoria (despues cada toque es inmediato), espera a que se lea el inicio y abre el selector."""
        for n in ['inicio','sala','habitacion']+['sala/'+c.name for c in split(self.cells)[0]]: draw(self.cells,n); alive()
        while time.time()<until:
            alive()
            try:
                if self.ev.get(timeout=.2)[0]=='down': break
            except queue.Empty: pass
        self.used=time.time(); self.paint(True)
    def paint(self,full=False):
        if self.page=='reposo': return self.paint_rest()
        im=draw(self.cells,self.page); b=im.tobytes()
        if full: self.s.full(im)
        elif b!=self.last:                        # si lo visible no cambio, no toca la pantalla
            self.s.show(im)
            if self.last is None or (self.page=='inicio')!=self.face: self.s.show(im); self.s.parts-=1
        self.last=b; self.face=self.page=='inicio'
    def paint_rest(self):
        """Grises solo al entrar, al cambiar si hay luces o cada 30 min; la hora se cambia sin parpadeo. Luego duerme la pantalla."""
        lv,on=draw_rest(self.cells); self.minute=time.localtime()[:5]
        if self.rest is None or self.rest[0]!=on or time.time()-self.rest[1]>1800: self.s.gris(lv); self.rest=(on,time.time())
        else: self.s.local(lv)
        self.last=None; self.s.sleep()
    def watch(self):
        """Hilo: lee el estado real de cada Govee cada POLL segundos, y poco despues de cada orden."""
        ids=[(c.lamp['device'],c.lamp['name']) for c in self.cells[:-1]]; relist=time.time()+(300 if ids else 60)
        while True:
            if time.time()>relist:                # si cambian los bombillos de la cuenta, el panel se reinicia con la lista nueva
                relist=time.time()+300; l=[(x['device'],x['name']) for x in govee.lamps()]
                if l and l!=ids: self.ev.put(('relist',))
            for i,c in enumerate(self.cells[:-1]):
                if time.time()<self.next[i]: continue
                t=time.time(); self.next[i]=t+POLL
                try: self.ev.put(('real',i,*govee.state(c.lamp),t))
                except Exception as e:
                    print('govee estado',c.name,type(e).__name__,getattr(e,'code',''),flush=True)
                    if getattr(e,'code',0)==429: self.next[i]=t+300
            time.sleep(.5)
    def busy(self): return any(c.active() for c in self.cells)
    def handle(self,e):
        """Devuelve True si hay que redibujar."""
        k=e[0]
        if k=='real': ch=self.cells[e[1]].seen(*e[2:]); self.used=time.time() if ch and self.page!='reposo' else self.used; return ch
        if k=='relist': print('cambio la lista de bombillos',flush=True); sys.exit(3)
        self.used=time.time()
        if k=='down':
            x,y=min(W-1,max(0,e[1])),min(H-1,max(0,e[2])); self.drag=None
            if self.page=='reposo': self.page='inicio'; self.rest=None; print('pagina inicio',flush=True); return True       # el primer toque solo despierta
            t=next((c for c,(a,b,w,h) in page(self.cells,self.page) if a<=x<a+w and b<=y<b+h),None)
            if isinstance(t,str): self.page=t; print('pagina',t,flush=True)
            elif isinstance(t,tuple) and t[1]==1: self.drag=t[0]; t[0].tap(1,T.bar_value(x))
            elif isinstance(t,tuple): t[0].tap(t[1])
            elif t: t.down()
        elif k=='move' and self.drag:
            v=T.bar_value(e[1])
            if v!=self.drag.want[1] or self.drag.due: self.drag.tap(1,v)
        elif k=='up': self.drag=None
        elif k=='done':
            self.cells[e[1]].finish(*e[2:]); print('estado',self.cells[e[1]].name,self.cells[e[1]].msg or 'ok',flush=True)
            if e[1]<len(self.next): self.next[e[1]]=time.time()+5
        return True
    def step(self,wait=10):
        """Atiende lo pendiente y, al final, dibuja una sola vez."""
        now=time.time(); dues=[c.due for c in self.cells if c.due]; rest=self.page=='reposo'
        if dues: wait=min(wait,max(0,min(dues)-now))
        elif rest: wait=min(wait,60.1-now%60)
        elif not self.busy(): wait=min(wait,max(.05,(CLEAN_QUIET if self.s.parts>=CLEAN else IDLE)-(now-self.used)))
        dirty=False
        try:
            dirty=self.handle(self.ev.get(timeout=wait))
            while True: dirty|=bool(self.handle(self.ev.get_nowait()))
        except queue.Empty: pass
        for c in self.cells: dirty|=c.tick(time.time())
        if dirty: self.paint(); return
        if self.page=='reposo':
            if time.localtime()[:5]!=self.minute: self.paint()
        elif not self.busy():
            quiet=time.time()-self.used
            if quiet>=IDLE: self.page='reposo'; self.rest=None; print('reposo',flush=True); self.paint()
            elif self.s.parts>=CLEAN and quiet>=CLEAN_QUIET: self.paint(True)

def wait_for_ip_program():
    """Al encender, deja que el programa original muestre la IP antes de usar la pantalla."""
    if not config().get('esperar_programa_ip'): return
    up=lambda: float(open('/proc/uptime').read().split()[0])
    run=lambda: subprocess.run(['pgrep','-f','python3 .*mostrar_ip.py'],stdout=subprocess.DEVNULL).returncode==0
    seen=False
    while up()<120:
        alive(); r=run()
        if seen and not r: time.sleep(10); return
        seen=seen or r; time.sleep(1)
    while run(): time.sleep(1)

def main():
    signal.signal(signal.SIGTERM,lambda *a: sys.exit(0))
    wait_for_ip_program(); ev=queue.Queue(); scr=Screen(); t=Touch(ev); l,st,until=boot(scr,ev); p=Panel(scr,ev,l,st); p.start(until)
    threading.Thread(target=p.watch,daemon=True).start(); print('LISTO',[c.name for c in p.cells],flush=True)
    try:
        while True:
            if time.time()-t.beat<15: alive()     # si el hilo tactil muere, systemd reinicia el panel
            p.step()
    finally: scr.sleep()
if __name__=='__main__': main()
