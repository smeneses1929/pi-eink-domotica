"""Lee 'Enlaces luz.txt', valida los enlaces y los guarda en la Raspberry. Nunca los muestra."""
import base64, json, os, re, subprocess, sys
from urllib.parse import urlsplit
TXT=sys.argv[1]; REMOTE=sys.argv[2] if len(sys.argv)>2 else '~/pi-eink-domotica/panel/luces/config.json'
NAMES={'OFF':('botones','Off'),'BAJO':('botones','Bajo'),'MEDIO':('botones','Medio'),'ALTO':('botones','Alto')}
BLANK=('Pega cada enlace JSON justo despues del signo = y guarda (Ctrl+S).\r\n\r\n'
       '--- LUZ DE LA HABITACION (deja vacios los que no cambian) ---\r\n\r\nOFF=\r\n\r\nBAJO=\r\n\r\nMEDIO=\r\n\r\nALTO=\r\n')
def stop(m): print('\n  NO SE ENVIO NADA.\n  '+m); sys.exit(1)
if TXT=='--plantilla': open(sys.argv[2],'w',newline='').write(BLANK); sys.exit()
if not os.path.exists(TXT): stop('No encuentro el archivo "Enlaces luz" junto a este programa.')
raw=open(TXT,'rb').read()
text=raw.decode('utf-16') if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else raw.decode('utf-8-sig','replace')
urls={}
for k in NAMES:
    m=re.search(rf'^[ \t]*{k}[ \t]*=\s*(https?://\S+)',text,re.M|re.I)
    if not m: continue
    u=m.group(1).strip('"<>'); p=urlsplit(u); h=(p.hostname or '').lower()
    if p.scheme!='https' or not (h=='virtualsmarthome.xyz' or h.endswith('.virtualsmarthome.xyz')) or not p.query:
        stop(f'El enlace de {k} no parece de Virtual Smart Home. Vuelve a copiarlo completo.')
    urls[k]=u
if not urls: stop('El archivo esta vacio. Pega los enlaces despues de cada "=" y guarda.')
remote=f"""import json,os,sys
P=os.path.expanduser({REMOTE!r})
new=json.load(sys.stdin); c=json.load(open(P))
for g,n,u in new:
    [b]=[b for b in c[g] if b['nombre']==n]; b['url']=u
every=[('botones',b['nombre'],b['url']) for b in c['botones']]
al=[u for _,_,u in every if u]
if len(al)!=len(set(al)): print('REPETIDO'); sys.exit()
with os.fdopen(os.open(P+'.tmp',os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),'w') as f: json.dump(c,f,indent=2,ensure_ascii=False)
os.replace(P+'.tmp',P)
print('GUARDADO '+json.dumps([[g,n] for g,n,u in every if not u]))"""
cmd='python3 -c "import base64;exec(base64.b64decode(\''+base64.b64encode(remote.encode()).decode()+'\'))"'
ssh=[os.path.join(os.environ['SystemRoot'],'System32','OpenSSH','ssh.exe'),'-i',os.environ['PI_KEY'],
     '-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=15',os.environ['PI_USER']+'@'+os.environ['PI_HOST'],cmd]
r=subprocess.run(ssh,input=json.dumps([[*NAMES[k],u] for k,u in urls.items()]).encode(),capture_output=True); out=r.stdout.decode(errors='replace')
if 'REPETIDO' in out: stop('Hay un enlace repetido. Cada boton necesita el suyo.')
if r.returncode or 'GUARDADO' not in out:
    stop('No pude guardar en la Raspberry. Revisa que este encendida y en el mismo WiFi.\n  Detalle: '+(r.stderr.decode(errors='replace').strip().splitlines() or ['?'])[-1])
open(TXT,'w',newline='').write(BLANK)
miss=[k for k,v in NAMES.items() if list(v) in json.loads(out.split('GUARDADO ',1)[1])]
print(f'\n  LISTO. Guarde {len(urls)} enlace(s) en la Raspberry: '+', '.join(urls)+'\n  Los borre del archivo de texto por seguridad.')
if miss: print('  Todavia faltan: '+', '.join(miss))