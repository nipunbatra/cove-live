"""24-point outline symbols and document types used by the native Files window."""
SYMBOLS={
 30:'M15 5l-7 7 7 7',31:'M9 5l7 7-7 7',32:'M5 11l7-7 7 7M12 4v16',
 33:'M3 4h7v7H3zM14 4h7v7h-7zM3 15h7v6H3zM14 15h7v6h-7z',
 34:'M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5',
 35:'M2 7V6q0-2 2-2h5l3 3h8q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V7zM9 13h6M12 10v6',
 36:'M5 4h14q3 0 3 3v10q0 3-3 3H5q-3 0-3-3V7q0-3 3-3zM6 9l3 3-3 3M12 15h5',
 37:'M21.5 12a9.5 9.5 0 1 1-19 0a9.5 9.5 0 1 1 19 0M7.5 12H8M11.8 12h.4M16 12h.5',
 38:'M17 10a7 7 0 1 1-14 0a7 7 0 1 1 14 0M15 15l6 6',
 39:'M5 12h14M12 5v14',40:'M5 20V5q0-2 2-2h10q2 0 2 2v15l-7-5z',
 41:'M6 19L19 6M13 19l6-6'
}

def vector(code,night=False):
    if code in SYMBOLS:
        color='#e3e6ef' if night else '#3a414f'
        if code in (38,41): color='#9398a3'
        if code==40: color='#1686ff'
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24"><path stroke="{color}" stroke-width="1.9" fill="none" stroke-linecap="round" stroke-linejoin="round" d="{SYMBOLS[code]}"/></svg>'
    colors=['#5591ed','#5174cd','#2da762','#c25792','#8559df','#df4d72','#d85547','#998366']
    paths=['M19 30h21M19 36h21M19 42h14','M24 29l-7 7 7 7M36 29l7 7-7 7M32 26l-5 20',
           'M17 28h26v17H17zM17 34h26M17 40h26M26 28v17','M16 44l9-10 6 7 5-6 8 9M36 28h.5',
           'M24 27l15 9-15 9z','M23 43V29l16-3v14M19 44h3M35 41h3',
           'M19 30h21M19 36h21M19 42h15','M22 28h16v16H22zM30 28v16']
    key=code-8
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
      <path d="M15 5H37L52 20V54Q52 60 46 60H15Q9 60 9 54V11Q9 5 15 5Z" fill="#fff" stroke="#b0b7c3" stroke-width="2"/>
      <path d="M37 5V15Q37 20 42 20H52" fill="#e3e8f2" stroke="#b0b7c3" stroke-width="1.5"/>
      <rect x="5" y="22" width="49" height="29" rx="6" fill="{colors[key]}"/>
      <path d="{paths[key]}" stroke="white" fill="none" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>'''
