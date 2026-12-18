using Toybox.Application as App;
using Toybox.WatchUi as Ui;

// fenix 3 family (CIQ 1.x): no partial updates, no clipping, no timers in
// sleep. The face redraws every second while awake and once a minute asleep,
// so the seconds pie freezes at its last awake position during sleep and
// jumps to the current second on wake (onExitSleep redraws at once).
class PiClockView extends Ui.WatchFace {

    hidden var face;
    hidden var awake = true;
    hidden var secF = null;
    hidden var secLap = 0;

    function initialize() {
        WatchFace.initialize();
    }

    function onLayout(dc) {
        face = new PieFace(dc.getWidth(), dc.getHeight());
        loadSettings();
    }

    function loadSettings() {
        if (face == null) {
            return;
        }
        var app = App.getApp();
        var theme = app.getProperty("theme");
        if (theme == null || theme < 0 || theme >= Mix.MIX.size()) {
            theme = 0;
        }
        face.configure(Mix.MIX[theme], app.getProperty("order"));
    }

    function onUpdate(dc) {
        face.compute();
        if (awake || secF == null) {
            secF = face.f[3];
            secLap = face.lap[3];
        }
        face.f[3] = secF;
        face.lap[3] = secLap;
        face.draw(dc);
    }

    function onExitSleep() {
        awake = true;
        Ui.requestUpdate();
    }

    function onEnterSleep() {
        awake = false;
        Ui.requestUpdate();
    }
}
