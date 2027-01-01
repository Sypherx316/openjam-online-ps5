# OpenJam Online para PS5 (homebrew)

[English](README.md) | **Español**

**NBA JAM: On Fire Edition ejecutándose de forma nativa en una PS5 con jailbreak, con juego online.**

Un port de [OpenJam Online](https://github.com/Sypherx316/OpenJam-Online). No es un emulador: el código del juego se
recompila para la consola. Probado en una consola con firmware 11.60.

**No se incluyen archivos del juego ni mods.** Necesitas tu propia copia del juego.

- [Instalarlo](docs/INSTALL.es.md) (guía paso a paso)
- [Compilarlo](docs/BUILDING.md) (en inglés)

## Lo principal

- **4K** (3840x2160), dibujado a 3x.
- **Sonido envolvente 5.1.**
- **Chat de voz** con el micrófono del DualSense; R3 lo silencia.
- **Juego online** en SERVER OPENJAM: cuentas, amigos, invitaciones, salas y chat.
- **Mods de la comunidad**, que se eligen dentro del juego.
- **Botones de PlayStation** en pantalla.

## Lo que puedes hacer

"Confirmado" quiere decir que se ha visto funcionar en la consola. "Incluido" quiere decir que está en la
compilación, pero no se ha probado del todo en PS5.

### Imagen, sonido y controles

| Función | Estado |
|---|---|
| El juego arranca y va a velocidad normal | Confirmado |
| Imagen en 4K. Usa más de 4,5 GB de memoria; baja un paso si un arranque no dura un minuto | Confirmado |
| Sonido 5.1, con respaldo en estéreo | Confirmado en el registro de la consola; falta comprobarlo de oído |
| Control DualSense | Confirmado |
| Hasta cuatro controles en una consola, dos en online | Incluido |
| Botones de PlayStation en menús y paneles online (con `tools/prepare_ps5.py`) | Confirmado |
| Icono y fondo de la app | Confirmado |
| Salir desde el menú del juego, también estando online | Confirmado |

### Online

| Función | Estado |
|---|---|
| Entrar en SERVER OPENJAM | Confirmado |
| Chat de texto | Confirmado |
| Chat de voz con el micrófono del DualSense o auriculares | Micrófono confirmado; falta probarlo en partida |
| Teclado en pantalla para escribir con el control | Incluido |
| Lista de amigos, solicitudes e invitaciones a partidas | Incluido |
| Salas de hasta 8 jugadores, con opción privada (solo por invitación) | Incluido |
| Ver a qué juega cada uno (juego base o qué mod) | Incluido |
| Partida online completa, PS5 contra otro jugador | Incluido |
| Online Arena, Road Trip cooperativo (experimental) y tablas de clasificación | Incluido |
| Cambiar de usuario desde el panel de amigos, sin editar archivos | Incluido |
| Un aparato por cuenta: pregunta antes de tomar una sesión | Incluido |

### Mods, partidas y extras

| Función | Estado |
|---|---|
| Elegir mod en el menú principal; el juego se reinicia con él | Confirmado |
| Mods detectados en la carpeta `mods`, sin `mods.list` | Confirmado |
| Jugadores de los mods en la elección de equipos | Confirmado |
| Elegir equipo en el mod Legends (con `tools/prepare_ps5.py`) | Confirmado |
| Una partida guardada aparte para el juego base y para cada mod | Incluido |
| Progreso sincronizado con tu cuenta online | Incluido |
| Lista de logros desde el icono del trofeo del menú principal | Incluido |

## Controles

| Dónde | Botón | Qué hace |
|---|---|---|
| Menú principal | Triángulo | Abre la lista de mods |
| Menú principal | Cuadrado | Abre el panel de amigos |
| Online | R1 + Cuadrado | Abre el panel de amigos o contesta una invitación |
| Online | R3 | Activa y silencia tu micrófono |
| Teclado en pantalla | Cruceta / Cruz | Moverse / escribir |
| Teclado en pantalla | Cuadrado / Triángulo | Borrar / espacio |
| Teclado en pantalla | Options / Círculo | Enviar / volver |

Todos en una partida deben usar el mismo mod, o ninguno.

## Novedades (31 de diciembre de 2026)

- Si el servidor rechaza la clave guardada, el juego pide tu contraseña. Confirmado.
- En esa pregunta, un solo Círculo juega sin conexión. Sin probar todavía en la consola.
- Al cambiar de usuario, el aviso de progreso sin subir sale solo si hay algo pendiente. Sin probar todavía en la consola.
- Una clave rechazada ya no se envía una y otra vez. Sin probar todavía en la consola.

## Novedades (30 de diciembre de 2026)

- Imagen en 4K.
- Salida de sonido 5.1.
- Chat de voz con el micrófono del DualSense; R3 lo silencia.
- Se muestra junto a cada jugador a qué juego o mod está jugando.
- Se quitó el medidor de audio temporal que se usó para las pruebas.

## Trabajo anterior para PS5

- Arranque, rutas de archivos y memoria adaptados a la consola.
- Reloj del juego corregido (iba muy acelerado).
- Salida de audio nueva (se oía entrecortado).
- Soporte para DualSense, hasta cuatro controles.
- Red configurada como permite la consola.
- Cada consola tiene su propia identidad online.
- Salida limpia al menú de la consola.
- El cambio de mod reinicia la app a través del sistema y cada mod guarda su propia carpeta de partidas.

## Límites conocidos

- No se ha probado una partida online completa ni sesiones largas. Se ha oído que el sonido empeora tras mucho rato
  en el menú; causa desconocida.
- Cerrar el juego con el botón PS antes de un minuto puede bajar la resolución en el siguiente arranque.
- El servidor se indica con su dirección IP numérica.
- No hay instalador automático.
- La app escribe un registro corto en `/data/openjam/boot.log`. Guarda ese archivo si algo falla.

## Qué hay en este repositorio

| Carpeta | Contenido |
|---|---|
| `port/` | Código de arranque, cabeceras de compatibilidad, controladores SDL3 de audio, micrófono y control, parches y scripts de compilación |
| `tools/` | Herramientas para PC: preparar la carpeta con tu propio juego, crear los botones de PlayStation y subir a la consola |
| `docs/` | Instrucciones de instalación y compilación |

La app lista para usar es [release/NbaJam-online-Ps5.zip](release/NbaJam-online-Ps5.zip). No lleva archivos del juego ni mods.

## Créditos

- [OpenJam](https://github.com/GTTeancum/OpenJam), el port nativo para PC, de GTTeancum. OpenJam Online es su continuación hecha por la comunidad.
- [ReXGlue](https://github.com/rexglue/rexglue-sdk), el motor sobre el que se construye este port.
- [PS5_Vulkan](https://github.com/mpereiraesaa/PS5_Vulkan) de mpereiraesaa, las herramientas y el controlador Vulkan usados para compilar.
- [ps5-native-app-boilerplate](https://github.com/blackbearreloaded/ps5-native-app-boilerplate), de BlackBearReloaded:
  el `libc.prx` propio que va en la app y las herramientas de empaquetado (GPL-3.0-o posterior).
- El port para PS5 de elripalda, que mostró los ajustes gráficos que necesita la consola.

## Licencia

El código del port y las herramientas de este repositorio están bajo [GPL-3.0 o posterior](LICENSE).

El ejecutable enlaza código GPL. Su código fuente es este repositorio, las fuentes del juego y del motor en
[release/OpenJam-3.0-source.tar.gz](release/OpenJam-3.0-source.tar.gz) y los proyectos públicos de Créditos
([docs/BUILDING.md](docs/BUILDING.md)). OpenJam, de GTTeancum, no tiene archivo de licencia propio; OpenJam Online se
publica con permiso de GTTeancum, y la licencia de este repositorio no cubre su código.

Este proyecto no está afiliado a EA, la NBA ni Sony, ni cuenta con su respaldo.
