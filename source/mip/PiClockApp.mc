using Toybox.Application as App;
using Toybox.WatchUi as Ui;

// MIP watches with CIQ 3.2+: settings from the Garmin Connect app and from
// the watch itself (Watch Face menu > Customize).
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
        return [ view, new PiClockDelegate(view) ];
    }

    function getSettingsView() {
        return [ new SettingsMenu(), new SettingsMenuDelegate() ];
    }

    function onSettingsChanged() {
        if (view != null) {
            view.loadSettings();
        }
        Ui.requestUpdate();
    }
}
