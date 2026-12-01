from pathlib import Path
import re
root=Path('/tmp/p1-design-independent.9kPCeL')
doc=(root/'docs/product-and-design.md').read_text();source=(root/'ProductDesign/Sources/DesignSystem/DesignColor.swift').read_text()
docs={m.group(1):(m.group(2).lower(),m.group(3).lower()) for m in re.finditer(r'^\|\s*(\w+)\s*\|\s*#([A-Fa-f0-9]{6})\s*\|\s*#([A-Fa-f0-9]{6})\s*\|',doc,re.M)}
code={(m.group(1),m.group(2)):m.group(3).lower() for m in re.finditer(r'case \(\.(\w+), \.(light|dark)\): hex = 0x([A-Fa-f0-9]{6})',source)}
assert len(docs)==11 and len(code)==22
for token,(light,dark) in docs.items():
 assert code[token,'light']==light and code[token,'dark']==dark, token
print('All 22 implemented swatches equal the 11 documented token pairs')
def luminance(color):
 c=[int(color[i:i+2],16)/255 for i in (0,2,4)]
 c=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in c]
 return 0.2126*c[0]+0.7152*c[1]+0.0722*c[2]
pairs=[('textPrimary','background'),('textSecondary','background'),('textPrimary','surface'),('textSecondary','surface'),('onAccent','accent'),('textPrimary','accentSubtle'),('textSecondary','accentSubtle')]
for fg,bg in pairs:
 ratios=[]
 for mode in ('light','dark'):
  a,b=luminance(code[fg,mode]),luminance(code[bg,mode]);r=(max(a,b)+0.05)/(min(a,b)+0.05);assert r>=4.5;ratios.append(r)
 print(f'{fg} on {bg}: light {ratios[0]:.4f}, dark {ratios[1]:.4f}')
