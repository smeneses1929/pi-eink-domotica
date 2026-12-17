import os, sys, time, socket, smbus
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from gpiozero import DigitalOutputDevice
from PIL import Image, ImageDraw, ImageFont
from waveshare_epd import epd2in13_V4
F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
big=ImageFont.truetype(F,30); small=ImageFont.truetype(F,14)
W,H=250,122; TOP=22; A=0x14; DURATION=1800
bus=smbus.SMBus(1)
rst=DigitalOutputDevice(22, initial_value=True); time.sleep(.1); rst.off(); time.sleep(.1); rst.on(); time.sleep(.2)
def rd(reg,n):
    bus.write_i2c_block_data(A, reg>>8, [reg&0xff]); return [bus.read_byte(A) for _ in range(n)]
def wr(reg,v): bus.write_i2c_block_data(A, reg>>8, [reg&0xff, v])
def ip():
    s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(('8.8.8.8',1)); return s.getsockname()[0]
    except OSError: return 'sin red'
    finally: s.close()
def frame(title, sel=None):
    im=Image.new('1',(W,H),255); d=ImageDraw.Draw(im)
    d.text((4,2), title, font=small, fill=0)
    for i in range(4):
        x0=(i%2)*125; y0=TOP+(i//2)*50; on=(sel==i+1)
        d.rectangle((x0+2,y0+1,x0+122,y0+47), outline=0, width=2, fill=0 if on else 255)
        d.text((x0+62,y0+24), str(i+1), font=big, fill=255 if on else 0, anchor='mm')
    return im
epd=epd2in13_V4.EPD(); epd.init(); epd.Clear(0xFF)
epd.displayPartBaseImage(epd.getbuffer(frame('Toca un numero')))
print('READY', flush=True)
end=time.time()+DURATION; n=0; last=0
try:
    while time.time()<end:
        try:
            st=rd(0x814E,1)[0]
            if st & 0x80:
                c=st & 0x0f
                if 1<=c<=5:
                    p=rd(0x814F,8); tx=p[1]|p[2]<<8; ty=p[3]|p[4]<<8
                    wr(0x814E,0)
                    if time.time()-last>0.8:
                        x=W-1-ty; y=tx
                        cell=1+(1 if x>=125 else 0)+(2 if y>=TOP+50 else 0)
                        n+=1; print(time.strftime('%H:%M:%S'),'touch',n,'raw',tx,ty,'screen',x,y,'cell',cell, flush=True)
                        epd.displayPartial(epd.getbuffer(frame(f'Tocaste el {cell}  (toque {n})', cell)))
                        last=time.time()
                else: wr(0x814E,0)
        except OSError as e: print('i2c',e, flush=True); time.sleep(.2)
        time.sleep(.02)
finally:
    epd.init(); im=Image.new('1',(W,H),255)
    ImageDraw.Draw(im).text((10,45), 'IP: '+ip(), font=ImageFont.truetype(F,22), fill=0)
    epd.display(epd.getbuffer(im)); epd.sleep(); print('END touches',n, flush=True)