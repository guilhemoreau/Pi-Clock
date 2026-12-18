using Toybox.Application.Properties as Props;
using Toybox.System as Sys;
using Toybox.WatchUi as Ui;

// MIP watches with CIQ 3.2+: the seconds pie stays live while asleep.
//
// In low-power mode onUpdate runs once a minute and onPartialUpdate every
// other second, under a strict power budget. Each second only one slice of
// the screen changes: the part of the bands under the seconds pie between
// the last drawn second and the new one. onPartialUpdate repaints just that
// slice in its final colours, clipped to its bounding box (a few hundred
// pixels), so no off-screen buffer is needed and the rest of the screen is
// never touched. If the watch reports the budget exceeded, or the user picks
// "Freeze", the seconds pie freezes during sleep as on the fenix 3.
class PiClockView extends Ui.WatchFace {

    hidden var face;
    hidden var awake = true;
    hidden var liveSec = true;      // user setting
    var partialOk = true;           // false once the power budget is exceeded
    hidden var secF = null;         // seconds pie as last drawn
    hidden var secLap = 0;
    hidden var drawnSec = -1;       // second shown on screen, -1 = unknown

    function initialize() {
        WatchFace.initialize();
    }

    function onLayout(dc) {
        face = new PieFace(dc.getWidth(), dc.getHeight());
        if (Ui has :getSubscreen) {
            face.setSubscreen(Ui.getSubscreen());
        }
        loadSettings();
    }

    function loadSettings() {
        if (face == null) {
            return;
        }
        var theme = Props.getValue("theme");
        if (theme == null || theme < 0 || theme >= Mix.MIX.size()) {
            theme = 0;
        }
        face.configure(Mix.MIX[theme], Props.getValue("order"));
        var v = Props.getValue("liveSec");
        liveSec = (v == null) ? true : v;
        drawnSec = -1;
    }

    hidden function live() {
        return liveSec && partialOk;
    }

    function onShow() {
        // back from the settings menu: pick up on-watch changes
        loadSettings();
    }

    function onUpdate(dc) {
        dc.clearClip();
        face.compute();
        if (awake || live() || secF == null) {
            secF = face.f[3];
            secLap = face.lap[3];
            drawnSec = face.sec;
        } else {
            drawnSec = -1;   // frozen: partial updates do nothing
        }
        face.f[3] = secF;
        face.lap[3] = secLap;
        face.draw(dc);
    }

    function onPartialUpdate(dc) {
        if (!live() || drawnSec < 0) {
            return;
        }
        var s = Sys.getClockTime().sec;
        if (s == drawnSec) {
            return;
        }
        if (s < drawnSec) {
            // new minute before onUpdate ran: the other pies and the laps
            // moved too, so redraw everything (once a minute at most)
            onUpdate(dc);
            return;
        }
        // grow lap: the slice joins the pie; erase lap: it leaves it
        face.f[3] = s / 60.0;
        face.drawSecondsSlice(dc, drawnSec / 60.0, face.f[3]);
        secF = face.f[3];
        drawnSec = s;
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

class PiClockDelegate extends Ui.WatchFaceDelegate {

    hidden var view;

    function initialize(v) {
        WatchFaceDelegate.initialize();
        view = v;
    }

    // The watch stops calling onPartialUpdate when it exceeds its budget;
    // fall back to freezing the seconds pie during sleep.
    function onPowerBudgetExceeded(powerInfo) {
        view.partialOk = false;
    }
}
