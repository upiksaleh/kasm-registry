import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export default class {
    enable() {
        Main.panel.statusArea.screenSharing?.container.hide();
    }

    disable() {
        Main.panel.statusArea.screenSharing?.container.show();
    }
}
