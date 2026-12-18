using Toybox.Application.Properties as Props;
using Toybox.WatchUi as Ui;

// On-watch settings (Watch Face menu > Customize). Same properties as the
// Garmin Connect app settings (resources-mip/settings/settings.xml).
module PiSettings {
    const THEMES = [Rez.Strings.ThemeNegative, Rez.Strings.ThemePaper,
                    Rez.Strings.ThemeOcean, Rez.Strings.ThemeMono,
                    Rez.Strings.ThemeBW];
    const ORDERS = [Rez.Strings.Order0, Rez.Strings.Order1,
                    Rez.Strings.Order2, Rez.Strings.Order3];

    function get(key) {
        var v = Props.getValue(key);
        return v == null ? 0 : v;
    }

    function label(list, i) {
        if (i < 0 || i >= list.size()) {
            i = 0;
        }
        return Ui.loadResource(list[i]);
    }
}

class SettingsMenu extends Ui.Menu2 {

    function initialize() {
        Menu2.initialize({ :title => Rez.Strings.AppName });
        addItem(new Ui.MenuItem(Rez.Strings.ThemeTitle,
                PiSettings.label(PiSettings.THEMES, PiSettings.get("theme")), :theme, null));
        addItem(new Ui.MenuItem(Rez.Strings.OrderTitle,
                PiSettings.label(PiSettings.ORDERS, PiSettings.get("order")), :order, null));
        var live = Props.getValue("liveSec");
        addItem(new Ui.ToggleMenuItem(Rez.Strings.LiveSecTitle, Rez.Strings.LiveSecSub,
                :liveSec, live == null ? true : live, null));
    }
}

class SettingsMenuDelegate extends Ui.Menu2InputDelegate {

    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item) {
        var id = item.getId();
        if (id == :liveSec) {
            Props.setValue("liveSec", (item as Ui.ToggleMenuItem).isEnabled());
        } else if (id == :theme) {
            pushChoice(item, "theme", Rez.Strings.ThemeTitle, PiSettings.THEMES);
        } else if (id == :order) {
            pushChoice(item, "order", Rez.Strings.OrderTitle, PiSettings.ORDERS);
        }
    }

    hidden function pushChoice(parent, key, title, list) {
        var menu = new Ui.Menu2({ :title => title, :focus => PiSettings.get(key) });
        for (var i = 0; i < list.size(); i++) {
            menu.addItem(new Ui.MenuItem(list[i], null, i, null));
        }
        Ui.pushView(menu, new ChoiceDelegate(parent, key, list), Ui.SLIDE_LEFT);
    }

    function onBack() {
        Ui.popView(Ui.SLIDE_RIGHT);
    }
}

class ChoiceDelegate extends Ui.Menu2InputDelegate {

    hidden var parent;
    hidden var key;
    hidden var list;

    function initialize(p, k, l) {
        Menu2InputDelegate.initialize();
        parent = p;
        key = k;
        list = l;
    }

    function onSelect(item) {
        var i = item.getId();
        Props.setValue(key, i);
        parent.setSubLabel(PiSettings.label(list, i));
        Ui.popView(Ui.SLIDE_RIGHT);
    }
}
