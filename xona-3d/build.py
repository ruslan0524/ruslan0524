"""Living room from a reference photo. Writes room.sculta (Sculta-Pipe, Z-up, metres).
x: left(-3) windows -> right(+3) TV wall; y: 0 viewer side -> 6.5 back wall."""
import math, random
random.seed(5)
out = []
f = lambda v: f"{v:.3f}".rstrip('0').rstrip('.') if isinstance(v, float) else str(v)
def t(p): return "(" + ",".join(f(float(a)) for a in p) + ")"
MATS = {
 'wall':((.91,.885,.84),.9), 'trim':((.97,.96,.94),.6), 'oakA':((.74,.55,.33),.45), 'oakB':((.68,.49,.29),.45), 'oakC':((.78,.60,.37),.45),
 'sofa':((.72,.70,.67),.95), 'sofaD':((.66,.64,.61),.95), 'pillow':((.74,.69,.60),.95), 'throw':((.85,.81,.73),.95), 'wood':((.72,.52,.31),.5),
 'woodD':((.58,.41,.25),.55), 'rug':((.68,.61,.50),1.0), 'cream':((.90,.87,.80),.7), 'ceramic':((.80,.73,.62),.35), 'white':((.95,.95,.93),.5),
 'black':((.04,.04,.045),.25), 'metal':((.12,.11,.10),.4), 'terra':((.68,.40,.27),.8), 'soil':((.20,.14,.09),1.0), 'leaf':((.16,.33,.12),.55),
 'stem':((.33,.24,.14),.9), 'fabric':((.80,.76,.68),.95), 'taupe':((.62,.54,.44),.6), 'brown':((.45,.30,.20),.5), 'grey':((.55,.55,.53),.6),
}
def mat(n, extra=''):
    if n == 'glass': return 'mat("glass", color=(0.82,0.9,0.95), alpha=0.18, roughness=0.05)'
    if n == 'sheer': return 'mat("sheer", color=(0.95,0.92,0.86), alpha=0.72, roughness=1.0, double_sided=true)'
    if n == 'sky': return 'mat("sky", color=(0.9,0.93,0.96), emissive=(0.85,0.9,0.95), roughness=1.0)'
    if n == 'glow': return 'mat("glow", color=(0.98,0.9,0.74), emissive=(0.55,0.42,0.22), roughness=0.8)'
    c, r = MATS[n]; return f'mat("{n}", color={t(c)}, roughness={r})'
def part(name, items, m, post=''):
    items = items if isinstance(items, list) else [items]
    for k in range(0, len(items), 200):
        chunk = items[k:k+200]; nm = name if len(items) <= 200 else f"{name}_{k//200}"
        body = chunk[0] if len(chunk) == 1 else "union([" + ", ".join(chunk) + "])"
        out.append(f"{nm} = {body}{post} | {mat(m)}")
def box(x0,x1,y0,y1,z0,z1): return f"box({f(float(x1-x0))},{f(float(y1-y0))},{f(float(z1-z0))}, at={t(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))})"
def cyl(x,y,z0,z1,r,segs=32): return f"cyl({f(float(r))},{f(float(z1-z0))},segs={segs}, at={t((x,y,(z0+z1)/2))})"
def soft(x0,x1,y0,y1,z0,z1,w=.05): return f"({box(x0,x1,y0,y1,z0,z1)} | bevel(all,{f(float(w))},segs=3))"
def rod(pts, r): return "tube([" + ",".join(t(p) for p in pts) + f"], r={f(float(r))})"
def rev(x,y,profile,segs=32): return f"(revolve([{','.join(t(p) for p in profile)}], segs={segs}) | move({f(float(x))},{f(float(y))},0))"
def vase(x,y,z,s=1.0): return rev(x,y,[(0,z),(.05*s,z),(.085*s,z+.07*s),(.075*s,z+.14*s),(.035*s,z+.18*s),(.045*s,z+.21*s),(0,z+.21*s)])
def bowl(x,y,z,s=1.0): return rev(x,y,[(0,z),(.05*s,z),(.085*s,z+.055*s),(.072*s,z+.055*s),(.045*s,z+.018*s),(0,z+.018*s)])

# ---------- floor: herringbone oak
L, W = .6, .12; c = math.cos(math.radians(45))
planks = {'oakA':[], 'oakB':[], 'oakC':[]}
for i in range(-14, 15):
    for k in range(-90, 91):
        ox, oy = k*W + i*L, k*W - i*L
        for (cx, cy, ang) in ((ox+L/2, oy+W/2, 0), (ox+L+W/2, oy+W-L/2, 90)):
            x, y = cx*c - cy*c, cx*c + cy*c + 3.25
            if -3.3 < x < 3.3 and -.3 < y < 6.8:
                planks[random.choice(list(planks))].append(f"box({L-.004},{W-.004},0.03, at={t((x,y,-.015))}, rot=(0,0,{ang+45}))")
for n, lst in planks.items():
    part('floor_'+n, lst, n, f" | intersect({box(-3,3,0,6.5,-.1,.05)})")
part('subfloor', box(-3.1,3.1,0,6.6,-.08,-.028), 'oakB')

# ---------- walls, openings, trim
H = 3.1; WIN = [1.35, 3.25, 5.15]
out.append(f"wall_left = {box(-3.15,-3,0,6.65,0,H)} | cut(union([{', '.join(box(-3.3,-2.8,y-.58,y+.58,.82,2.62) for y in WIN)}])) | {mat('wall')}")
part('wall_back', box(-3,3.15,6.5,6.65,0,H), 'wall')
out.append(f"wall_right = {box(3,3.15,0,6.5,0,H)} | cut({box(2.8,3.3,4.85,5.85,-.1,2.38)}) | {mat('wall')}")
trim = []
for z0,z1,d in ((H-.07,H,.11),(H-.13,H-.07,.065),(H-.19,H-.13,.03)):
    trim += [box(-3,-3+d,0,6.5,z0,z1), box(-3,3,6.5-d,6.5,z0,z1), box(3-d,3,0,6.5,z0,z1)]
part('cornice', trim, 'trim')
part('skirting', [box(-3,-2.975,0,6.5,0,.11), box(-3,3,6.475,6.5,0,.11), box(2.975,3,0,4.8,0,.11), box(2.975,3,5.9,6.5,0,.11)], 'trim')
part('door_casing', [box(2.95,3.17,4.78,4.85,0,2.45), box(2.95,3.17,5.85,5.92,0,2.45), box(2.95,3.17,4.78,5.92,2.38,2.45)], 'trim')
# hallway behind the doorway
part('hall_floor', box(3.0,4.25,4.6,6.4,-.04,-.001), 'oakB')
part('hall_walls', [box(4.25,4.33,4.6,6.4,0,H), box(3.15,4.33,6.4,6.48,0,H), box(3.15,4.33,4.52,4.6,0,H)], 'wall')
part('hall_door', [box(4.2,4.25,5.0,5.85,0,2.2)], 'white'); part('hall_handle', f"sphere(0.035, at=(4.17,5.12,1.02))", 'metal')

# ---------- windows, sills, radiators, curtains
frames, glass, sills, rads, rods, sheer = [], [], [], [], [], []
for y in WIN:
    a, b = y-.58, y+.58
    frames += [box(-3.1,-3.03,a,a+.07,.82,2.62), box(-3.1,-3.03,b-.07,b,.82,2.62), box(-3.1,-3.03,a,b,.82,.90), box(-3.1,-3.03,a,b,2.54,2.62),
               box(-3.095,-3.035,y-.04,y+.04,.9,2.54), box(-3.09,-3.04,a+.07,b-.07,2.02,2.08)]
    glass.append(box(-3.072,-3.062,a+.07,b-.07,.9,2.54))
    sills.append(box(-3.02,-2.82,a-.06,b+.06,.77,.82))
    rads += [box(-2.985,-2.91,y-.48+i*.08,y-.48+i*.08+.05,.14,.66) for i in range(12)] + [box(-2.975,-2.93,y-.49,y+.45,.2,.24), box(-2.975,-2.93,y-.49,y+.45,.56,.6)]
    rods.append(f"cyl(0.016,1.75,axis=y, at={t((-2.86,y,2.76))})")
    for side in (-1, 1):
        cy = y + side*.66
        rows = []
        for z, sq in ((2.75,.8),(1.5,.92),(.02,1.0)):
            rows.append("[" + ",".join(t((-2.84 + .042*math.sin(j*1.75) , cy + (j/16-.5)*.42*sq, z)) for j in range(17)) + "]")
        sheer.append(f"sheet([{','.join(rows)}], t=0.006)")
part('window_frames', frames, 'white'); part('window_glass', glass, 'glass'); part('window_sills', sills, 'trim'); part('radiators', rads, 'white')
part('curtain_rods', rods, 'metal'); part('curtains', sheer, 'sheer')
part('outside_sky', box(-4.3,-4.25,0,6.6,0,3.4), 'sky')
part('outside_house', box(-4.2,-4.1,1.9,4.7,0,2.1), 'cream'); part('outside_roof', box(-4.21,-4.09,1.85,4.75,2.1,2.3), 'terra')
part('outside_windows', [box(-4.11,-4.08,y,y+.26,z,z+.38) for y in (2.1,2.65,3.2,3.75,4.25) for z in (.6,1.3)], 'grey')

# ---------- rug
pts = []
x0,x1,y0,y1,r = -1.85,1.55,.95,5.05,.85
for (cx,cy,a0) in ((x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)):
    pts += [(cx+r*math.cos(math.radians(a0+i*15)), cy+r*math.sin(math.radians(a0+i*15))) for i in range(7)]
part('rug', f"extrude2d([{','.join(t(p) for p in pts)}], 0.001, 0.014)", 'rug')

# ---------- L sofa: back to the windows, chaise at the far end
part('sofa_base', [soft(-2.35,-1.3,1.75,4.75,.14,.34,.03), soft(-1.34,-.15,3.75,4.75,.14,.34,.03)], 'sofaD')
part('sofa_frame', [soft(-2.4,-2.15,1.75,4.75,.3,.78,.07), soft(-2.4,-1.27,1.68,1.95,.14,.66,.08), soft(-2.4,-.1,4.6,4.85,.14,.62,.08)], 'sofa')
part('sofa_seats', [soft(-2.16,-1.27,1.96,2.84,.34,.50,.065), soft(-2.16,-1.27,2.85,3.74,.34,.50,.065), soft(-2.16,-.14,3.75,4.6,.34,.50,.065)], 'sofa')
part('sofa_backs', [f"({soft(-.11,.11,-.43,.43,-.24,.24,.09)} | rot(0,-10,0) | move(-2.02,{f(y)},0.73))" for y in (2.4,3.29,4.15)], 'sofa')
part('sofa_legs', [f"cone(0.025,0.04,0.15, at={t((x,y,.075))})" for x,y in ((-2.3,1.77),(-1.36,1.77),(-2.3,4.75),(-.2,4.75),(-.2,3.82),(-1.36,3.6))], 'wood')
def pillow(x,y,z,rx,ry,rz,s=.4): return f"({soft(-.07,.07,-s/2,s/2,-s/2,s/2,.065)} | rot({rx},{ry},{rz}) | move({f(float(x))},{f(float(y))},{f(float(z))}))"
part('pillows', [pillow(-1.84,2.2,.72,8,-18,6), pillow(-1.77,2.55,.69,-6,-24,-10,.38), pillow(-1.8,4.3,.71,0,-20,-28), pillow(-1.45,4.46,.69,0,-18,-70,.36)], 'pillow')
def drape(path, y0, w, wob):
    rows = []
    for i,(x,z) in enumerate(path):
        rows.append("[" + ",".join(t((x + wob*math.sin(j*1.9+i)*.5, y0 + w*j/8, z + wob*math.sin(j*1.3+i*.7)*.4)) for j in range(9)) + "]")
    return f"sheet([{','.join(rows)}], t=0.012)"
def drapeY(path, x0, w, wob):
    rows = ["[" + ",".join(t((x0 + w*j/8, y + wob*math.sin(j*1.4+i)*.4, z + wob*math.sin(j*1.8+i)*.4)) for j in range(9)) + "]" for i,(y,z) in enumerate(path)]
    return f"sheet([{','.join(rows)}], t=0.012)"
part('throw_arm', drapeY([(2.02,.52),(1.96,.675),(1.82,.685),(1.66,.675),(1.645,.45),(1.64,.18)], -1.85, .55, .022), 'throw')
part('throw_chaise', drape([(-.98,.515),(-.7,.52),(-.4,.515),(-.11,.51),(-.08,.34),(-.07,.2)], 3.82, .48, .022), 'throw')

# ---------- round coffee table and what is on it
cx, cy = -.12, 2.35
part('table_top', f"({cyl(cx,cy,.40,.45,.56,64)} | bevel(top_rim,0.012,segs=2))", 'wood')
legs = [rod([(cx+.3*math.cos(a), cy+.3*math.sin(a), .41), (cx+.44*math.cos(a), cy+.44*math.sin(a), .02)], .028) for a in [math.radians(v) for v in (35,145,215,325)]]
legs += [rod([(cx+.38*math.cos(math.radians(a)), cy+.38*math.sin(math.radians(a)), .16), (cx+.38*math.cos(math.radians(a+180)), cy+.38*math.sin(math.radians(a+180)), .16)], .016) for a in (35,145)]
part('table_legs', legs, 'wood')
part('table_book', box(cx-.34,cx-.04,cy-.2,cy+.03,.45,.49), 'white'); part('table_book_art', box(cx-.27,cx-.13,cy-.15,cy-.02,.49,.492), 'grey')
part('table_bowl', bowl(cx+.1,cy-.2,.45), 'ceramic'); part('table_cup', rev(cx+.3,cy,[(0,.45),(.045,.45),(.05,.54),(.038,.54),(.036,.47),(0,.47)]), 'taupe')
part('table_lamp_base', vase(cx+.08,cy+.18,.45,1.0), 'ceramic'); part('table_lamp_shade', f"cone(0.15,0.1,0.18, at={t((cx+.08,cy+.18,.75))})", 'glow')

# ---------- armchair (built facing -y, then turned)
def place(items, ang, x, y): return [f"({i} | rot(0,0,{ang}) | move({f(float(x))},{f(float(y))},0))" for i in items]
AX, AY, AA = .55, 4.75, -12
wood = []
for s in (-1,1):
    wood += [rod([(s*.34,-.33,.02),(s*.33,-.31,.60)], .027), rod([(s*.33,.38,.02),(s*.31,.26,.40),(s*.31,.38,.86)], .027), soft(s*.34-.035,s*.34+.035,-.37,.32,.58,.625,.015), box(s*.31-.02,s*.31+.02,-.31,.30,.28,.34)]
wood += [box(-.31,.31,-.33,-.29,.28,.34), box(-.31,.31,.27,.31,.28,.34)]
part('armchair_wood', place(wood, AA, AX, AY), 'wood')
part('armchair_cushions', place([soft(-.29,.29,-.33,.26,.33,.47,.055), f"({soft(-.27,.27,-.07,.07,-.24,.24,.06)} | rot(-13,0,0) | move(0,0.29,0.70))"], AA, AX, AY), 'fabric')

# ---------- bookshelf
bx0,bx1,by0,by1 = .95,1.9,6.16,6.47
shelves = [.09,.48,.87,1.26,1.65,2.02]
part('bookshelf', [box(bx0,bx0+.045,by0,by1,0,2.06), box(bx1-.045,bx1,by0,by1,0,2.06), box(bx0,bx1,by1-.015,by1,.05,2.06)] + [box(bx0+.02,bx1-.02,by0,by1-.01,z,z+.035) for z in shelves], 'wood')
books = {'white':[], 'taupe':[], 'grey':[], 'brown':[]}
for x, z, n in ((1.02,1.685,5),(1.58,1.295,6),(1.02,.905,2)):
    for i in range(n):
        h = .2 + random.random()*.08; books[random.choice(['white','taupe','grey','brown'])].append(box(x+i*.045,x+i*.045+.038,by0+.05,by1-.06,z,z+h))
for x, z in ((1.45,1.685),(1.05,1.295),(1.48,.905),(1.1,.515)):
    for i in range(3): books[['white','grey','taupe'][i]].append(box(x+.01*i,x+.28-.012*i,by0+.04,by1-.07,z+i*.032,z+i*.032+.03))
for n,l in books.items():
    if l: part('books_'+n, l, n)
part('shelf_vases', [vase(1.7,6.28,1.685,1.0), vase(1.12,6.28,1.393,.6), vase(1.1,6.29,.905+.09,.75), vase(1.7,6.28,.515,.8)], 'ceramic')
part('shelf_bowls', [bowl(1.5,6.28,1.78,1.0), bowl(1.75,6.27,.905,.9)], 'brown')
part('shelf_baskets', [soft(1.46,1.82,by0+.01,by1-.04,.125,.40,.035)], 'taupe')

# ---------- floor lamp, art, cabinet
part('floor_lamp', [cyl(-1.25,6.1,0,.025,.17), cyl(-1.25,6.1,.02,1.5,.015)], 'metal'); part('floor_lamp_shade', f"cone(0.23,0.19,0.32, at=(-1.25,6.1,1.62))", 'glow')
part('art_frame', [box(-.42,-.39,6.46,6.5,1.02,2.12), box(.36,.39,6.46,6.5,1.02,2.12), box(-.42,.39,6.46,6.5,1.02,1.05), box(-.42,.39,6.46,6.5,2.09,2.12)], 'wood')
part('art_canvas', box(-.39,.36,6.48,6.5,1.05,2.09), 'white')
part('art_shape_a', box(-.25,.04,6.472,6.481,1.45,1.95), 'cream'); part('art_shape_b', box(-.05,.24,6.468,6.476,1.2,1.62), 'pillow'); part('art_shape_c', f"cyl(0.1,0.008,axis=y, at=(0.1,6.466,1.78))", 'taupe')
part('cabinet', [soft(2.2,2.88,6.05,6.46,.14,.86,.015)], 'cream')
part('cabinet_details', [box(2.535,2.545,6.042,6.06,.17,.83), f"sphere(0.016, at=(2.49,6.035,0.55))", f"sphere(0.016, at=(2.59,6.035,0.55))"], 'taupe')
part('cabinet_legs', [cyl(x,y,0,.15,.02) for x in (2.25,2.83) for y in (6.1,6.4)], 'wood')
part('cabinet_vase', vase(2.36,6.22,.86,1.05), 'white'); part('cabinet_bowl', bowl(2.68,6.22,.86,1.0), 'brown')
part('dry_branches', [rod([(2.36,6.22,1.05),(2.36+dx*.5,6.22+dy*.5,1.25),(2.36+dx,6.22+dy,1.32+.18*random.random())], .005) for dx,dy in [(random.uniform(-.18,.18), random.uniform(-.12,.1)) for _ in range(11)]], 'taupe')

# ---------- TV stand, TV, clock
sx0,sx1 = 2.42,2.9
part('tv_stand', [soft(sx0,sx1,1.95,4.15,.60,.66,.012), box(sx0,sx1,1.97,4.13,.2,.245), box(sx0,sx1,1.97,2.62,.23,.61), box(sx0,sx1,3.48,4.13,.23,.61), box(sx1-.03,sx1,2.6,3.5,.23,.61), box(sx0+.02,sx1-.02,2.6,3.5,.40,.425)], 'wood')
part('tv_stand_fronts', [box(sx0-.012,sx0,2.0,2.59,.26,.58), box(sx0-.012,sx0,3.51,4.10,.26,.58)], 'oakC')
part('tv_stand_legs', [rod([(x,y,.22),(x+dx,y+dy,.0)], .025) for x,y,dx,dy in ((2.5,2.05,-.04,-.04),(2.82,2.05,.03,-.04),(2.5,4.05,-.04,.04),(2.82,4.05,.03,.04))], 'wood')
part('tv', [box(2.66,2.71,2.33,3.77,.74,1.56)], 'black')
part('tv_screen', box(2.652,2.662,2.355,3.745,.765,1.535), 'black')
part('tv_feet', [rod([(2.68,y,.76),(2.56,y,.665)], .012) for y in (2.65,3.45)] + [rod([(2.68,y,.76),(2.8,y,.665)], .012) for y in (2.65,3.45)], 'metal')
part('media_box', box(2.47,2.72,2.85,3.3,.425,.485), 'black')
part('media_books', [box(2.47,2.75,2.78,3.2,.245,.28), box(2.48,2.73,2.8,3.17,.28,.31)], 'white')
part('stand_vase', vase(2.64,2.14,.66,1.35), 'ceramic'); part('stand_cup', rev(2.62,3.96,[(0,.66),(.04,.66),(.045,.74),(0,.74)]), 'taupe')
CY, CZ, R = 2.55, 2.2, .32
part('clock_face', f"cyl({R},0.03,segs=64,axis=x, at=(2.98,{CY},{CZ}))", 'white')
part('clock_rim', f"(torus({R},0.024,segs=64,rings=10) | rot(0,90,0) | move(2.965,{CY},{CZ}))", 'wood')
ticks = [f"({box(-.006,.006,-.006,.006,R-.08 if i%3==0 else R-.06,R-.035)} | rot({i*30},0,0) | move(2.962,{CY},{CZ}))" for i in range(12)]
hands = [f"({box(-.004,.004,-w,w,-.03,l)} | rot({a},0,0) | move({x},{CY},{CZ}))" for w,l,a,x in ((.011,.16,55,2.955),(.007,.24,-60,2.948))]
part('clock_hands', ticks+hands+[f"cyl(0.018,0.03,axis=x, at=(2.95,{CY},{CZ}))"], 'black')

# ---------- fig tree and small sill plants
def leaf(x,y,z,s,yaw,pitch,roll):
    shape = [(0,0),(.35,.22),(.62,.36),(.9,.3),(1.05,0),(.9,-.3),(.62,-.36),(.35,-.22)]
    return f"(extrude2d([{','.join(t((a*s,b*s)) for a,b in shape)}], -0.003, 0.003) | rot({f(float(roll))},{f(float(pitch))},{f(float(yaw))}) | move({f(float(x))},{f(float(y))},{f(float(z))}))"
px, py = -2.3, 1.38
part('plant_pot', rev(px,py,[(0,.03),(.17,.03),(.23,.38),(.25,.38),(.25,.44),(.20,.44),(.19,.38),(0,.38)]), 'terra')
part('plant_saucer', cyl(px,py,0,.035,.22), 'terra'); part('plant_soil', cyl(px,py,.37,.40,.195), 'soil')
trunk = [rod([(px,py,.38),(px+.02,py,.9),(px-.02,py+.01,1.4),(px,py,1.72)], .022)]
leaves = []
for i in range(46):
    z = .98 + .76*i/45; a = i*137.5; d = .04
    ax, ay = px + d*math.cos(math.radians(a)), py + d*math.sin(math.radians(a))
    bxp, byp = px + .14*math.cos(math.radians(a)), py + .14*math.sin(math.radians(a))
    trunk.append(rod([(px,py,z-.05),(bxp,byp,z+.02)], .008))
    leaves.append(leaf(bxp,byp,z+.02, random.uniform(.19,.28), a, random.uniform(-30,15), random.uniform(-35,35)))
part('plant_trunk', trunk, 'stem'); part('plant_leaves', leaves, 'leaf')
for k,(yy,s) in enumerate(((3.0,1.0),(5.4,.9))):
    part(f'sill_pot_{k}', rev(-2.92,yy,[(0,.82),(.05*s,.82),(.075*s,.95*1),(0,.95)]), 'terra')
    part(f'sill_plant_{k}', [leaf(-2.92,yy,.95+.012*(i%5), random.uniform(.09,.15)*s, i*67, -random.uniform(25,75), random.uniform(-30,30)) for i in range(14)], 'leaf')
part('sill_candle', [cyl(-2.91,3.52,.82,.9,.035)], 'white')

open('room.sculta','w').write("\n".join(out)+"\n")
print(len(out), 'parts')
