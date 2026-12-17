"""Dibuja las imagenes del README con datos de muestra. En la Raspberry:  python3 docs/generar_imagenes.py"""
import os, sys
AQUI=os.path.dirname(os.path.abspath(__file__)); P=os.path.join(os.path.dirname(AQUI),'panel'); sys.path[:0]=[os.path.join(P,'luces'),os.path.join(P,'demo')]
import tema as V1, tema_crt as T, disenos as D
from PIL import Image
g=lambda t: Image.fromarray(T.four(t)*85); b=lambda t: T.bw(t).convert('L')
OK=[(n,True,t) for n,t in (('WiFi','192.168.x.x'),('Internet','conectado'),('Govee','3 de 3'),('Alexa','4 de 4'))]
I={'arranque':g(T.arranque(OK,'Todo listo',8)),'instrumentos':b(T.inicio(0,[1,1],[0,1],.6,.15)),'sala':b(T.sala([('Ana','Abejas',1,20,''),('Luis','Verde-azul',1,100,'')])),
 'luz':b(T.menu('Ana','',True,60,('Naranja',0),('Ninguno',None),())),'habitacion':b(T.habitacion(('Ba\u00f1o','',True,60,()),('Medio',2,False,''))),
 'reposo-debye':g(T.reposo('21:30','17.12.26',.6)),'reposo-osciloscopio':g(T.reposo_osciloscopio('21:30','jueves 17 dic','3 luces encendidas',.6)),
 'v1-inicio':b(V1.inicio('3 luces encendidas',2,1,1,.3)),'v1-luz':b(V1.menu('Ana','Abejas 20%',True,20,('Naranja',0),('Abejas',1),())),'boceto-minimal':D.bw(D.a_inicio()).convert('L'),'boceto-tramas':D.bw(D.b_inicio()).convert('L')}
for n,m in I.items(): m.resize((750,366),0).save(os.path.join(AQUI,n+'.png'),optimize=True)
print(len(I),'imagenes')
