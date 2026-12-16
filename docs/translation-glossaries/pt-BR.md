# Brazilian Portuguese (pt-BR) glossary — QuadStick Profile Studio

Register: você. Steps in imperative (Copie, Ejete, Faça). Buttons short, infinitive
or imperative as existing files do ("Abrir", "Exportar CSV", "Salvar o arquivo",
"Tentar de novo"). Quotes: English "…" → “…”; findings use '…' as in English.
Keywords in backticks / lowercase_with_underscores stay as they are.

Fixed by the existing files (library.json, finding.json, checklist.json, badge.json…):

| English | pt-BR | notes |
|---|---|---|
| profile | perfil | |
| mode | modo | "Mode 3" = Modo 3 |
| row | linha | "row 12" = linha 12 |
| mapping | mapeamento | |
| output / function / input | saída / função (de saída) / entrada | |
| flash drive | memória flash | the QuadStick's USB storage; "the drive" alone = o drive |
| firmware | firmware | |
| emulation mode | modo de emulação | |
| side tube | tubo lateral | |
| side-tube recovery | recuperação pelo tubo lateral | |
| Lip Button | botão labial | lower case in running text |
| sip (verb / noun) | sugar / sucção | checklist: "sucção longa e forte no tubo lateral" |
| puff (verb / noun) | soprar / sopro | |
| hard / soft (sip, puff) | forte / leve | "hard sip" = sucção forte; "soft puff" = sopro leve |
| gentle (tester word for soft) | leve | same as soft |
| LED | LED | "LED 5 purple" = LED 5 roxo; colours roxo / azul / vermelho / verde / laranja |
| status LEDs | LEDs de status | |
| hardware reset | reset de hardware | |
| export / import | exportar / importar | |
| button names (PS/Xbox) | nomes de botões | "{console} names" = nomes do {console} |
| reference card | cartão de referência | ("Reference Card" tab name stays English) |
| error / warning / info | erro / aviso / nota | |
| setting / preference | configuração / preferência | "preference row" = linha de preferência |
| sheet / tab / cell / column | planilha / aba / célula / coluna | |
| comment | comentário | |
| toggle | toggle | kept as keyword word in findings |
| sequence | sequência | |
| app | aplicativo | |
| plug in / unplug | conectar / desconectar | "unplug and replug" = desconecte e reconecte |
| eject | ejetar | |
| the add-on (Google Sheets) | o complemento | |

Terms from How it works, Tester, drive, update:

| English | pt-BR | notes |
|---|---|---|
| mouthpiece | bocal | |
| hole (of the mouthpiece) | furo | furo esquerdo / central / direito |
| tube (left/centre/right) | tubo | tubo esquerdo / central / direito |
| threshold | limiar | "sip threshold" = limiar de sucção |
| beep / click | bipe / clique | soft confirmed by a bipe, hard by a clique |
| joystick | joystick | the QuadStick's own stick |
| left stick / right stick | analógico esquerdo / analógico direito | console controller |
| stick click (L3/R3) | clique do analógico | |
| D-pad | direcional | |
| aim down sights | mirar (com a mira) | |
| sprint / auto-sprint | correr / corrida automática | |
| backup / back up / restore | backup / fazer backup / restaurar | |
| tick / untick (checkbox) | marcar / desmarcar | |
| Replace (OS copy dialog) | Substituir | |
| guided test | teste guiado | |
| update (app) | atualização / atualizar | |
| download (noun / verb) | download / baixar | |
| library (start page) | biblioteca | |
| fire (an output fires) | disparar | as finding.json |
| hold (keep pressed) | segurar | |
| press / release (button) | pressionar / soltar | |

Terms from Editor, rows, controller tab, device page, settings:

| English | pt-BR | notes |
|---|---|---|
| switch input(s) / switch jack | entrada(s) de acionador / conector de acionador | "acionador" = Brazilian AT word for an assistive switch |
| top / lip / bottom jack | conector de cima / conector labial / conector de baixo | printed labels (In 7-8…) stay as they are |
| controller (PS5/Xbox gamepad) | controle | "Controle de PS5", "Controle de Xbox" |
| Rows (editor tab) | Linhas | "the Rows tab" = a aba Linhas |
| Mode map (tab) | Mapa de modos | |
| how it behaves (function column) | Como se comporta | |
| note (user's private note) | nota | "Note to yourself" = Nota para você |
| unused row | linha sem uso | "Hide unused" = Ocultar sem uso |
| way out (of a mode) | jeito de sair | avoid "saída" (= output) |
| press (n., one button press) / tap | aperto / toque | "Presses per second" = Apertos por segundo |
| latch on | travar ligado | |
| step (%) / every (ms) | Passo (%) / A cada (ms) | |
| {from} noun phrases | "as configurações do próprio QuadStick", "o valor padrão do próprio QuadStick", "o QuadStick" | slotted as "quem decide é {from}" / "Deixar para {from}" to avoid por+o contractions |
| unset (button) | Remover | |
| PS face buttons | Triângulo / Círculo / Quadrado / X | symbol added by code |
| Create / Options / Touchpad / PS button | Create / Options / Touch pad / Botão PS | Sony BR keeps English names |
| View / Menu / Share / Xbox button (Xbox) | Exibir / Menu / Compartilhar / Botão Xbox | Microsoft pt-BR names |
| click the stick in | afundar o analógico | "Left stick click (LS)" = Clique do analógico esquerdo (LS) |
| swipe (touch pad) | deslizar | |
| part (hole or side tube) | parte | |
| the drive's folder dialog Open button | Abrir | |

Note on the section above: tester.json
`button.cross` changed to "X" and learn.json "switches" to "acionadores" to match.
Tester photo labels (caps, tiny): SUGUE / SOPRE / SUGUE LEVE / SOPRE LEVE / APERTE / APERTADO.
"the drive" in drive.json/checklist = o drive; the topic as a whole = memória flash.

## Final review (finish pass, 2026-12-16) — these settle the open points

| English | pt-BR | rule |
|---|---|---|
| flash drive | memória flash | only where the English says "flash drive" |
| drive / the drive / the QuadStick drive | o drive / o drive do QuadStick | wherever the English says just "drive" (learn safety page now follows this too) |
| hole (mouthpiece, device/learn pages) | furo | follow the English word: "hole" → furo |
| tube (tester, "three mouthpiece tubes", side tube) | tubo | "tube" → tubo; never mix within one sentence |
| Cross (PS face button) | X | pad + tester; the code adds the ✕ symbol |
| touchpad | touch pad | pad.json and tester.json |
| press (n., a button press, lip press) | aperto | "toque" is reserved for the tap function |
| desktop app | aplicativo para computador | |
| Save dialog | a janela Salvar | |
| starter profile (template) | modelo (para começar um perfil novo) | |
| release (GitHub) / release page | versão publicada / página da versão | |
| Quit (macOS) / View / Enter Fullscreen | Encerrar / Visualizar / Entrar em Tela Cheia | standard macOS pt-BR menu words; Ocultar, Ocultar Outros, Mostrar Tudo, Recortar, Copiar, Colar, Selecionar Tudo |
| Applications (macOS folder) | Aplicativos | |
| test modes (tester) | Joystick / Sucções e sopros fortes / Sucções e sopros leves / Combinações / Tudo | |

Terms from the catalog labels and printed sheets:

| English | pt-BR | notes |
|---|---|---|
| input label "{tube} sip" | "{tube}: sucção" | "Esquerdo + Central: sopro leve", "Tubo lateral: sucção" (avoids gender clash and "no Os três") |
| tube names (headings) | Esquerdo / Central / Direito / Os três / Tubo lateral | as device.json parts |
| compass N NE E SE S SW W NW | N NE L SE S SO O NO | "Direcional L", "Joystick SO" |
| up/down/left/right (stick) | para cima / para baixo / para a esquerda / para a direita | head moves: para frente / para trás |
| dead zone / anti dead zone | zona morta / antizona morta | |
| deflection | deflexão | "full deflection" = deflexão total |
| D-Pad ring inner/outer | anel interno / externo do direcional | |
| relay | relé | "Relé 1 liga/desliga" |
| toggle (badge, relay) | liga/desliga | function description: "uma ação liga, a seguinte desliga" |
| pulse (badge) | aperto curto | tap badge = toque |
| sequence "A then B" | "A e depois B" | card thenNote quotes “e depois” |
| switch (card, "Switch {n}") | Acionador {n} | |
| LED colour letters | R roxo / A azul / V vermelho | |
| glyph load_file "File" | Perfil | 6 chars max |
| rumble | vibração | |
