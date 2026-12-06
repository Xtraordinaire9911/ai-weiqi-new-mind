"""Walk through the phone layout in the installed Chrome with touch emulation (not a real phone).

  python tools/check_phone.py [--url http://127.0.0.1:8770/] [--shots FOLDER]

Every item of the desktop left panel must be reachable on a phone. Needs Playwright (pip install playwright, no browser
download) and a running viewer (pipeline/serve.py). Service workers are blocked so the files on the server are tested.
"""
import argparse
import os
import sys

from playwright.sync_api import sync_playwright

SIZES = [(360, 800), (393, 873), (412, 915), (873, 393)]
PANEL = ['#langbox .lang', '#tch', '#src', '#q', '#ver', '#list', '#rc summary', '#mdxc']   # what the desktop left panel holds, plus the close button
JS_CUR = "() => ({id: col.id, path: posPath(cur), hash: location.hash, lang: I18N.lang})"
JS_SCROLL = "() => document.documentElement.scrollWidth - innerWidth"
fails = []


def ok(cond, what):
    print(('ok    ' if cond else 'FAIL  ') + what, flush=True)
    if not cond:
        fails.append(what)


def inside(page, sel):   # fully inside the window, and what a finger would hit there belongs to the element
    return page.evaluate("""s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect();
      const h = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
      return r.width > 0 && r.x >= -1 && r.y >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 && !!h && (e.contains(h) || h.contains(e)); }""", sel)


def is_open(page):
    page.wait_for_timeout(450)
    return page.evaluate("() => document.body.classList.contains('mdraw') && getComputedStyle(document.querySelector('aside')).visibility === 'visible'")


def small(page, sel):   # touch targets below 44 px
    return page.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length).filter(e => { const r = e.getBoundingClientRect(); return r.height < 43.5 || r.width < 43.5; }).map(e => e.id || e.textContent.slice(0, 20))", sel)


def ready(page):
    page.wait_for_function("() => window.QZ && typeof cur !== 'undefined' && cur && document.getElementById('mtopb')")


def phone(browser, url, size, lang, shots):
    w, h = size
    tag = '%dx%d %s: ' % (w, h, lang)
    ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, device_scale_factor=2, locale='zh-CN' if lang == 'zh' else 'en-US', service_workers='block')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    shot = lambda n: shots and page.screenshot(path=os.path.join(shots, 'phone-%dx%d-%s-%s.png' % (w, h, lang, n)))
    page.goto('about:blank')
    page.goto(url)
    ready(page)
    gid = page.evaluate("() => LIB.find(c => c.name.includes('点三三') && c.series === '定式大全').id")
    page.goto('about:blank')
    page.goto(url + '#g=' + gid + '&p=0.0.0')   # opened on a position address, the way a shared or remembered link is
    ready(page)
    page.wait_for_timeout(600)
    ok(page.evaluate('I18N.lang') == lang, tag + 'language')
    ok(inside(page, '#mtopb'), tag + 'list button in view without scrolling')
    ok(page.evaluate(JS_SCROLL) <= 0, tag + 'no horizontal scroll')
    ok(page.evaluate("() => cv.getBoundingClientRect().bottom <= document.querySelector('.bar').getBoundingClientRect().top + 1 || innerWidth > innerHeight"), tag + 'board clear of the bar')
    cap = page.inner_text('#capt')
    ok(not cap or ('悬停' not in cap and 'hover' not in cap), tag + 'legend has touch wording')
    for s in ['#info', '#path']:
        page.locator(s).scroll_into_view_if_needed()
        ok(page.locator(s).is_visible(), tag + s + ' shown')
    page.evaluate("() => { scrollTo(0, 99999); document.querySelector('section').scrollTop = 99999; }")
    ok(inside(page, '#mtopb'), tag + 'list button in view after scrolling down')
    page.evaluate("() => { scrollTo(0, 0); document.querySelector('section').scrollTop = 0; }")
    shot('board')
    before = page.evaluate(JS_CUR)

    # open, look at everything, close in every way
    page.tap('#mtopb')
    ok(is_open(page), tag + 'drawer opens')
    for s in PANEL:
        ok(inside(page, s), tag + 'drawer shows ' + s)
    ok(page.evaluate("() => { const r = document.querySelector('aside').getBoundingClientRect(); return r.y <= 0 && r.bottom >= innerHeight; }"), tag + 'drawer is full height')
    ok(page.evaluate("() => { const e = document.querySelector('#list .on'), r = e.getBoundingClientRect(), l = list.getBoundingClientRect(); return e.dataset.id === col.id && r.top >= l.top && r.bottom <= l.bottom + 1; }"), tag + 'current group highlighted and in view')
    ok(page.evaluate("() => list.querySelectorAll('div[data-id]').length === LIB.length"), tag + 'every group listed')
    ok(page.evaluate(JS_SCROLL) <= 0, tag + 'no horizontal scroll with the drawer open')
    ok(page.evaluate("() => { const a = document.querySelector('aside'); return a.scrollWidth <= a.clientWidth && list.scrollWidth <= list.clientWidth; }"), tag + 'drawer fits its width')
    bad = small(page, 'aside button:not(.rcr button), aside select, #q, aside summary, #list div, #mtopb')
    ok(not bad, tag + 'touch targets 44 px %s' % bad)
    shot('drawer')
    page.go_back()
    ok(not is_open(page) and page.evaluate(JS_CUR) == before, tag + 'back button closes, page and position stay')
    page.tap('#mtopb')
    is_open(page)
    page.touchscreen.tap(w - 12, h // 2)
    ok(not is_open(page) and page.evaluate(JS_CUR) == before, tag + 'outside tap closes')
    page.tap('#mtopb')
    is_open(page)
    page.tap('#mdxc')
    ok(not is_open(page) and page.evaluate(JS_CUR) == before, tag + 'close button closes')

    # teacher info, compute, search, filter
    page.tap('#mtopb')
    is_open(page)
    page.tap('#tch summary')
    ok(page.locator('#tch p').first.is_visible(), tag + 'teacher info unfolds')
    page.tap('#tch summary')
    page.tap('#rc summary')
    ok(page.locator('#rcm').is_visible(), tag + 'compute unfolds')
    page.tap('#rc summary')
    n = page.evaluate('LIB.length')
    page.fill('#q', '夹' if lang == 'zh' else 'pincer')
    c1 = page.locator('#list div[data-id]').count()
    ok(0 < c1 < n, tag + 'search narrows the list (%d of %d)' % (c1, n))
    shot('search')
    page.fill('#q', '')
    page.select_option('#src', 'huyaoyu')
    c2 = page.locator('#list div[data-id]').count()
    ok(0 < c2 < n, tag + 'teacher filter (%d)' % c2)
    page.select_option('#src', 'all')
    ok(page.locator('#list .on').count() == 1, tag + 'highlight survives search and filter')
    page.evaluate("() => list.scrollTop = 0")
    page.locator('#list h4').first.tap()
    ok(is_open(page), tag + 'a series heading does not close the drawer')
    item = page.locator('#list div[data-id*="套路研究"]').nth(2)
    want = item.get_attribute('data-id')
    item.scroll_into_view_if_needed()
    item.tap()
    ok(not is_open(page), tag + 'choosing a group closes the drawer')
    c = page.evaluate(JS_CUR)
    ok(c['id'] == want, tag + 'group of another series opened')
    page.wait_for_timeout(300)
    ok(page.evaluate("() => new URLSearchParams(location.hash.slice(1)).get('g') === col.id"), tag + 'address follows the group')
    ok(page.evaluate("() => mtopn.textContent === ti.textContent"), tag + 'top strip names the group')
    page.tap('#b2')
    page.tap('#b2')

    # language switch inside the drawer keeps the position; back afterwards must not land on the old group
    a = page.evaluate(JS_CUR)
    for to in (['en', 'zh'] if lang == 'zh' else ['zh', 'en']):
        page.tap('#mtopb')
        is_open(page)
        with page.expect_navigation(wait_until='load'):
            page.tap('#langbox [data-lang=%s]' % to)
        ready(page)
        page.wait_for_timeout(500)
        b = page.evaluate(JS_CUR)
        ok(b['lang'] == to and (b['id'], b['path'], b['hash']) == (a['id'], a['path'], a['hash']), tag + 'switch to %s keeps the position' % to)
        ok(not is_open(page), tag + 'drawer closed after the switch')
    page.tap('#mtopb')
    is_open(page)
    page.go_back()
    ok(not is_open(page) and page.evaluate(JS_CUR)['id'] == want, tag + 'back still only closes the drawer')

    # the other entries in the "more" sheet
    page.tap('#mmbtn')
    shot('more')
    page.tap('#mdbtn')
    ok(is_open(page), tag + 'more > list opens the drawer')
    page.tap('#mdxc')
    is_open(page)
    page.tap('#mmbtn')
    page.tap('#mcbtn')
    ok(is_open(page) and page.locator('#rcm').is_visible(), tag + 'more > compute opens the drawer at compute')
    page.tap('#mdxc')
    is_open(page)
    touch(page, ctx, gid, tag, shot)
    # training hides the strip and leaving it brings it back
    page.evaluate('QZ.enter()')
    ok(not page.locator('#mtop').is_visible(), tag + 'no strip in training')
    page.tap('[data-a=exit]')
    ok(inside(page, '#mtopb'), tag + 'strip back after training')
    # turning the phone
    page.set_viewport_size({'width': h, 'height': w})
    page.wait_for_timeout(400)
    ok(inside(page, '#mtopb') and page.evaluate(JS_SCROLL) <= 0, tag + 'turned: strip in view')
    ok(page.evaluate("() => (innerWidth > innerHeight) === !!document.querySelector('section > #path')"), tag + 'turned: path moved')
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.wait_for_timeout(400)
    ok(not page.locator('#mtop').count() and page.evaluate("() => !!document.querySelector('main > #path')"), tag + 'widened: desktop again')
    ok(not errs, tag + 'no script errors %s' % errs)
    ctx.close()


JS_PT = "q => { const r = cv.getBoundingClientRect(), V = Vnow, m = r.width / (Math.max(V.x1 - V.x0, V.y1 - V.y0) + PADT); return [r.left + (PADO + q[0] - V.x0) * m, r.top + (PADO + q[1] - V.y0) * m]; }"


def touch(page, ctx, gid, tag, shot):
    """What the legend promises: hold a blue ring or an AI dot, let go, tap to pin, tap again, tap a ring to enter."""
    found = page.evaluate("""gid => { open_(LIB.find(c => c.id === gid)); const st = [tree]; let n; setZoom(NC.ZOOM.FULL);
      while ((n = st.shift())) { go(n); const pl = candPts.find(c => c.pv.length > 1 && !hitP.some(h => h.q[0] === c.q[0] && h.q[1] === c.q[1])); if (pl && hitP.length) return {ai: pl.q, ring: hitP[0].q}; st.push(...n.c); } return null; }""", gid)
    ok(bool(found), tag + 'a node with an AI dot and a ring')
    if not found:
        return
    page.evaluate("() => { scrollTo(0, 0); }")
    cdp = ctx.new_cdp_session(page)

    def hold(q):
        x, y = page.evaluate(JS_PT, q)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        page.wait_for_timeout(600)

    def let_go():
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        page.wait_for_timeout(900)
    tap = lambda q: (page.touchscreen.tap(*page.evaluate(JS_PT, q)), page.wait_for_timeout(700))
    cap = page.inner_text('#capt')
    ok('长按' in cap or 'press and hold' in cap, tag + 'legend explains press and hold')
    node = page.evaluate('posPath(cur)')
    hold(found['ring'])
    ok(page.evaluate("() => !!hoverB && tip.style.display === 'block'"), tag + 'hold on a ring previews the branch')
    ok(page.evaluate("() => { const r = tip.getBoundingClientRect(); tip.style.pointerEvents = 'auto'; const h = document.elementFromPoint(r.x + 5, r.y + 5); tip.style.pointerEvents = 'none'; return tip.contains(h); }"), tag + 'the preview text lies above the board')
    shot('hold')
    let_go()
    ok(page.evaluate('!hoverB') and page.evaluate('posPath(cur)') == node, tag + 'letting go clears it and enters nothing')
    hold(found['ai'])
    ok(page.evaluate('hoverG.length > 0'), tag + 'hold on an AI dot shows its line')
    let_go()
    ok(page.evaluate('!hoverG.length && !ghost.length'), tag + 'letting go clears the line')
    tap(found['ai'])
    ok(page.evaluate('ghost.length > 0 && ghost === pinAI'), tag + 'tap pins the line')
    tap(found['ai'])
    ok(page.evaluate('!ghost.length'), tag + 'second tap unpins it')
    tap(found['ring'])
    ok(page.evaluate('posPath(cur)') != node, tag + 'tap on a ring enters the branch')


def desktop(browser, url, shots):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900}, locale='zh-CN', service_workers='block')
    page = ctx.new_page()
    page.goto(url)
    page.wait_for_function("() => window.QZ && cur && LIB")
    page.wait_for_timeout(500)
    ok(not page.locator('#mtop').count() and not page.locator('#mdx').count(), 'desktop: no phone parts')
    ok(page.evaluate("() => getComputedStyle(document.body).gridTemplateColumns.startsWith('240px')"), 'desktop: three columns')
    ok(page.evaluate("() => { const a = getComputedStyle(document.querySelector('aside')); return a.display === 'block' && a.position === 'static' && a.visibility === 'visible'; }"), 'desktop: left panel as before')
    ok(page.inner_text('#vh') == '变化(↑↓选,→进入)', 'desktop: keyboard wording')
    n = page.evaluate('history.length')
    page.locator('#list div[data-id]').nth(5).click()
    ok(page.evaluate('history.length') == n, 'desktop: choosing a group adds no history entry')
    page.evaluate("() => { const st = [tree]; let n; while ((n = st.shift())) { go(n); if (candPts.length) return; st.push(...n.c); } }")
    ok('悬停' in page.inner_text('#capt'), 'desktop: hover wording')
    if shots:
        page.screenshot(path=os.path.join(shots, 'phone-desktop-1440x900.png'))
    ctx.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8770/')
    ap.add_argument('--shots')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch(channel='chrome')
        for s in SIZES:
            for lg in ('zh', 'en'):
                phone(br, a.url, s, lg, a.shots)
        desktop(br, a.url, a.shots)
        br.close()
    print('%d failed' % len(fails))
    sys.exit(1 if fails else 0)
