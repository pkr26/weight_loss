"""Independent sRGB token contrast arithmetic for the rendered timer."""
from pathlib import Path
import re

source = Path('/Users/tim/Desktop/zero/weight_loss/frontend/Packages/ProductDesign/Sources/DesignSystem/DesignColor.swift').read_text()
pattern = re.compile(r'case \(\.(\w+), \.(light|dark)\): hex = 0x([0-9A-Fa-f]{6})')
swatches = {(name, appearance): rgb for name, appearance, rgb in pattern.findall(source)}
def luminance(hex_rgb):
    channels = [int(hex_rgb[i:i+2], 16) / 255 for i in (0, 2, 4)]
    def linear(value): return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4
    return sum(weight * linear(value) for weight, value in zip((.2126, .7152, .0722), channels))
def contrast(a, b):
    first, second = luminance(a), luminance(b)
    return (max(first, second) + .05) / (min(first, second) + .05)
for appearance in ('light', 'dark'):
    for foreground, background in (('textPrimary', 'background'), ('textPrimary', 'surface'),
                                   ('textSecondary', 'surface'), ('onAccent', 'accent')):
        ratio = contrast(swatches[foreground, appearance], swatches[background, appearance])
        print(appearance, foreground, background, f'{ratio:.3f}')
        assert ratio >= 4.5
print('INDEPENDENT_OPAQUE_TOKEN_CONTRAST_AT_LEAST_4_5')
