"""Record the README animations from the real viewer (served at http://localhost:8765).

  python tools/capture_readme.py            -> docs/img/*.gif and *.png

Uses the Chrome installed on the machine through Playwright (pip install playwright; no browser download).
The teacher's commentary is hidden while recording: it belongs to the teacher and is not part of the public licence.
"""
import os
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

URL = os.environ.get('VIEWER_URL', 'http://localhost:8765/')
OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'img')
FF = shutil.which('ffmpeg') or 'ffmpeg'
HIDE = '.card:not(.ai):not(.kp){display:none!important}'   # teacher text cards; AI and key point cards stay

# page helpers: client coordinates of a board point, and opening a group by name
JS = r"""
window.__pt = (c, r) => { const rc = cv.getBoundingClientRect(), V = Vnow, span = Math.max(V.x1 - V.x0, V.y1 - V.y0),
  m = cv.width / (span + PADT), k = rc.width / cv.width; return [rc.left + (m * PADO + (c - V.x0) * m) * k, rc.top + (m * PADO + (r - V.y0) * m) * k]; };
window.__open = n => { const c = LIB.find(c => c.name === n); if (!c) throw new Error('no group ' + n + ' of ' + LIB.length); open_(c); };
true;
"""


def snap(page, path):
    print('.', end='', flush=True)
    assert page.evaluate("![...document.querySelectorAll('#cm .card h5')].some(h => h.textContent.includes('老师') && h.offsetParent)"), 'teacher text visible'
    page.screenshot(path=path, timeout=10000)


class Rec:
    def __init__(self, page, name):
        self.page, self.name, self.dir, self.n = page, name, tempfile.mkdtemp(), 0

    def shot(self, hold=1):
        for _ in range(hold):   # hold = how many frames this state stays on screen
            snap(self.page, os.path.join(self.dir, '%04d.png' % self.n))
            self.n += 1

    def gif(self, fps=2, width=900):
        out = os.path.join(OUT, self.name + '.gif')
        src = os.path.join(self.dir, '%04d.png')
        flt = 'fps=%d,scale=%d:-1:flags=lanczos' % (fps, width)
        subprocess.run([FF, '-v', 'error', '-y', '-framerate', str(fps), '-i', src, '-vf',
                        flt + ',split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', out], check=True)
        shutil.rmtree(self.dir, ignore_errors=True)
        print(out, os.path.getsize(out) // 1024, 'KB')


def ready(page):
    # the page may reload itself (service worker update), so the helpers and the hiding style are injected again per scene
    page.wait_for_function('window.LIB && LIB.length > 0')
    if not page.evaluate('!!window.__open'):
        page.add_style_tag(content=HIDE)
        page.evaluate(JS)


def click_var(page, text):
    page.locator('#vars button', has_text=text).first.click()
    page.wait_for_timeout(250)


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', args=['--disable-gpu', '--use-gl=swiftshader'])   # the AMD iGPU crashes the headless GPU process
        page = b.new_context(viewport={'width': 1360, 'height': 820}, service_workers='block').new_page()   # no service worker: it reloads the page on update and drops the injected style
        page.goto(URL)
        page.wait_for_function('window.LIB && LIB.length > 0')
        page.add_style_tag(content=HIDE)
        page.evaluate(JS)

        # 1. browse a named variation tree: start position -> 点三三 -> moves
        ready(page)
        print('scene browse', flush=True); r = Rec(page, 'browse')
        page.evaluate("n => { __open(n); }", '星位-点三三')
        r.shot(3)
        click_var(page, '【星位】'); r.shot(3)
        click_var(page, '【点三三】'); r.shot(3)
        for _ in range(6):
            page.keyboard.press('ArrowRight'); page.wait_for_timeout(200); r.shot(2)
        r.gif()

        # 2. hover the teacher's branches (blue numbered rings) to preview each line
        ready(page)
        print('scene branches', flush=True); r = Rec(page, 'branches')
        page.evaluate("n => { __open(n); go(cur.c[0]); }", '小目-小飞挂-一间低夹')
        r.shot(3)
        pts = page.evaluate("hitP.slice(0,4).map(h=>__pt(h.q[0],h.q[1]))")
        for x, y in pts:
            page.mouse.move(x, y); page.wait_for_timeout(300); r.shot(4)
        page.mouse.move(5, 5); r.shot(2)
        r.gif()

        # 3. AI local candidates: hover one to see its line, numbers = points behind the local best
        ready(page)
        print('scene ai', flush=True); r = Rec(page, 'ai')
        page.evaluate("n => { __open(n); go(cur.c[0]); }", '星位-小飞挂-三间低夹')
        r.shot(3)
        pts = page.evaluate("candPts.slice(0,3).map(c=>__pt(c.q[0],c.q[1]))")
        for x, y in pts:
            page.mouse.move(x, y); page.wait_for_timeout(300); r.shot(4)
        page.mouse.move(5, 5); r.shot(2)
        r.gif()

        # 4. training mode
        ready(page)
        print('scene quiz', flush=True); r = Rec(page, 'quiz')
        page.evaluate("n => { __open(n); }", '小目-高挂-一间低夹')
        r.shot(2)
        page.get_by_role('button', name='训练').first.click(); page.wait_for_timeout(500); r.shot(4)
        pts = page.evaluate("hitP.length?[__pt(hitP[0].q[0],hitP[0].q[1])]:[]")
        for x, y in pts:
            page.mouse.click(x, y); page.wait_for_timeout(500); r.shot(4)
        r.gif()

        # 5. still images: desktop overview and phone layout
        page.evaluate("n => { __open(n); go(cur.c[0]); }", '星位-点三三')
        snap(page, os.path.join(OUT, 'desktop.png'))
        ph = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block').new_page()
        ph.goto(URL); ph.wait_for_function('window.LIB && LIB.length > 0'); ph.add_style_tag(content=HIDE); ph.evaluate(JS)
        ph.evaluate("n => { __open(n); go(cur.c[0]); }", '星位-点三三'); ph.wait_for_timeout(400)
        snap(ph, os.path.join(OUT, 'phone.png'))
        b.close()


if __name__ == '__main__':
    main()
