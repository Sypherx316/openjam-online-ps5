# OpenJam Online para PS5: guía de instalación

[English](INSTALL.md) | **Español**

Esta guía va desde tu archivo del juego hasta jugar en la PS5, paso a paso. Lo que está en *cursiva* es lo que
debes ver después de un paso.

**Debes tener tu propia copia o respaldo del juego.** Es un solo archivo de unos 892 MB (Windows muestra unos
850 MB), sin extensión, que se llama:

```
B3B890C25C6BBFA71CF19CEC1A037410A2265FEC58
```

**No puedes copiar ese archivo a la PS5 y jugarlo como un disco.** El juego de Xbox Live Arcade es un solo archivo
empaquetado. Primero hay que desempaquetarlo en carpetas y archivos en una PC con Windows.

No se incluyen archivos del juego ni mods.

## Lo que necesitas antes de empezar

| Necesitas | Notas |
|---|---|
| Una PS5 que ya ejecute homebrew | Con ShadowMountPlus y PS5 Web File Manager funcionando. Esta guía no explica cómo hacer el jailbreak. Solo se ha probado el firmware 11.60. |
| Una PC con Windows 10 u 11 | En la misma red de casa, con unos 15 GB libres. |
| Tu archivo del juego | El que se nombra arriba. |
| `NbaJam-online-Ps5.zip` | La app de PS5. Está en la carpeta `release` de este repositorio. |
| Python 3 con Pillow | Solo para la forma automática del paso 3 (botones de PlayStation y equipos de Legends). |

En 4K el juego usa más de 4,5 GB de la memoria de la consola. Si un arranque en 4K no dura un minuto, el siguiente
baja un paso de resolución.

## Paso 1: desempaquetar el juego en la PC

1. Abre tu navegador y entra en https://github.com/Sypherx316/OpenJam-Online.
   *Ves la página del proyecto.*
2. Pulsa **Releases**, a la derecha.
3. En **Assets**, descarga `OpenJam-Online-2.0-win64.zip` (no el de `source` ni el de `linux`).
4. Haz clic derecho en el ZIP, elige **Extraer todo** y selecciona `C:\Games`.
   *Aparece la carpeta `C:\Games\OpenJam-Online-2.0-win64`.*
5. Cambia el nombre de esa carpeta a `NBA JAM`.
   *Dentro de `C:\Games\NBA JAM` ves `NBA JAM Mod Manager Online.exe`.*
6. Copia tu archivo del juego junto a `NBA JAM Mod Manager Online.exe`.
7. Haz doble clic en `NBA JAM Mod Manager Online.exe`. Si Windows dice que protegió tu PC, pulsa
   **Más información** y luego **Ejecutar de todas formas**.
   *La ventana se abre y encuentra tu juego.*
8. Pulsa **Unpack it** (**Desempaquetar** en Windows en español) y espera alrededor de un minuto.
   *La carpeta ya tiene una carpeta `data` y un archivo `default.xex`.*

### Mods (opcional)

1. Guarda tus archivos de mods `.pkg` en un mismo lugar. Algunos vienen en dos partes (`Part_1` y `Part_2`):
   mantén las dos juntas.
2. En el Mod Manager pulsa **Install a mod** y elige el archivo.
3. Repite con cada mod.
   *La carpeta ya tiene una carpeta `mods`.*

### Jugar online (opcional)

1. En el Mod Manager pulsa el aviso **PLAY ONLINE**.
   *Tu navegador abre la página de cuentas.*
2. Crea tu cuenta. Te llega un código por correo: escríbelo para confirmar.
3. Descarga `openjam_online.ini` y ponlo en `C:\Games\NBA JAM`.

El archivo se ve así:

```ini
server=DIRECCION.IP.DEL.SERVIDOR
port=36000
usuario=TuUsuario
clave=TuClaveDeJuego
```

Guarda tu clave de juego personal. **Nunca compartas ese archivo.** Cada jugador necesita su propia cuenta.

## Paso 2: preparar la app de PS5

1. Extrae `NbaJam-online-Ps5.zip`, por ejemplo en `C:\Games\NbaJam-PS5`.
   *Ves la carpeta `PPSA99101` (con `eboot.bin`, `sce_module` y `sce_sys`), `port-source.zip`, las guías y las
   licencias.*

## Paso 3: armar en la PC la carpeta COMPLETA de PS5

**Arma en la PC toda la carpeta `PPSA99101`, con todo dentro, antes de mandar nada a la PS5.** Elige una forma.

### Forma A: automática (recomendada)

Pone los botones de PlayStation y deja elegir tu equipo en el mod Legends.

1. Instala Python 3 desde https://www.python.org/downloads/. En el instalador marca **Add python.exe to PATH**.
2. Extrae `port-source.zip`.
   *Ves una carpeta `tools` con `prepare_ps5.py`.*
3. Abre esa carpeta `tools`, haz clic en la barra de direcciones, escribe `cmd` y pulsa Enter.
   *Se abre una ventana negra en esa carpeta.*
4. Escribe esto y pulsa Enter:

   ```
   py -m pip install pillow
   ```

5. Escribe esto, cambiando la primera ruta por donde extrajiste la app:

   ```
   py prepare_ps5.py "C:\Games\NbaJam-PS5\PPSA99101" "C:\Games\NBA JAM" "C:\Games\PS5-upload"
   ```

   Añade ` --no-mods` al final para dejar fuera los mods.
   *Copia los archivos y termina con `Ready: C:\Games\PS5-upload\PPSA99101`.*
6. Si juegas online, copia `openjam_online.ini` de `C:\Games\NBA JAM` a `C:\Games\PS5-upload\PPSA99101`.
   La herramienta nunca lo copia sola.

La carpeta de salida debe ser nueva y estar fuera de la carpeta del juego. Tu carpeta del juego no se modifica.

### Forma B: a mano

Los menús muestran botones de Xbox y la elección de equipo queda bloqueada en el mod Legends.

1. Abre `C:\Games\NBA JAM` y copia **dentro de `PPSA99101`**:
   - la carpeta `data`
   - la carpeta `metadata`
   - la carpeta `ui`, si tu carpeta del juego la tiene
   - el archivo `default.xex`
   - el archivo `options.viv`
   - el archivo `ArcadeInfo.xml`
2. Si tienes mods, copia también toda la carpeta `mods`.
3. Si juegas online, copia también `openjam_online.ini`.

### Revisa la carpeta

`PPSA99101` debe tener al menos: `eboot.bin`, `sce_module`, `sce_sys`, `data`, `default.xex` y `options.viv`.

| Qué lleva | Tamaño aproximado |
|---|---|
| Solo el juego base | 1 GB |
| Juego base y los 3 mods | 3,3 GB (Windows puede mostrar 3,1 GB) |

**Esta carpeta contiene tu juego y tu cuenta: no la compartas.**

## Paso 4: copiar la carpeta terminada a la PS5

Elige una opción. Las dos terminan igual: `/data/homebrew/PPSA99101` en la consola.

### Opción A: con una memoria USB

1. Si hace falta, formatea la memoria como **exFAT**. *Formatear borra todo lo que tenga.*
2. Copia toda la carpeta `PPSA99101` a la memoria.
3. Conéctala a la PS5 y abre **PS5 Web File Manager** en la consola.
4. Abre la memoria USB (normalmente `/mnt/usb0`).
5. Selecciona `PPSA99101` y elige **Copy**.
6. Entra en `/data/homebrew` y elige **Paste**.

### Opción B: por la red, sin USB

1. Deja PS5 Web File Manager funcionando en la consola.
2. En la PS5 mira la dirección IP: **Ajustes > Red > Estado de la conexión > Ver estado de la conexión**
   (por ejemplo `192.168.1.50`).
3. En el navegador de la PC escribe `http://`, la IP y `:8888`. Ejemplo: `http://192.168.1.50:8888`.
4. Entra en `/data/homebrew`, pulsa **Upload folder** y elige `PPSA99101`.
5. Deja la página abierta hasta que termine.
   *Con todos los mods tarda un rato.*

## Paso 5: jugar

1. Espera a que **OpenJam Online** aparezca en la pantalla de inicio de la PS5 y ábrelo.
2. Pulsa **Cuadrado** en el menú principal para el panel de amigos.
3. Pulsa **Triángulo** en el menú principal para la lista de mods (el juego se reinicia).
4. Para cerrar, usa la opción de salir del juego.

| Botón | Qué hace |
|---|---|
| Triángulo (menú principal) | Lista de mods |
| Cuadrado (menú principal) | Panel de amigos |
| R1 + Cuadrado | Panel de amigos, o contestar una invitación |
| R3 | Activar y silenciar el micrófono |
| Teclado en pantalla: Cruz, Cuadrado, Triángulo | Escribir, borrar, espacio |
| Teclado en pantalla: Options, Círculo | Enviar, volver |

### Jugar online con un amigo

1. Los dos necesitan su propia cuenta y el mismo mod, o ninguno.
2. Abre el panel de amigos, agrega a tu amigo por su nombre de usuario y envía la invitación.
3. Tu amigo pulsa R1 + Cuadrado y acepta.
4. Elijan equipos y jueguen.

### Sonido

Para 5.1, en los ajustes de sonido de la consola pon la salida hacia tu equipo de sonido o barra.

## Después

- **Añadir un mod:** cierra OpenJam Online en la PS5, instala el mod en la PC (paso 1) y repite los pasos 3 y 4
  con una carpeta de salida nueva.
- **Actualizar la app:** cierra OpenJam Online y copia solo el `eboot.bin` nuevo en `/data/homebrew/PPSA99101`.
  Tus partidas y ajustes se conservan.

## Si algo falla

| Problema | Qué hacer |
|---|---|
| `missing default.xex` o `data` | El juego no se desempaquetó o está en otra carpeta. Revisa el paso 1. |
| No reconoce `py` | Instala Python otra vez marcando **Add python.exe to PATH** y abre una ventana nueva. |
| `already exists: choose a new output folder` | Usa otro nombre de carpeta de salida. |
| La subida no conecta | Revisa la IP y que PS5 Web File Manager esté funcionando. |
| La subida se detiene en `eboot.bin` | Cierra OpenJam Online en la PS5 y vuelve a intentar. |
| Los menús muestran botones de Xbox | Arma la carpeta con la forma A. |
| Online dice usuario o clave incorrectos | Descarga otra vez `openjam_online.ini` y cópialo en `PPSA99101`. |
| La imagen se ve menos nítida que antes | Un arranque no duró un minuto. Pon `resolution_scale = 3` en `nbajam_video.toml`, junto a `eboot.bin`. |
| El juego falla en la consola | Guarda el archivo `/data/openjam/boot.log`. |
