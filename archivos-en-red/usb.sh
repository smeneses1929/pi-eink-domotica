#!/bin/bash
# Red por el cable USB: un PC conectado al puerto de datos ve la Raspberry en 10.55.0.1 (solo la carpeta Archivos).
PATH=/usr/sbin:/usr/bin:/sbin:/bin; G=/sys/kernel/config/usb_gadget/archivos
stop(){
  nft delete table inet usbarchivos 2>/dev/null
  [ -d $G ] || return 0
  echo "" > $G/UDC 2>/dev/null; rm -f $G/os_desc/c.1 $G/configs/c.1/ncm.usb0
  rmdir $G/configs/c.1/strings/0x409 $G/configs/c.1 $G/functions/ncm.usb0 $G/strings/0x409 $G 2>/dev/null; true
}
[ "$1" = stop ] && { stop; exit 0; }
stop; set -e; modprobe libcomposite
for i in $(seq 20); do [ -n "$(ls /sys/class/udc)" ] && break; sleep .5; done
U=$(ls /sys/class/udc | head -1); [ -n "$U" ] || { echo "el puerto USB no esta en modo dispositivo"; exit 1; }
mkdir $G; cd $G
echo 0x1d6b > idVendor; echo 0x0104 > idProduct; echo 0x0200 > bcdUSB
echo 0xEF > bDeviceClass; echo 2 > bDeviceSubClass; echo 1 > bDeviceProtocol
mkdir strings/0x409; echo pizero-archivos > strings/0x409/serialnumber; echo Raspberry > strings/0x409/manufacturer; echo "Archivos Raspberry" > strings/0x409/product
mkdir -p configs/c.1/strings/0x409 functions/ncm.usb0; echo Archivos > configs/c.1/strings/0x409/configuration; echo 500 > configs/c.1/MaxPower
echo 02:55:00:00:00:01 > functions/ncm.usb0/dev_addr; echo 02:55:00:00:00:02 > functions/ncm.usb0/host_addr
echo 1 > os_desc/use; echo 0xcd > os_desc/b_vendor_code; echo MSFT100 > os_desc/qw_sign
[ -e functions/ncm.usb0/os_desc/interface.ncm/compatible_id ] && echo WINNCM > functions/ncm.usb0/os_desc/interface.ncm/compatible_id
ln -s functions/ncm.usb0 configs/c.1/; ln -s configs/c.1 os_desc/
# por el cable solo se llega a la carpeta: ni SSH, ni pantalla remota
nft -f - <<'N'
table inet usbarchivos {
  chain entrada { type filter hook input priority 0; policy accept; iifname "usb0" tcp dport 445 accept; iifname "usb0" udp dport { 67, 5353 } accept; iifname "usb0" meta l4proto { icmp, ipv6-icmp } accept; iifname "usb0" ct state established,related accept; iifname "usb0" drop; }
  chain paso { type filter hook forward priority 0; policy accept; iifname "usb0" drop; oifname "usb0" drop; }
}
N
echo $U > UDC
N=$(cat functions/ncm.usb0/ifname); [ "$N" = usb0 ] || { echo "nombre inesperado: $N"; exit 1; }
ip addr replace 10.55.0.1/24 dev usb0; ip link set usb0 up
# entrega direccion al PC, sin puerta de enlace ni DNS: no le quita su internet
exec dnsmasq --keep-in-foreground --conf-file=/dev/null --port=0 --interface=usb0 --bind-dynamic --dhcp-range=10.55.0.10,10.55.0.50,255.255.255.0,1h --dhcp-option=3 --dhcp-option=6 --dhcp-leasefile=/run/usb-archivos.leases --log-facility=-
