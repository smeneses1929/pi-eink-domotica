# pi-eink-domotica

Un panel táctil de tinta electrónica para manejar las luces de la casa, con estética de equipo científico soviético: instrumentos de aguja por fuera, terminal CRT por dentro y una película de difracción de Debye-Scherrer cuando descansa.

Funciona en una Raspberry Pi Zero 2 W. Controla bombillos **Govee** por su API y cualquier otra luz que maneje **Alexa**, mediante rutinas. Alexa sigue funcionando por voz como siempre.

| Cara principal | Reposo |
|---|---|
| ![Dos medidores de aguja: Sala y Habitación](docs/instrumentos.png) | ![Anillos de difracción con la hora](docs/reposo-debye.png) |

| Sala | Una luz |
|---|---|
| ![Lista de luces con su brillo](docs/sala.png) | ![Encendido, brillo, color y ambiente](docs/luz.png) |

| Habitación | Arranque |
|---|---|
| ![Baño y luz de la habitación](docs/habitacion.png) | ![Revisión de WiFi, red, Govee y Alexa](docs/arranque.png) |

Las imágenes se generan con `docs/generar_imagenes.py` a partir de datos de muestra.

## Qué hace

- **Arranque:** revisa WiFi, internet, bombillos Govee y enlaces de Alexa, y marca cada uno con OK o ERR.
- **Cara principal:** cada aguja marca el brillo promedio de las luces encendidas. Los pilotos muestran cuáles están prendidas.
- **Cada luz:** encendido, barra de brillo que se toca o arrastra, color y ambiente (Lectura, Abejas, Gaming, Cálido).
- **Toques seguidos:** se juntan y solo se envía el resultado final.
- **Cambios desde afuera:** si cambias una luz por voz o desde la app, el panel lo ve en más o menos un minuto.
- **Reposo:** tras un minuto sin uso muestra la hora sobre el patrón de difracción. El primer toque solo lo despierta.
- **Extra opcional:** la Raspberry también puede servir archivos por WiFi y por cable USB (`archivos-en-red/`).

## Materiales

| Pieza | Notas | Enlace |
|---|---|---|
| Raspberry Pi Zero 2 W | Con pines GPIO soldados (versión **WH**) o con un header de 40 pines para soldar | [raspberrypi.com](https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/) |
| Waveshare 2.13" Touch e-Paper HAT | 250 × 122, táctil capacitivo; existe versión con carcasa | [waveshare.com](https://www.waveshare.com/2.13inch-touch-e-paper-hat.htm) · [con carcasa](https://www.waveshare.com/product/2.13inch-touch-e-paper-hat-with-case.htm) |
| Tarjeta microSD | 16 GB o más, con Raspberry Pi OS Bookworm de 64 bits | [raspberrypi.com](https://www.raspberrypi.com/products/sd-cards/) |
| Fuente de 5 V micro USB | La oficial de 12,5 W | [raspberrypi.com](https://www.raspberrypi.com/products/micro-usb-power-supply/) |
| Bombillos Govee | Compatibles con la API de Govee (aquí, H6013) | [govee.com](https://www.govee.com/) · [API](https://developer.govee.com/) |
| Opcional: luces de Alexa | Cualquier luz que Alexa controle, más rutinas con [Virtual Smart Home](https://www.virtualsmarthome.xyz/url_routine_trigger/) | — |
| Opcional: cable micro USB de datos | Para el modo de archivos por USB | — |

> **Versión de la pantalla.** La unidad usada en este proyecto responde como **V2**. Con el controlador V4 también dibuja, pero cada cambio tarda unos 3 s en lugar de 0,25 s. Si el refresco es lento, se puede probar otro controlador en la clase `Screen` de `panel/luces/panel.py`.

## Montaje

![Vista explotada: la pantalla encaja sobre los 40 pines de la Raspberry Pi Zero 2 WH](docs/montaje/montaje.svg)

![Conexiones: el panel habla con la API de Govee y con Alexa a través de Virtual Smart Home](docs/montaje/arquitectura.svg)

Los planos son dibujos esquemáticos, no a escala.

## Instalación

En la Raspberry:

```bash
git clone <la dirección de este repositorio> ~/pi-eink-domotica
cd ~/pi-eink-domotica
bash instalar.sh
sudo reboot
```

Después de reiniciar:

1. Crear `panel/luces/govee.json` y `panel/luces/config.json` a partir de sus versiones `example` (ver abajo).
2. Calibrar el táctil tocando los puntos que aparecen; al ver "Listo", salir con Ctrl+C:

   ```bash
   python3 ~/pi-eink-domotica/panel/calibrar_touch.py
   ```

3. Iniciar el panel:

   ```bash
   sudo systemctl start panel-luces
   ```

Desde ahí arranca solo cada vez que se enciende la Raspberry. Registro en vivo: `journalctl -u panel-luces -f`.

### Clave de Govee

1. En la app Govee Home: **Perfil → Ajustes → Solicitar clave API**. La clave llega por correo.
2. Copiar `panel/luces/govee.example.json` como `panel/luces/govee.json` y poner la clave en lugar del texto de ejemplo.

El panel reparte los bombillos por su nombre en la app: los que empiezan por "Baño" van a Habitación y los demás a Sala. "Sala Ana" aparece como "Ana". Muestra hasta 4.

Govee limita las consultas a unas 10.000 por día. El panel lee cada bombillo una vez por minuto, que con 4 bombillos son unas 5.760.

### Luces por Alexa

Para luces que no son Govee se usan cuatro enlaces, uno por nivel:

1. En [Virtual Smart Home](https://www.virtualsmarthome.xyz/url_routine_trigger/), crear cuatro disparadores (Off, Bajo, Medio y Alto) y vincular la cuenta de Alexa.
2. En la app de Alexa, crear cuatro rutinas: en "Cuando", el disparador (aparece como un timbre); en la acción, el brillo de la luz.
3. Copiar `panel/luces/config.example.json` como `panel/luces/config.json` y pegar el enlace **JSON** de cada disparador.

Estos enlaces funcionan como contraseñas: cualquiera que los tenga puede activar la rutina.

### Otras opciones de `config.json`

| Opción | Para qué sirve |
|---|---|
| `primero` | Nombre, en minúsculas, de la luz que sale primera en Sala |
| `gaming_morado` | Luces que usan morado en el ambiente Gaming; las demás usan naranja |
| `esperar_programa_ip` | `true` si otro programa llamado `mostrar_ip.py` usa la pantalla al encender |

## Cómo está hecho

```
toque ─► Touch (hilo, I2C) ─► cola ─► Panel ─► tema_crt ─► Screen (SPI)
                                       │
                                       ├─► Lamp ─► govee.py ─► API de Govee
                                       └─► Room ─► enlace ─► rutina de Alexa
```

- **Cambios rápidos:** el refresco parcial tarda unos 0,25 s. Al pasar de la cara blanca a la terminal negra se hacen dos pasadas para borrar sombras.
- **Cuatro grises reales:** el arranque y el reposo usan una tabla de ondas propia (`Screen.gris`), que tarda unos 2 s.
- **Reloj sin parpadeo:** `Screen.local` cambia solo los puntos de la hora y deja intactos los grises.
- **Patrón de Debye:** `tema_crt.debye` calcula las reflexiones de un cristal FCC sobre una película cilíndrica. Con más luz en la casa, los anillos salen más marcados.
- **Vigilancia:** systemd reinicia el panel si deja de responder durante 60 segundos.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `panel/luces/` | El panel: lógica, cliente de Govee y los dos temas |
| `panel/demo/` | Bocetos de diseño, prueba de grises y medición de puntería |
| `panel/lib/` | Controladores de Waveshare |
| `panel/*.py` | Calibración y prueba del táctil |
| `servicios/` | Servicios de systemd |
| `archivos-en-red/` | Carpeta compartida por WiFi y USB (opcional) |
| `windows/` | Ayudas de doble clic para enviar claves sin usar comandos |
| `docs/` | Imágenes y el programa que las genera |

Las ayudas de Windows leen los datos de conexión de `windows/conexion.bat` (copia de `conexion.example.bat`). Requieren Python y acceso por llave SSH a la Raspberry.

## Archivos en red (opcional)

No los instala `instalar.sh`; son archivos de referencia.

- **WiFi:** requiere `samba` y `samba-vfs-modules`. `smb.example.conf` se adapta con el usuario y la red local; la clave se crea con `sudo smbpasswd -a <usuario>`.
- **USB:** `usb.sh` hace que la Raspberry aparezca como tarjeta de red en el PC, en `\\10.55.0.1\Archivos`. Va en `/opt/usb-archivos/`, necesita `dnsmasq-base` y `nftables`, y la línea `dtoverlay=dwc2,dr_mode=peripheral` en `/boot/firmware/config.txt`. Pensado para Windows 11, macOS y Linux.

## Otros diseños

| Boceto Minimal | Boceto Tramas |
|---|---|
| ![Diseño claro con iconos](docs/boceto-minimal.png) | ![Diseño con sombras punteadas](docs/boceto-tramas.png) |

| v1, tema oscuro | Reposo con osciloscopio |
|---|---|
| ![Tarjetas oscuras con resplandor](docs/v1-inicio.png) | ![Pantalla de osciloscopio con la hora](docs/reposo-osciloscopio.png) |

## Privacidad

Las claves, los enlaces, la calibración y los datos de conexión van en archivos excluidos por `.gitignore`; el repositorio solo incluye las versiones `example`. Si una clave se sube por error, hay que revocarla y generar otra: borrarla del repositorio no basta, porque queda en el historial.

## Estado

- Probado en una Raspberry Pi Zero 2 W con Raspberry Pi OS Bookworm (64 bits) y tres bombillos Govee H6013.
- `instalar.sh` no se ha probado todavía sobre una instalación limpia.
- El modo de archivos por cable USB no se ha probado con hardware real.

## Créditos

Los controladores de `panel/lib/waveshare_epd/` son de Waveshare y conservan su licencia. Las letras Terminus, Quicksand y DejaVu se instalan con el sistema.

## Licencia

[MIT](LICENSE), salvo los controladores de `panel/lib/waveshare_epd/`, que conservan la licencia de Waveshare indicada en cada archivo.
