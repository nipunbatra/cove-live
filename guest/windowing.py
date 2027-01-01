"""Keep the Cove menu and Dock available while Linux apps are maximized."""
from pathlib import Path
import xml.etree.ElementTree as ET


def configure(tree, ns):
    theme=tree.find(f"{{{ns}}}theme")
    theme.find(f"{{{ns}}}name").text="Cove"
    theme.find(f"{{{ns}}}titleLayout").text="CIML"
    for font in theme.findall(f"{{{ns}}}font"):
        font.find(f"{{{ns}}}name").text="Inter"
        font.find(f"{{{ns}}}size").text="10"
    for edge, value in [('top','33'), ('bottom','90')]:
        tree.find(f"{{{ns}}}margins/{{{ns}}}"+edge).text=value
    rules=tree.find(f"{{{ns}}}applications")
    for name in ('bar','dock','menu','toast','controls','widget'):
        panel=ET.SubElement(rules,'application',{'class':'Cove-'+name})
        for field,value in [('decor','no'),('focus','no'),('skip_pager','yes'),('skip_taskbar','yes'),
                            ('layer','below' if name=='widget' else 'above'),('desktop','all')]:
            ET.SubElement(panel,field).text=value
        if name=='widget':
            anchor=ET.SubElement(panel,'position',force='yes')
            ET.SubElement(anchor,'x').text='28'
            ET.SubElement(anchor,'y').text='28'
    for name in ('files','settings','software','launcher','notifications','terminal','editor','preview','calendar','calc','monitor','overview','gallery'):
        rule=ET.SubElement(rules,'application',{'class':'Cove-'+name})
        if name in ('files','settings','software','launcher','overview','terminal','editor','preview','notifications','calendar','calc','monitor'):
            ET.SubElement(rule,'decor').text='no'
        pos=ET.SubElement(rule,'position',force='yes')
        for axis in 'xy': ET.SubElement(pos,axis).text='center'
    keyboard=tree.find(f"{{{ns}}}keyboard")
    for old in list(keyboard):
        if old.get('key','').lower()=='c-a-o': keyboard.remove(old)
    reader=ET.SubElement(keyboard,'keybind',key='C-A-o')
    ET.SubElement(ET.SubElement(reader,'action',name='Execute'),'command').text='python3 -B /opt/cove/native/access.py'
    desktops=tree.find(f"{{{ns}}}desktops")
    desktops.find(f"{{{ns}}}number").text="4"
    for index in range(1,5):
        for combo,operation in [('C-A-','GoToDesktop'),('C-A-S-','SendToDesktop')]:
            key=combo+str(index)
            for old in list(keyboard):
                if old.get('key','').lower()==key.lower(): keyboard.remove(old)
            binding=ET.SubElement(keyboard,'keybind',key=key)
            action=ET.SubElement(binding,'action',name=operation)
            ET.SubElement(action,'to').text=str(index)
    for direction in ('Left','Right','Up','Down'):
        combo='C-A-'+direction
        for old in list(keyboard):
            if old.get('key','').lower()==combo.lower():
                keyboard.remove(old)
        binding=ET.SubElement(keyboard,'keybind',key=combo)
        cond=ET.SubElement(binding,'action',name='If')
        ET.SubElement(ET.SubElement(cond,'query'),'title').text='Cove Live · Linux workspace*'
        native=ET.SubElement(cond,'else')
        if direction in ('Up','Down'):
            ET.SubElement(native,'action',name='ToggleMaximize' if direction=='Up' else 'Iconify')
        else:
            ET.SubElement(native,'action',name='Unmaximize')
            move=ET.SubElement(native,'action',name='MoveResizeTo')
            for field,value in [('x','0' if direction=='Left' else '-0'),('y','0'),('width','50%'),('height','100%')]:
                ET.SubElement(move,field).text=value


def install():
    path=Path('/usr/share/themes/Cove/openbox-3')
    path.mkdir(parents=True, exist_ok=True)
    (path/'themerc').write_bytes(Path('/opt/cove/themerc').read_bytes())
    # Openbox title buttons are 1-bit X11 bitmaps. Draw three 13px controls.
    for name in ('close','iconify','max'):
        data=[]
        circles=[]
        for y in range(-6,7):
            bits=solid=0
            for x in range(-6,7):
                mark=(abs(x)==abs(y) and abs(x)<=3 if name=='close' else
                      (y==0 and abs(x)<=3) or (name=='max' and x==0 and abs(y)<=3))
                if x*x+y*y<=40: solid |= 1<<(x+6)
                if x*x+y*y<=40 and not mark:
                    bits |= 1<<(x+6)
            data += [f'0x{bits&255:02x}', f'0x{bits>>8:02x}']
            circles += [f'0x{solid&255:02x}', f'0x{solid>>8:02x}']
        for suffix,mask in [('',circles),('_hover',data),('_pressed',data)]:
            (path/(name+suffix+'.xbm')).write_text('#define icon_width 13\n#define icon_height 13\nstatic unsigned char icon_bits[] = {\n    '+', '.join(mask)+' };\n')
    import shutil
    dark=path.parents[1]/'CoveNight/openbox-3'
    shutil.copytree(path,dark,dirs_exist_ok=True)
    theme=(path/'themerc').read_text()
    for before,after in [('eeeff2','2c2e34'),('f8f8fa','3c3e45'),('262832','eff1f5'),('818690','bbbfc6'),('89909b','535559'),('bcc1c7','46484b'),('d5d8dc','1e1f23'),('fafafd','303239'),('f4f5f7','282a2e')]:
        theme=theme.replace('#'+before,'#'+after)
    (dark/'themerc').write_text(theme)


def apply(dark):
    """Regenerate the session copy only. Keep the system config untouched."""
    from native.core import CONFIG,atomic
    config=Path('/etc/xdg/openbox/rc.xml').read_text()
    if dark: config=config.replace('<name>Cove</name>','<name>CoveNight</name>',1)
    atomic(CONFIG/'windows.xml',config)


if __name__=='__main__':
    from native.core import read_settings
    apply(read_settings()[30])
