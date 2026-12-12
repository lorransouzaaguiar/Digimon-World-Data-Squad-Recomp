// Launcher do Digimon World Data Squad - Recomp. Toda a lógica está em dwds_launcher.py
// (objeto `app`); aqui só há telas. Textos vêm de app.t (pt/en).
// Mesma divisão de telas do launcher do Digimon World 4 - Recomp (mesmo autor); o visual segue
// a interface do Data Squad: espaço azul-marinho com estrelas e piso de grade ciano (Evolution
// Map), placas hexagonais com moldura prateada nas cores do menu de batalha (Action vermelho,
// Guard amarelo, Escape azul, Support verde), rótulos verde-limão e faixa turquesa no rodapé.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    width: Math.min(1120, Screen.desktopAvailableWidth - 40)
    height: Math.min(920, Screen.desktopAvailableHeight - 60)
    minimumWidth: 880; minimumHeight: 580
    visible: true
    title: "Digimon World Data Squad — Recomp"
    color: "#03060f"

    property int page: 0
    property var t: app.t

    readonly property color ink: "#ffffff"
    readonly property color dim: "#a3b4d2"
    readonly property color cyan: "#3fe6ff"
    readonly property color teal: "#17b9cc"
    readonly property color lime: "#c6f03c"
    readonly property color silver: "#cfd7e6"
    readonly property color steel: "#5f6d88"
    readonly property color field: "#0a1838"
    readonly property color outline: "#061230"
    // Placas do menu de batalha: [claro, escuro]
    readonly property var plateRed: ["#e6394a", "#8a1020"]
    readonly property var plateBlue: ["#3b86e0", "#143a8a"]
    readonly property var plateYellow: ["#f6cf33", "#a5720a"]
    readonly property var plateGreen: ["#2fd27a", "#0d7438"]
    readonly property var plateSilver: ["#8d9bb8", "#3d4862"]
    readonly property var plateDark: ["#16264c", "#0b1630"]

    // Os símbolos do controle nas cores que o jogo usa (✕ azul, ○ vermelho, □ rosa, △ verde).
    function psColor(label, other) {
        return ({"✕": "#6fa8ff", "○": "#ff5b73", "□": "#ff8ad6", "△": "#3fe09a"})[label] || other
    }

    palette { window: "#03060f"; windowText: ink; base: field; alternateBase: "#0b1a3c"; text: ink
              button: field; buttonText: ink; highlight: teal; highlightedText: "#ffffff"; placeholderText: dim }

    // ── fundo: espaço com estrelas, brilho turquesa e piso de grade em perspectiva ──
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"), w = width, h = height
            var g = c.createLinearGradient(0, 0, 0, h)
            g.addColorStop(0, "#02040b"); g.addColorStop(0.6, "#061533"); g.addColorStop(1, "#0a2a55")
            c.fillStyle = g; c.fillRect(0, 0, w, h)
            var seed = 7                                   // estrelas sempre no mesmo lugar
            function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
            for (var i = 0; i < 260; i++) {
                var x = rnd() * w, y = rnd() * h * 0.75, r = rnd() < 0.08 ? 1.6 : 0.8
                c.fillStyle = "rgba(200,230,255," + (0.25 + rnd() * 0.6) + ")"
                c.fillRect(x, y, r, r)
            }
            var glow = c.createRadialGradient(w * 0.6, h * 0.78, 0, w * 0.6, h * 0.78, h * 0.6)
            glow.addColorStop(0, "rgba(40,210,240,0.30)"); glow.addColorStop(1, "rgba(40,210,240,0)")
            c.fillStyle = glow; c.fillRect(0, 0, w, h)
            var hz = h * 0.70, vx = w * 0.6                // horizonte e ponto de fuga do piso
            c.lineWidth = 1
            for (var k = 0; k < 14; k++) {                 // linhas horizontais, mais juntas ao longe
                var yy = hz + (h - hz) * Math.pow(k / 13, 1.8)
                c.strokeStyle = "rgba(63,230,255," + (0.06 + 0.22 * k / 13) + ")"
                c.beginPath(); c.moveTo(0, yy); c.lineTo(w, yy); c.stroke()
            }
            for (var a = -16; a <= 16; a++) {              // linhas que convergem
                c.strokeStyle = "rgba(63,230,255,0.13)"
                c.beginPath(); c.moveTo(vx + a * w * 0.012, hz); c.lineTo(vx + a * w * 0.16, h); c.stroke()
            }
            var line = c.createLinearGradient(0, 0, w, 0)  // brilho do horizonte
            line.addColorStop(0, "rgba(63,230,255,0)"); line.addColorStop(0.6, "rgba(63,230,255,0.55)")
            line.addColorStop(1, "rgba(63,230,255,0)")
            c.fillStyle = line; c.fillRect(0, hz - 1, w, 2)
            // faixa turquesa do rodapé, como a barra de botões do jogo
            var bar = c.createLinearGradient(0, h - 26, 0, h)
            bar.addColorStop(0, "#1fc4d6"); bar.addColorStop(1, "#0b5f86")
            c.fillStyle = bar; c.fillRect(0, h - 26, w, 26)
            c.fillStyle = "rgba(220,255,255,0.8)"; c.fillRect(0, h - 26, w, 2)
        }
    }

    Connections {
        target: app
        function onMessage(text) { toast.text = text; toast.visible = true; toastTimer.restart() }
    }

    FileDialog { id: isoDlg; fileMode: FileDialog.OpenFile; nameFilters: ["PS2 disc image (*.iso *.ISO)", "*"]
                 onAccepted: app.chooseIso(selectedFile) }
    FileDialog { id: exportDlg; fileMode: FileDialog.SaveFile; nameFilters: ["PS2 memory card (*.ps2)"]
                 defaultSuffix: "ps2"; onAccepted: app.exportSaves(selectedFile) }
    FileDialog { id: importDlg; fileMode: FileDialog.OpenFile
                 nameFilters: ["PS2 memory card / backup (*.ps2 *.zip)", "*"]
                 onAccepted: app.importSaves(selectedFile) }

    // ── peças reutilizadas ───────────────────────────────────────────────────
    // Placa hexagonal alongada com moldura prateada (botões e comandos do jogo).
    component Plate: Canvas {
        property var colors: win.plateBlue
        property color rim: win.silver
        property real point: height * 0.32          // quanto as pontas avançam
        onColorsChanged: requestPaint()
        onRimChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"), w = width, h = height, p = point
            c.clearRect(0, 0, w, h)
            function hex(i) {
                c.beginPath()
                c.moveTo(p + i, 0.5 + i); c.lineTo(w - p - i, 0.5 + i); c.lineTo(w - 0.5 - i, h / 2)
                c.lineTo(w - p - i, h - 0.5 - i); c.lineTo(p + i, h - 0.5 - i); c.lineTo(0.5 + i, h / 2); c.closePath()
            }
            hex(0)                                    // moldura metálica
            var r = c.createLinearGradient(0, 0, 0, h)
            r.addColorStop(0, "#f4f7fc"); r.addColorStop(0.5, rim); r.addColorStop(1, "#56627c")
            c.fillStyle = r; c.fill()
            hex(2.5)                                  // corpo colorido
            var g = c.createLinearGradient(0, 0, 0, h)
            g.addColorStop(0, colors[0]); g.addColorStop(1, colors[1])
            c.fillStyle = g; c.fill()
            c.fillStyle = "rgba(255,255,255,0.16)"    // brilho na metade de cima
            c.fillRect(p, 3, w - 2 * p, h * 0.38)
        }
    }
    component Card: Item {
        id: card
        default property alias content: inner.data
        property string heading: ""
        property var tabColors: win.plateBlue
        readonly property int tabH: heading !== "" ? 30 : 0
        Layout.fillWidth: true
        Layout.topMargin: heading !== "" ? 4 : 0
        implicitHeight: inner.implicitHeight + 34 + tabH
        Canvas {
            id: frame
            anchors.fill: parent
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                var c = getContext("2d"), w = width, h = height, y0 = card.tabH > 0 ? card.tabH - 6 : 0, k = 16
                c.clearRect(0, 0, w, h)
                c.beginPath()                          // painel com os quatro cantos cortados
                c.moveTo(k, y0 + 0.5); c.lineTo(w - k, y0 + 0.5); c.lineTo(w - 0.5, y0 + k); c.lineTo(w - 0.5, h - k)
                c.lineTo(w - k, h - 0.5); c.lineTo(k, h - 0.5); c.lineTo(0.5, h - k); c.lineTo(0.5, y0 + k); c.closePath()
                var g = c.createLinearGradient(0, y0, 0, h)
                g.addColorStop(0, "rgba(10,26,62,0.92)"); g.addColorStop(1, "rgba(5,14,36,0.92)")
                c.fillStyle = g; c.fill()
                c.strokeStyle = "#5f6d88"; c.lineWidth = 1.5; c.stroke()
                var l = c.createLinearGradient(0, 0, w, 0)   // filete turquesa
                l.addColorStop(0, "rgba(63,230,255,0)"); l.addColorStop(0.3, "rgba(63,230,255,0.9)")
                l.addColorStop(1, "rgba(63,230,255,0)")
                c.fillStyle = l; c.fillRect(k, y0 + 3, w - 2 * k, 2)
            }
        }
        Plate { visible: heading !== ""; x: 14; y: 0; height: 30; colors: card.tabColors
                width: Math.min(card.width - 40, tabLabel.implicitWidth + 56) }
        Label { id: tabLabel; visible: heading !== ""; text: heading; x: 42; height: 30
                verticalAlignment: Text.AlignVCenter; color: win.ink; style: Text.Outline; styleColor: win.outline
                font { pixelSize: 14; bold: true; italic: true; capitalization: Font.AllUppercase; letterSpacing: 1.2 } }
        ColumnLayout {
            id: inner
            anchors { fill: parent; margins: 20; topMargin: 18 + card.tabH }
            spacing: 12
        }
    }
    component Btn: Button {
        id: b
        property bool primary: false
        font.pixelSize: 14; font.bold: true
        contentItem: Label { text: b.text; font: b.font; style: Text.Outline; styleColor: win.outline
                             color: b.enabled ? win.ink : "#8a96ad"
                             horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
        background: Plate { implicitHeight: 38; implicitWidth: 130
                            opacity: b.enabled ? 1 : 0.45
                            colors: b.primary ? (b.down ? win.plateRed.slice().reverse() : win.plateRed)
                                              : (b.down ? win.plateBlue.slice().reverse() : win.plateBlue)
                            rim: b.hovered && b.enabled ? win.cyan : win.silver }
    }
    component Combo: ComboBox {
        id: cb
        implicitHeight: 38
        font.pixelSize: 14
        contentItem: Label { leftPadding: 12; rightPadding: 30; text: cb.displayText; color: win.ink; font: cb.font
                             verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
        indicator: Label { text: "▾"; color: win.cyan; font.pixelSize: 15
                           x: cb.width - width - 12; y: (cb.height - height) / 2 }
        background: Rectangle { radius: 3; color: cb.pressed || cb.popup.visible ? "#123070" : win.field
                                border.width: 1.5
                                border.color: cb.popup.visible ? win.cyan : (cb.hovered ? "#7fdcf0" : win.steel) }
        delegate: ItemDelegate {
            id: it
            required property int index
            required property var modelData
            width: cb.width - 8
            height: 36
            highlighted: cb.highlightedIndex === index
            contentItem: Label { leftPadding: 8; text: it.modelData; font.pixelSize: 14; color: win.ink
                                 font.bold: cb.currentIndex === it.index
                                 verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
            background: Rectangle { radius: 2; color: it.highlighted ? "#2a6fd0" : "transparent" }
        }
        popup: Popup {
            y: cb.height + 4
            width: cb.width
            padding: 4
            implicitHeight: contentItem.implicitHeight + 8
            contentItem: ListView { clip: true; implicitHeight: contentHeight
                                    model: cb.popup.visible ? cb.delegateModel : null
                                    currentIndex: cb.highlightedIndex }
            background: Rectangle { radius: 3; color: "#081634"; border.color: win.cyan }
        }
    }
    // Título + explicação de uma opção, com o controle à direita.
    component OptRow: RowLayout {
        default property alias control: slot.data
        property string label
        property string hint
        Layout.fillWidth: true
        spacing: 14
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Label { text: label; color: win.ink; font.pixelSize: 15; font.bold: true }
            Label { text: hint; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        }
        Item { id: slot; implicitWidth: childrenRect.width; implicitHeight: childrenRect.height }
    }
    component Toggle: RowLayout {
        property string optKey
        property string label
        property string hint
        Layout.fillWidth: true
        spacing: 14
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Label { text: label; color: win.ink; font.pixelSize: 15; font.bold: true }
            Label { text: hint; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        }
        Switch {
            id: sw
            checked: app.opt(optKey) === true
            onToggled: app.setOpt(optKey, checked)
            indicator: Rectangle {
                implicitWidth: 50; implicitHeight: 26; radius: 13
                x: sw.leftPadding; y: (sw.height - height) / 2
                color: sw.checked ? win.teal : "#122045"
                border.color: sw.checked ? win.cyan : win.steel; border.width: 1.5
                Rectangle { width: 20; height: 20; radius: 10; y: 3; x: sw.checked ? 27 : 3
                            color: sw.checked ? "#ffffff" : win.dim
                            Behavior on x { NumberAnimation { duration: 90 } } }
            }
        }
    }
    // Atalho de teclado de uma opção: mostra o atual e captura um novo (vale ao soltar).
    component KeyShortcut: RowLayout {
        id: ks
        property string optKey
        property string label
        property string hint
        Layout.fillWidth: true; spacing: 14
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            Label { text: ks.label; color: win.ink; font.pixelSize: 15; font.bold: true }
            Label { text: keyCap.active ? t.quit_press : ks.hint
                    color: keyCap.active ? win.lime : win.dim; font.pixelSize: 12
                    wrapMode: Text.WordWrap; Layout.fillWidth: true }
        }
        Rectangle {
            id: keyCap
            property bool active: false
            property var held: []
            function begin() { held = []; active = true; forceActiveFocus() }
            function end(save) { if (save && held.length) app.setComboKeys(ks.optKey, held); active = false; held = [] }
            implicitWidth: 215; implicitHeight: 38; radius: 3
            color: active ? "#123070" : win.field
            border.color: active ? win.lime : win.steel; border.width: 1.5
            onActiveFocusChanged: if (!activeFocus && active) end(false)
            Keys.onPressed: e => {
                if (!active) return
                e.accepted = true
                if (e.isAutoRepeat) return
                var n = app.keyName(e.key)
                if (n !== "" && held.indexOf(n) < 0 && held.length < 4) held = held.concat([n])
            }
            Keys.onReleased: e => {
                if (!active) return
                e.accepted = true
                if (!e.isAutoRepeat) end(true)
            }
            Label { anchors.centerIn: parent; font.pixelSize: 14; font.bold: true
                    text: keyCap.active ? (keyCap.held.length ? app.keysLabel(keyCap.held) : "…")
                                        : (app.rev, t, app.comboLabel(ks.optKey))
                    color: keyCap.active ? win.lime : win.cyan }
            TapHandler { onTapped: keyCap.active ? keyCap.end(false) : keyCap.begin() }
        }
        Btn { text: t.quit_set; implicitWidth: 120; onClicked: keyCap.begin() }
        Btn { text: t.quit_clear; implicitWidth: 120; enabled: (app.rev, app.opt(ks.optKey) !== "")
              onClicked: { keyCap.end(false); app.setComboKeys(ks.optKey, []) } }
    }
    // Atalho de controle: de 2 a 4 botões marcados (placas verdes, como o Support do jogo).
    component PadShortcut: ColumnLayout {
        id: ps
        property string optKey
        property string label
        property string hint
        readonly property int count: (app.rev, app.padCount(optKey))
        Layout.fillWidth: true; spacing: 6
        Label { text: ps.label; color: win.ink; font.pixelSize: 15; font.bold: true }
        Label { text: ps.hint; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Flow {
            Layout.fillWidth: true; spacing: 6
            Repeater {
                model: (app.rev, app.padButtons(ps.optKey))
                Item {
                    required property var modelData
                    width: 72; height: 34
                    Plate { anchors.fill: parent; colors: modelData.on ? win.plateGreen : win.plateDark
                            rim: chipHover.hovered ? win.cyan : (modelData.on ? win.silver : win.steel) }
                    Label { anchors.centerIn: parent; text: modelData.label; font.pixelSize: 13; font.bold: true
                            style: Text.Outline; styleColor: win.outline
                            color: win.psColor(modelData.label, modelData.on ? win.ink : win.dim) }
                    HoverHandler { id: chipHover }
                    TapHandler { onTapped: app.togglePad(ps.optKey, modelData.name) }
                }
            }
        }
        Label { visible: ps.count === 1; text: t.quit_pad_one; color: "#ffb454"; font.pixelSize: 12
                wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Label { visible: ps.count === 0; text: t.quit_off; color: win.dim; font.pixelSize: 12 }
    }
    // Rótulo verde-limão em itálico (os "HP", "STR" da tela de status) e valor ciano.
    component Info: RowLayout {
        property string k
        property string v
        Layout.fillWidth: true
        Label { text: k; color: win.lime; font { pixelSize: 13; bold: true; italic: true; capitalization: Font.AllUppercase }
                style: Text.Outline; styleColor: "#20380a"; Layout.preferredWidth: 150 }
        Label { text: v; color: win.ink; font.pixelSize: 14; elide: Text.ElideMiddle; Layout.fillWidth: true }
    }
    component Page: Flickable {
        id: pg
        default property alias content: col.data
        contentHeight: col.implicitHeight + 64
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {
            id: vbar
            policy: pg.contentHeight > pg.height + 1 ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
            width: 14
            contentItem: Rectangle { implicitWidth: 8; radius: 4
                                     color: vbar.pressed ? win.lime : (vbar.hovered ? win.cyan : win.teal) }
            background: Rectangle { color: "#40050d2a"; radius: 4 }
        }
        ColumnLayout { id: col; x: 28; y: 24; width: parent.width - 70; spacing: 16 }
    }

    RowLayout {
        anchors { fill: parent; bottomMargin: 26 }
        spacing: 0

        // ── barra lateral ────────────────────────────────────────────────────
        Rectangle {
            Layout.fillHeight: true; Layout.preferredWidth: 228
            color: "#c0020510"
            Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 2
                        gradient: Gradient { GradientStop { position: 0; color: "#003fe6ff" }
                                             GradientStop { position: 0.5; color: "#a03fe6ff" }
                                             GradientStop { position: 1; color: "#003fe6ff" } } }
            ColumnLayout {
                anchors { fill: parent; margins: 16 }
                spacing: 7
                // O logo em tipografia: DIGIMON WORLD amarelo com contorno azul e a faixa vermelha DATA SQUAD.
                Label { text: "DIGIMON"; color: "#ffd21f"; style: Text.Outline; styleColor: "#0d2f7a"
                        font { pixelSize: 31; bold: true; italic: true; letterSpacing: 1 } }
                Label { text: "WORLD"; color: "#ffd21f"; style: Text.Outline; styleColor: "#0d2f7a"; Layout.topMargin: -10
                        font { pixelSize: 31; bold: true; italic: true; letterSpacing: 1 } }
                Item {
                    implicitWidth: 168; implicitHeight: 26; Layout.topMargin: -2
                    Plate { anchors.fill: parent; colors: win.plateRed }
                    Label { anchors.centerIn: parent; text: "DATA SQUAD"; color: "#ffffff"; style: Text.Outline; styleColor: "#4a0008"
                            font { pixelSize: 13; bold: true; italic: true; letterSpacing: 3 } }
                }
                Label { text: "RECOMP · " + app.version; color: win.cyan; Layout.topMargin: 6; Layout.bottomMargin: 14
                        font { pixelSize: 11; letterSpacing: 2; bold: true } }
                Repeater {
                    model: [t.play, t.graphics, t.controls, t.saves, t.support]
                    delegate: Item {
                        required property int index
                        required property string modelData
                        readonly property bool on: win.page === index
                        readonly property var colors: [win.plateRed, win.plateBlue, win.plateYellow, win.plateGreen,
                                                       win.plateSilver][index]
                        Layout.fillWidth: true; implicitHeight: 42
                        Plate { anchors.fill: parent; point: 13
                                colors: on ? parent.colors : win.plateDark
                                rim: on ? win.silver : (hover.hovered ? win.cyan : win.steel)
                                opacity: on || hover.hovered ? 1 : 0.85 }
                        Label { text: modelData
                                anchors { left: parent.left; leftMargin: 24; verticalCenter: parent.verticalCenter }
                                color: on ? win.ink : win.dim; style: Text.Outline; styleColor: on ? win.outline : "transparent"
                                font { pixelSize: 16; bold: true; italic: true } }
                        HoverHandler { id: hover }
                        TapHandler { onTapped: win.page = index }
                    }
                }
                Item { Layout.fillHeight: true }
                Label { text: t.language; color: win.lime; font { pixelSize: 11; bold: true; italic: true } }
                Combo {
                    Layout.fillWidth: true
                    model: [t.l_auto, "Português (Brasil)", "English (US)"]
                    currentIndex: ["auto", "pt", "en"].indexOf(app.opt("lang"))
                    onActivated: i => app.setOpt("lang", ["auto", "pt", "en"][i])
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            currentIndex: win.page

            // ── Jogar ────────────────────────────────────────────────────────
            Page {
                Card {
                    heading: t.game_folder
                    tabColors: win.plateRed
                    Label { text: app.isoPath; color: win.cyan; font.pixelSize: 14; elide: Text.ElideMiddle; Layout.fillWidth: true }
                    Label { text: t.need_files; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    RowLayout {
                        spacing: 10
                        visible: !app.importing
                        Btn { text: t.choose_iso; primary: !app.canPlay; enabled: !app.running; implicitWidth: 300; onClicked: isoDlg.open() }
                        Btn { text: t.use_default; enabled: !app.running; implicitWidth: 230; onClicked: app.resetIso() }
                    }
                    Label { visible: app.importing; text: t.iso_working; color: win.lime; font.pixelSize: 14 }
                }
                Card {
                    Info { k: t.gpu; v: app.gpu }
                    Info { k: t.version; v: app.version }
                    Info { k: t.renderer; v: (app.rev, app.opt("renderer")) === "opengl" ? t.r_gl : t.r_vk }
                }
                Card {
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        Rectangle { width: 12; height: 12; radius: 6; border.color: "#ffffff"; border.width: 1
                                    color: app.running ? win.cyan : (app.canPlay ? "#2fd27a" : "#ff4d5d") }
                        Label { text: app.running ? t.running : app.statusText; color: win.ink; font.pixelSize: 14
                                wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        Btn { primary: true; text: app.running ? t.btn_running : t.btn_play
                              enabled: app.canPlay && !app.running && !app.importing
                              font.pixelSize: 20; font.bold: true; font.italic: true; font.letterSpacing: 2
                              implicitWidth: 210; implicitHeight: 54
                              onClicked: app.play() }
                    }
                }
                Card {
                    heading: t.updates
                    property var dep: t          // o texto muda com o idioma
                    Label { visible: text !== ""; text: (parent.dep, app.updateText); font.pixelSize: 14
                            color: app.updateState === "available" ? win.lime
                                   : (app.updateState === "error" ? "#ffb454" : win.ink)
                            font.bold: app.updateState === "available"
                            wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Rectangle { visible: app.updateState === "downloading"
                                Layout.fillWidth: true; height: 8; radius: 4; color: "#12224f"
                                Rectangle { width: parent.width * app.updateProgress; height: 8; radius: 4; color: win.cyan } }
                    RowLayout {
                        spacing: 10
                        Btn { visible: app.updateState === "available" && app.updateSelf; primary: true
                              text: t.upd_install; enabled: !app.running; implicitWidth: 200
                              onClicked: app.installUpdate() }
                        Btn { visible: (app.updateState === "available" && !app.updateSelf) || app.updateState === "error"
                              primary: true
                              text: t.upd_page; implicitWidth: 280; onClicked: app.openUpdatePage() }
                        Btn { visible: app.updateState === "available" && app.updateSelf
                              text: t.upd_notes; implicitWidth: 200; onClicked: app.openUpdatePage() }
                        Btn { visible: app.updateState === "downloading"
                              text: t.upd_cancel; onClicked: app.cancelUpdate() }
                        Btn { visible: ["idle", "current", "error", "available"].indexOf(app.updateState) >= 0
                              text: t.upd_check; implicitWidth: 220; onClicked: app.checkUpdate() }
                    }
                    Label { text: app.updateSelf ? t.upd_self_d : t.upd_manual_d; color: win.dim; font.pixelSize: 12
                            wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Toggle { optKey: "check_updates"; label: t.upd_auto; hint: t.upd_auto_d }
                }
            }

            // ── Gráficos (mesmas seções do DW4) ──────────────────────────────
            Page {
                Card {
                    heading: t.renderer
                    Combo {
                        id: apiCombo
                        Layout.fillWidth: true
                        readonly property var apis: ["vulkan", "opengl"]
                        model: [t.r_vk, t.r_gl]
                        currentIndex: Math.max(0, apis.indexOf(app.opt("renderer")))
                        onActivated: i => app.setOpt("renderer", apis[i])
                    }
                    Label { visible: !app.vulkanAvailable && apiCombo.currentIndex === 0
                            text: t.vk_missing; color: "#ffb454"; font.pixelSize: 12
                            wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Label { text: t.renderer_d; color: win.ink; font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Repeater {
                        model: [t.api_vk, t.api_gl]
                        RowLayout {
                            required property int index
                            required property string modelData
                            visible: apiCombo.currentIndex === index      // só a descrição da API escolhida
                            Layout.fillWidth: true; spacing: 8
                            Label { text: "▸"; color: win.lime; font.pixelSize: 13; Layout.alignment: Qt.AlignTop }
                            Label { text: modelData; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true
                                    color: win.ink }
                        }
                    }
                    Label { text: t.api_note; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
                Card {
                    heading: t.image
                    OptRow {
                        label: t.res; hint: t.res_d
                        Combo {
                            width: 215
                            readonly property var heights: [480, 720, 1080, 1440, 2160]
                            model: [t.res_orig, "720p", "1080p", "1440p", "2160p (4K)"]
                            currentIndex: Math.max(0, heights.indexOf(app.opt("res")))
                            onActivated: i => app.setOpt("res", heights[i])
                        }
                    }
                    OptRow {
                        label: t.aspect; hint: t.aspect_d
                        Combo {
                            width: 215
                            readonly property var ratios: ["4:3", "16:9", "21:9"]
                            model: [t.aspect_orig, "16:9", "21:9 (ultrawide)"]
                            currentIndex: Math.max(0, ratios.indexOf(app.opt("aspect")))
                            onActivated: i => app.setOpt("aspect", ratios[i])
                        }
                    }
                    OptRow {
                        visible: (app.rev, app.opt("aspect") === "21:9")     // só o ultrawide tem escolha
                        label: t.fov; hint: t.fov_d
                        Combo {
                            width: 215
                            readonly property var modes: ["hybrid", "max"]
                            model: [t.fov_hybrid, t.fov_max]
                            currentIndex: Math.max(0, modes.indexOf(app.opt("fov")))
                            onActivated: i => app.setOpt("fov", modes[i])
                        }
                    }
                    Toggle {
                        visible: (app.rev, app.opt("aspect") === "21:9")
                        optKey: "dialog_169"; label: t.dialog_169; hint: t.dialog_169_d
                    }
                }
                Card {
                    heading: t.window
                    OptRow {
                        label: t.display; hint: t.display_d
                        Combo {
                            width: 330
                            // Monitores ligados agora; o escolhido continua na lista mesmo desligado.
                            readonly property var list: app.displays()
                            readonly property string saved: (app.rev, app.opt("display"))
                            readonly property var names: {
                                var n = [""].concat(list.map(d => d.name))
                                if (saved !== "" && n.indexOf(saved) < 0) n.push(saved)
                                return n
                            }
                            model: {
                                var m = [t.display_auto].concat(list.map(d => d.label))
                                if (names.length > m.length) m.push(saved + " " + t.display_gone)
                                return m
                            }
                            currentIndex: Math.max(0, names.indexOf(saved))
                            onActivated: i => app.setOpt("display", names[i])
                        }
                    }
                    Toggle { optKey: "fullscreen"; label: t.fullscreen; hint: t.fullscreen_d }
                    Label { text: t.window_d; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Toggle { optKey: "vsync"; label: t.vsync; hint: t.vsync_d }
                    Toggle { optKey: "title_stats"; label: t.title_stats; hint: t.title_stats_d }
                }
                Card {
                    heading: t.perf
                    Toggle { optKey: "parallel"; label: t.parallel; hint: t.parallel_d }
                }
            }

            // ── Controles ────────────────────────────────────────────────────
            Page {
                Card {
                    Label { text: t.pad_note; color: win.ink; font.pixelSize: 14; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Toggle { optKey: "keyboard"; label: t.keyboard; hint: t.keyboard_d }
                }
                Card {
                    heading: t.quit
                    tabColors: win.plateYellow
                    Label { text: t.quit_d; color: win.ink; font.pixelSize: 13; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    KeyShortcut { optKey: "quit_keys"; label: t.quit_keys; hint: t.quit_keys_d }
                    PadShortcut { optKey: "quit_pad"; label: t.quit_pad; hint: t.quit_pad_d }
                }
                Card {
                    heading: t.keyboard
                    tabColors: win.plateYellow
                    Label { text: t.keymap_d; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    GridLayout {
                        columns: 3; columnSpacing: 26; rowSpacing: 8
                        Layout.fillWidth: true
                        Repeater {
                            model: (app.rev, app.keymapRows())
                            RowLayout {
                                id: kb
                                required property var modelData
                                property bool active: false
                                spacing: 10
                                Layout.fillWidth: true
                                Label { text: kb.modelData.label; color: win.psColor(kb.modelData.label, win.lime)
                                        font { pixelSize: kb.modelData.label.length === 1 ? 18 : 14; bold: true; italic: true }
                                        Layout.preferredWidth: 92 }
                                Rectangle {
                                    id: kbCap
                                    implicitWidth: 120; implicitHeight: 32; radius: 3
                                    color: kb.active ? "#123070" : win.field
                                    border.width: 1.5
                                    border.color: kb.active ? win.lime : (kb.modelData.changed ? win.cyan : win.steel)
                                    onActiveFocusChanged: if (!activeFocus) kb.active = false
                                    Keys.onPressed: e => {
                                        if (!kb.active) return
                                        e.accepted = true
                                        if (e.isAutoRepeat) return
                                        if (e.key === Qt.Key_Escape) {         // Esc: o comando fica sem tecla
                                            kb.active = false
                                            app.setKeymap(kb.modelData.control, "")
                                            return
                                        }
                                        var n = app.keyName(e.key)
                                        if (n === "") return
                                        kb.active = false
                                        app.setKeymap(kb.modelData.control, n)
                                    }
                                    Label { anchors.centerIn: parent; font.pixelSize: 13; font.bold: true
                                            text: kb.active ? "…" : kb.modelData.key
                                            color: kb.active ? win.lime : (kb.modelData.changed ? win.cyan : win.ink) }
                                    TapHandler { onTapped: { kb.active = !kb.active; if (kb.active) kbCap.forceActiveFocus() } }
                                }
                            }
                        }
                    }
                    Btn { text: t.keymap_reset; implicitWidth: 220; onClicked: app.resetKeymap() }
                }
            }

            // ── Saves e dados ────────────────────────────────────────────────
            Page {
                Card {
                    heading: t.save_folder
                    tabColors: win.plateGreen
                    Label { text: app.saveDir; color: win.cyan; font.pixelSize: 14; elide: Text.ElideMiddle; Layout.fillWidth: true }
                    Label { text: t.card_d; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Flow {
                        Layout.fillWidth: true; spacing: 10
                        Btn { text: t.open_folder; implicitWidth: 160; onClicked: app.openFolder("saves") }
                        Btn { text: t.backup; implicitWidth: 160; enabled: app.hasCard; onClicked: app.backupSaves() }
                        Btn { text: t.export; implicitWidth: 240; enabled: app.hasCard; onClicked: exportDlg.open() }
                        Btn { text: t.import; implicitWidth: 270; enabled: !app.running; onClicked: importDlg.open() }
                    }
                }
                Card {
                    heading: t.save_list
                    tabColors: win.plateGreen
                    Label { visible: app.saves.length === 0; text: app.hasCard ? t.no_saves : t.no_card
                            color: win.dim; font.pixelSize: 14 }
                    Repeater {
                        model: app.saves
                        RowLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            Label { text: modelData.name + (modelData.ours ? "" : "  (" + t.other_save + ")")
                                    color: modelData.ours ? win.ink : win.dim; font.pixelSize: 14; font.family: "monospace"
                                    Layout.fillWidth: true; elide: Text.ElideRight }
                            Label { text: modelData.size; color: win.cyan; font.pixelSize: 13; Layout.preferredWidth: 80 }
                            Label { text: modelData.when; color: win.dim; font.pixelSize: 13 }
                        }
                    }
                }
            }

            // ── Suporte ──────────────────────────────────────────────────────
            Page {
                Card {
                    heading: t.slow
                    tabColors: win.plateSilver
                    Repeater {
                        model: [t.slow_1, t.slow_2, t.slow_3, t.slow_4]
                        RowLayout {
                            required property string modelData
                            Layout.fillWidth: true; spacing: 8
                            Label { text: "▸"; color: win.lime; font.pixelSize: 14; Layout.alignment: Qt.AlignTop }
                            Label { text: modelData; color: win.ink; font.pixelSize: 14; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                        }
                    }
                }
                Card {
                    heading: t.logs
                    tabColors: win.plateSilver
                    Label { text: t.freeze_tip; color: win.ink; font.pixelSize: 14; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    Label { text: t.report_d; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                    RowLayout {
                        spacing: 10
                        Btn { text: t.report; implicitWidth: 190; onClicked: app.makeReport() }
                        Btn { text: t.open_logs; implicitWidth: 220; onClicked: app.openFolder("logs") }
                    }
                    Label { text: t.bug_d; color: win.dim; font.pixelSize: 12; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.topMargin: 8 }
                    Btn { text: t.bug; implicitWidth: 220; onClicked: app.reportBug() }
                }
            }
        }
    }

    // ── aviso ────────────────────────────────────────────────────────────────
    Rectangle {
        id: toast
        property alias text: toastLabel.text
        visible: false
        anchors { bottom: parent.bottom; bottomMargin: 40; right: parent.right; rightMargin: 28; left: parent.left; leftMargin: 256 }
        height: toastLabel.implicitHeight + 22; radius: 6
        color: "#0b1d44"; border.color: win.cyan; border.width: 1.5
        Label { id: toastLabel; anchors { fill: parent; margins: 11 }
                color: win.ink; font.pixelSize: 13; wrapMode: Text.WrapAnywhere }
        Timer { id: toastTimer; interval: 9000; onTriggered: toast.visible = false }
        TapHandler { onTapped: toast.visible = false }
    }
}
