from fontTools.ttLib import TTFont
import glob
for f in glob.glob('fonts/*.ttf'):
    t=TTFont(f)
    for c in t['cmap'].tables:
        if c.isUnicode() and 0x2018 in c.cmap: c.cmap[0x2bb]=c.cmap[0x2018]
    t.save(f)
