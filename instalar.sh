#!/bin/bash
# Instala el panel en Raspberry Pi OS (Bookworm). Uso, desde la carpeta del repositorio:  bash instalar.sh
set -e
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; YO="$(id -un)"
[ "$YO" != root ] || { echo "Ejecutalo con tu usuario normal, sin sudo."; exit 1; }
sudo apt-get install -y python3-pil python3-numpy python3-smbus python3-gpiozero python3-spidev python3-lgpio fonts-quicksand fonts-dejavu-core console-setup-linux
sudo raspi-config nonint do_spi 0; sudo raspi-config nonint do_i2c 0
sudo usermod -aG gpio,spi,i2c "$YO"
cd "$REPO/panel/luces"
for n in config govee; do [ -f $n.json ] || { cp $n.example.json $n.json; echo "Creado panel/luces/$n.json: ponle tus datos."; }; chmod 600 $n.json; done
for s in panel-luces demo-pantalla; do
  sed "s#^User=pi#User=$YO#; s#/home/pi/pi-eink-domotica#$REPO#g" "$REPO/servicios/$s.service" | sudo tee /etc/systemd/system/$s.service >/dev/null
done
sudo systemctl daemon-reload; sudo systemctl enable panel-luces
echo; echo "Falta: 1) reiniciar, 2) llenar config.json y govee.json, 3) python3 panel/calibrar_touch.py, 4) sudo systemctl start panel-luces"
