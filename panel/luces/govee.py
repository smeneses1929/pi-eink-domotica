"""Bombillos Govee por su API en la nube. La clave esta en govee.json, que no se sube al repositorio."""
import json, os, sys, urllib.error, urllib.request, uuid
BASE='https://openapi.api.govee.com/router/api/v1'; HERE=os.path.dirname(os.path.abspath(__file__))
CFG=os.path.join(HERE,'govee.json'); LIST=os.path.join(HERE,'bombillos.json'); T='devices.capabilities.'
ORDER=['sala','cocina','ba\u00f1o','habitaci\u00f3n']
def req(key,path,body=None):
    r=urllib.request.Request(BASE+path,data=json.dumps(body).encode() if body else None,headers={'Govee-API-Key':key,'Content-Type':'application/json','User-Agent':'panel-luces'})
    with urllib.request.urlopen(r,timeout=10) as f: d=json.loads(f.read())
    if isinstance(d,dict) and d.get('code',200)!=200: raise RuntimeError('codigo %s'%d['code'])
    return d
def load():
    try:
        with open(CFG) as f: return json.load(f)
    except FileNotFoundError: return None
def lights(key):
    out=[]
    for d in req(key,'/user/devices').get('data',[]):
        caps={c.get('instance'):c for c in d.get('capabilities',[])}
        if 'powerSwitch' not in caps or 'brightness' not in caps: continue
        k={}
        if 'colorRgb' in caps: k['colorRgb']=True
        if 'colorTemperatureK' in caps:
            r=caps['colorTemperatureK'].get('parameters',{}).get('range',{}); k['colorTemperatureK']=[r.get('min',2700),r.get('max',6500)]
        out.append(dict(sku=d['sku'],device=d['device'],name=d.get('deviceName') or d['sku'],caps=k))
    return out
def lamps():
    """Hasta 4 bombillos, en orden fijo. Si no hay internet al arrancar, usa la ultima lista."""
    g=load()
    if not g: return []
    try:
        l=lights(g['key']); l.sort(key=lambda x: (next((i for i,o in enumerate(ORDER) if x['name'].strip().lower().startswith(o)),9),x['name']))
        with open(LIST,'w') as f: json.dump(l,f)
    except Exception as e:
        print('govee lista',type(e).__name__,getattr(e,'code',''),flush=True)
        try:
            with open(LIST) as f: l=json.load(f)
        except (OSError,ValueError): l=[]
    return l[:4]
def _body(lamp,**kw): return {'requestId':str(uuid.uuid4()),'payload':dict(sku=lamp['sku'],device=lamp['device'],**kw)}
def state(lamp):
    """(encendido, brillo, en_linea, color RGB, temperatura K; 0 si no esta en modo blanco)"""
    s={c.get('instance'):c.get('state',{}).get('value') for c in req(load()['key'],'/device/state',_body(lamp)).get('payload',{}).get('capabilities',[])}
    if s.get('powerSwitch') not in (0,1): raise RuntimeError('sin estado')
    return s['powerSwitch']==1, s.get('brightness') or 0, s.get('online') is not False, s.get('colorRgb') or 0, s.get('colorTemperatureK') or 0
def order(lamp,on,bri=None,color=None):
    """color = ('colorRgb',n) o ('colorTemperatureK',n)"""
    key=load()['key']; todo=[('on_off','powerSwitch',int(on))]
    if on and color: todo.append(('color_setting',)+tuple(color))
    if on and bri: todo.append(('range','brightness',bri))
    for t,n,v in todo: req(key,'/device/control',_body(lamp,capability={'type':T+t,'instance':n,'value':v}))
if __name__=='__main__':                       # usado por "Enviar clave Govee"; los datos llegan por stdin
    q=json.load(sys.stdin)
    try:
        ls=lights(q['key'])
        if 'device' in q:
            d=next(x for x in ls if x['device']==q['device'])
            with os.fdopen(os.open(CFG+'.tmp',os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600),'w') as f: json.dump(dict(d,key=q['key']),f)
            os.replace(CFG+'.tmp',CFG)
        print(json.dumps(dict(ok=True,lights=ls)))
    except urllib.error.HTTPError as e: print(json.dumps(dict(ok=False,why='clave' if e.code in (401,403) else 'http %d'%e.code)))
    except Exception as e: print(json.dumps(dict(ok=False,why=type(e).__name__)))