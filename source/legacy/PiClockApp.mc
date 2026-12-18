using Toybox.Application as App;
using Toybox.WatchUi as Ui;

// fenix 3 family (CIQ 1.x): settings come from the Garmin Connect app only.
class PiClockApp extends App.AppBase {

    hidden var view;

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state) {
    }

    function onStop(state) {
    }

    function getInitialView() {
        view = new PiClockView();
        return [ view ];
    }

    function onSettingsChanged() {
        if (view != null) {
            view.loadSettings();
        }
        Ui.requestUpdate();
    }
}
