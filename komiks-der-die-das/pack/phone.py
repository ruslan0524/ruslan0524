"""Put input/screenshot.png on the blank phone screen of input/frame4.jpg -> assets/frame4_phone.png (1080x1920)."""
import cv2, numpy as np, os
D = os.path.dirname(os.path.abspath(__file__)) + '/'
W, H, K = 1080, 1920, 2
src = cv2.imread(D + 'input/frame4.jpg')
im = cv2.resize(src, (W * K, H * K), interpolation=cv2.INTER_LANCZOS4)
# the blank screen: the bright area joined to its centre (notch, frame and thumbs stay outside)
g = im.min(axis=2); bright = (g > 178).astype(np.uint8)
n, lab = cv2.connectedComponents(bright)
m = (lab == lab[int(1000 * K), int(590 * K)]).astype(np.uint8)
cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
c = max(cs, key=cv2.contourArea); m = cv2.drawContours(np.zeros_like(m), [c], -1, 1, -1)
c = c[:, 0].astype(float)
x0, y0 = c.min(0); x1, y1 = c.max(0); h, w = y1 - y0, x1 - x0; print('screen', x0 / K, y0 / K, x1 / K, y1 / K)
def line(p):
    vx, vy, x, y = cv2.fitLine(p.astype(np.float32), cv2.DIST_HUBER, 0, .01, .01).ravel(); return np.cross([x, y, 1], [x + vx, y + vy, 1])
rows = {}
for x, y in c: rows.setdefault(int(y), []).append(x)
ys = [y for y in rows if y0 + .2 * h < y < y0 + .8 * h]
L = line(np.array([[min(rows[y]), y] for y in ys])); R = line(np.array([[max(rows[y]), y] for y in ys]))
cols = {}
for x, y in c: cols.setdefault(int(x), []).append(y)
xs = sorted(cols)
bot = np.array([[x, max(cols[x])] for x in xs if x0 + .15 * w < x < x0 + .62 * w])
top = np.array([[x, min(cols[x])] for x in xs if x0 + .33 * w < x < x0 + .44 * w] + [[x, min(cols[x])] for x in xs if x0 + .88 * w < x < x0 + .93 * w])
T, B = line(top), line(bot)
X = lambda a, b: (lambda p: p[:2] / p[2])(np.cross(a, b))
q = np.float32([X(L, T), X(R, T), X(R, B), X(L, B)]); print('corners', (q / K).round(1).tolist())
s = cv2.imread(D + 'input/screenshot.png'); sh, sw = s.shape[:2]
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]]), q)
f = min(1, np.linalg.norm(q[1] - q[0]) / sw); s = cv2.GaussianBlur(s, (0, 0), max(.01, .35 / f))
wp = cv2.warpPerspective(s, M, (W * K, H * K), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(float)
base = cv2.GaussianBlur(im, (0, 0), 3).astype(float)
lit = wp * (0.72 + 0.28 * base / 255)                      # a little of the violet glow of the drawn screen
a = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3))).astype(float), (0, 0), 1.2)[..., None]
out = im * (1 - a) + lit * a
cv2.imwrite(D + 'assets/frame4_phone.png', cv2.resize(out.clip(0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA))
