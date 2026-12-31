from fontTools.ttLib import TTFont
import glob
for n in ['comic-neue-latin-700-normal','comic-neue-latin-700-italic','bangers-latin-400-normal','balsamiq-sans-latin-700-normal','balsamiq-sans-latin-700-italic']:
    t=TTFont(glob.glob(f'fonts/node_modules/@fontsource/*/files/{n}.woff2')[0]); c=t.getBestCmap(); t.flavor=None; t.save(f'fonts/{n}.ttf'); print(n,[hex(x) for x in (0x2bb,0x2018,0x2019,0xab,0x2026) if x not in c])
