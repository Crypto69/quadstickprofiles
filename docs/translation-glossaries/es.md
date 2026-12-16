# Spanish (es) glossary — neutral Latin-American-friendly, tú

Fixed by existing files (library.json, finding.json, checklist.json, badge, nav…):
- profile → perfil; mode → modo ("{n} modo | {n} modos"); row → fila; mapping → asignación
- output → salida; function (output function) → función (de salida); input → entrada
- flash drive → memoria flash (la memoria flash del QuadStick); drive (as USB disk) → unidad (USB)
- firmware → firmware; emulation mode → modo de emulación
- side tube → tubo lateral; Lip Button / lip button → botón de labio
- status LEDs → LED de estado; LED n purple → "LED {n} morado" (colours: morado, azul, rojo, verde, naranja)
- button names → nombres de botones; "PlayStation names" → nombres de PlayStation
- Reference Card → tarjeta de referencia; print → imprimir; export → exportar; import → importar
- error / warning / info → error / aviso / nota; "No problems found" → Sin problemas
- computer → equipo ("tu propio equipo"); Google Sheet → la Google Sheet
- add-on (official) → complemento (oficial); setting/preference → ajuste / preferencia
- recovery procedure → procedimiento de recuperación (por el tubo lateral)
- Learn nav → "Cómo funciona"; Tester nav → "Probarlo"; Device nav → "El dispositivo"
- Cancel → Cancelar; Close → Cerrar; Save → Guardar; Done → Hecho; Delete → Eliminar

Terms from How it works, Tester, drive, update:
- sip / puff → sorber / soplar (noun: sorbo / soplo). Never "aspirar" (checklist.pickDetail fixed).
- soft / hard sip → sorbo suave / sorbo fuerte; soplo suave / soplo fuerte
- mouthpiece → boquilla; the three tubes → los tres tubos (izquierdo, central, derecho)
- joystick → joystick; inner/outer ring → anillo interior / exterior
- hold (function) → mantener; toggle → alternar (keyword stays `toggle` in backticks)
- press (a button) → pulsar; tap → toque breve
- controller (game) → mando (Latin-American readers understand "mando"/"control"; use mando)
- console → consola; PC → PC
- backup → copia de seguridad; restore → restaurar
- update (app) → actualización / actualizar
- tester page → "Probador" only where a noun is needed; nav keeps "Probarlo"

Terms from Editor, rows, controller tab, device page, settings:
- mouthpiece holes (left/centre/right hole) → orificio izquierdo / central / derecho; one-word labels Izquierdo / Central / Derecho
- Lip button pad → "la almohadilla bajo la boquilla"; press with lip or chin → con el labio o la barbilla
- switch jacks → conectores de interruptor; top/bottom jack → conector superior / inferior; lip jack → conector de labio; switch inputs → entradas de interruptor
- status lights → luces / LED de estado; "the lights that pick each one" → las luces que eligen cada uno
- Settings tab / device settings → Ajustes; "the QuadStick's own settings" → los ajustes propios del QuadStick
  ({from} noun phrases are SINGULAR and used without preposition: "lo decide {from}", "Que lo decida {from}" —
  avoids "de el"/"a el": editor.inheritedFrom = "la configuración propia del QuadStick", settings.page.inheritedFrom
  = "el valor integrado del propio QuadStick", theQuadStick = "el QuadStick")
- set (a setting has a value) → fijar / fijado; Unset → Quitar; On/Off → Activado / Desactivado
- "How it behaves" (function column/picker) → "Cómo se comporta"
- emulation mode, pretend-controller → modo de emulación (de mando); "How it pretends to be a controller" → "Qué mando imita"
- mapping sentence → "Se pulsa {output} con {input}" (input labels are nouns); sequence → "al hacer {inputs}, en ese orden"; then → "y luego"
- unused row (nothing triggers it) → fila sin usar / "que nada activa"; free slot → libre
- controller buttons: Cruceta arriba/abajo/izquierda/derecha; Triángulo, Círculo, Cuadrado, Cruz; Crear; Panel táctil; Options;
  Botón PS; Vista; Menú; Botón Xbox; Compartir; Stick izquierdo/derecho; stick click → hundir el stick; dpad (group) → cruceta
- stick (controller) → stick; joystick (QuadStick's) → joystick
- note to yourself → Nota para ti; "What it does in the game" → Qué hace en el juego
- Rename (small button) → Renombrar; "Keep it" → Conservarlo; Undo my changes → Deshacer mis cambios
- way out (of a mode) → forma de salir (never "salida", which is output)
- delay → retardo; threshold → umbral; hold delay → espera al mantener; latch on → dejar fijo encendido; tap → toque

Added after finishing learn/tester/drive/update/common:
- hole (mouthpiece opening) → orificio; sip/puff "on" a hole/tube → sorber/soplar **por** el orificio/tubo
- left/centre/right tube → tubo izquierdo / central / derecho (photo label: izquierdo / centro / derecho)
- gentle (tester) = soft → suave; hard → fuerte. Instructions: "Sorbe fuerte", "Sopla suave"
- long hard sip → sorbo largo y fuerte; lip press → pulsación del botón de labio
- beep → pitido; click → clic; threshold → umbral (umbral de sorbo)
- light(s) on the device (learn pages) → luz/luces; "LED" kept where English says LED
- LED 5 colour words in learn: morado / azul / rojo, used as "la luz 5 pasa a {blue}"
- stick click (L3/R3) → clic del stick; D-pad → cruceta; left/right stick → stick izquierdo/derecho
- aim down sights → apuntar con la mira; sprint → sprint / correr; auto-sprint → sprint automático
- latch (on) → fijar / se queda fijado
- controller (gamepad) → mando; PS buttons: cuadrado, cruz, círculo, triángulo, panel táctil
- "which setting wins" → qué ajuste manda
- report (device reports input) → comunicar ("lo que comunicó el QuadStick")
- tester (the page/tool) → probador; guided test → prueba guiada
- backup → copia (de seguridad); back up → hacer copia; restore → restaurar
- drive (drive.json) → memoria (flash) when it is the storage; unidad when the computer sees it
  (elegir/expulsar la unidad); "Replace" (OS copy dialog) → “Reemplazar”
- tick / untick → marcar / desmarcar
- update dialog: Novedades; "Novedades de la {version}"; "Tienes la {version}"; % with a space: "{percent} %"
- library page as link target ("the library") → "los perfiles" (nav says Perfiles)

Final choices (finish/review pass):
- English "hole" → orificio; English "tube" → tubo (tester "left tube", "mouthpiece tubes" stay tubo). Never mix within one string.
- sip/puff ON something → sorber/soplar **por** (never "en"): "sorbe largo y fuerte por el tubo lateral"
- long hard sip → "sorbo largo y fuerte" (noun) / "Sorbe largo y fuerte" (instruction), same order everywhere
- quoted button labels use “…”: “Hacer copia del QuadStick” (drive.backup.backUp)
- Save dialog cancelled → "No se guardó: se canceló el cuadro de diálogo Guardar." (settings + drive)
- API errors (error.json): request → solicitud; refused → rechazada ("Importación/Exportación/Conversión rechazada");
  starter profile → perfil de partida; upload (noun) → lo que se subió / el archivo subido; field names name:/filename:/csv_filename: kept
- desktop: OK → Aceptar; macOS menus: Acerca de, Servicios, Visualización, Edición, Ocultar, Ocultar otros, Mostrar todo,
  Salir, Activar pantalla completa, Cortar, Copiar, Pegar, Seleccionar todo; Applications → Aplicaciones; disk image → imagen de disco
- release (GitHub) → versión publicada; release page → página de la versión
- tester modes: Sorbos y soplos fuertes / suaves; Combinaciones; Todo

Terms from the catalog labels and printed sheets (core/qsprofile/locales/es.json):
- input labels "{tube} sip" → "{tube}: sorbo" / "{tube}: sorbo suave" / "{tube}: soplo" (tube words are the card's column headings:
  Izquierdo, Central, Derecho, Izquierdo + central, Los tres, Derecho + tubo lateral, Tubo lateral)
- compass: N NE E SE S SO O NO; D-pad N → "Cruceta N"; stick outputs "Stick izquierdo arriba / a la izquierda"
- Next/Previous mode (output) → Modo siguiente / Modo anterior; chip glyphs "Modo +", "Modo –", load_file glyph "Perfil"
- Share (select) → Compartir, Options stays (pad.json); Touchpad → Panel táctil; Relay → Relé; Key {key} → Tecla {key}
- head directions on card: adelante / atrás / izquierda / derecha; LED letters M (morado) A (azul) R (rojo)
- card sequence "{first} y luego {next}" (same as rows.shared.then); chip.after "tras {inputs}"
- gyro cw/ccw → horario / antihorario ("Giro x horario"); accelerometer "Acel. x_right" (axis tokens kept)
