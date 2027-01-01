"""Build the guest desktop from the original Cove HTML."""
from pathlib import Path
import xml.etree.ElementTree as ET
from overlay import integrate
p=Path("/opt/cove/Cove.html")
p.write_text(integrate(p.read_text()))
rc=Path("/etc/xdg/openbox/rc.xml")
ns="http://openbox.org/3.4/rc"
ET.register_namespace("",ns)
tree=ET.parse(rc)
k=tree.find(f"{{{ns}}}keyboard")
for shortcut, command in [("C-A-t","cove-terminal"),("C-A-e","cove-files"),("C-A-s","cove-settings"),("C-A-space","cove"),("F9","cove-launcher"),("F8","cove-overview"),("C-space","cove-launcher"),("C-A-n","cove-notifications"),("C-A-d","cove-editor"),("C-A-m","cove-monitor"),("C-A-k","cove-calc"),("C-A-y","cove-calendar")]:
    for old in list(k):
        if old.get("key","").lower()==shortcut.lower(): k.remove(old)
    key=ET.SubElement(k,"keybind",key=shortcut)
    action=ET.SubElement(key,"action",name="ShowMenu" if command=="cove" else "Execute")
    ET.SubElement(action,"menu" if command=="cove" else "command").text=command
ET.SubElement(tree.find(f"{{{ns}}}menu"),"file").text="/opt/cove/menu.xml"
import windowing
windowing.configure(tree,ns)
windowing.install()
tree.write(rc,encoding="utf-8",xml_declaration=True)
