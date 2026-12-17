"""Lee 'Clave Govee.txt', comprueba la clave en la Raspberry y elige el bombillo. Nunca muestra la clave."""
import json, os, re, subprocess, sys
TXT=sys.argv[1]
BLANK='Pega la clave de Govee justo despues del signo = y guarda (Ctrl+S).\r\n\r\nCLAVE=\r\n'
def stop(m): print('\n  NO SE GUARDO NADA.\n  '+m); sys.exit(1)
if not os.path.exists(TXT): stop('No encuentro el archivo "Clave Govee" junto a este programa.')
raw=open(TXT,'rb').read()
text=raw.decode('utf-16') if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else raw.decode('utf-8-sig','replace')
m=re.search(r'^[ \t]*CLAVE[ \t]*=\s*([A-Za-z0-9-]{16,100})\s*$',text,re.M|re.I)
if not m: stop('Falta la clave, o no se copio completa. Pegala despues de "CLAVE=" y guarda el archivo.')
key=m.group(1)
ssh=[os.path.join(os.environ['SystemRoot'],'System32','OpenSSH','ssh.exe'),'-i',os.environ['PI_KEY'],
     '-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=15',os.environ['PI_USER']+'@'+os.environ['PI_HOST'],'python3 ~/pi-eink-domotica/panel/luces/govee.py']
def ask(q):
    r=subprocess.run(ssh,input=json.dumps(q).encode(),capture_output=True)
    try: a=json.loads(r.stdout)
    except ValueError: stop('No pude hablar con la Raspberry. Revisa que este encendida y en el mismo WiFi.')
    if not a['ok']: stop('Govee no acepto la clave. Copiala otra vez completa.' if a['why']=='clave' else 'Govee no respondio bien ('+a['why']+'). Intenta en unos minutos.')
    return a['lights']
print('\n  Comprobando la clave con Govee...'); ls=ask({'key':key})
if not ls: stop('La clave sirve, pero no hay bombillos en tu cuenta de Govee.\n  Agrega el bombillo en la app Govee Home y vuelve a intentar.')
print('\n  Bombillos encontrados:')
for i,l in enumerate(ls,1): print(f'   {i}. {l["name"]} ({l["sku"]})')
n=1
if len(ls)>1:
    while True:
        a=input('\n  Escribe el numero del bombillo del bano y presiona Enter: ').strip()
        if a.isdigit() and 1<=int(a)<=len(ls): n=int(a); break
d=ls[n-1]; ask({'key':key,'device':d['device']})
open(TXT,'w',newline='').write(BLANK)
print(f'\n  LISTO. El panel ya puede manejar: {d["name"]}\n  Borre la clave del archivo de texto por seguridad.\n  En la pantalla, toca Bano y mira la luz.')