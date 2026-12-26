"""Enable the preferred terminal shortcut in new Kasm XFCE profiles."""

import os
from pathlib import Path
from xml.etree import ElementTree

# KasmOS has KDE Plasma instead. features/kasmos sets the shortcut there.
if os.environ.get("START_DE") == "kde5":
    raise SystemExit

profile = Path("/home/kasm-default-profile")
shortcuts = profile / ".config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
tree = ElementTree.parse(shortcuts)
commands = tree.find("./property[@name='commands']/property[@name='custom']")
if commands is None:
    raise SystemExit("Missing XFCE custom command bindings in the Kasm default profile")

key = "<Primary><Alt>t"
if commands.find(f"property[@name='{key}']") is None:
    ElementTree.SubElement(commands, "property", name=key, type="string", value="exo-open --launch TerminalEmulator")
    tree.write(shortcuts, encoding="UTF-8", xml_declaration=True)
