// Mobile edition of the viewer: phone and tablet layout, touch equivalents of the hover features, and the https notice for the engine card.
// It only reads and rearranges the page. It has no network code (see tests/privacy.test.js); the service worker lives in sw.js and is registered by pwa.js.
// Desktop (wide landscape windows) keeps the original three columns: every rule below sits inside a media query for the phone and tablet modes.
(function () {
  'use strict';
  const T = function (s) { return window.I18N ? I18N.t.apply(null, arguments) : s; }; // interface language, see i18n.js

  // ---------------------------------------------------------------- layout modes
  // A: stacked, for portrait windows up to 1100 px wide (phones, tablets, foldables): sticky board on top, commentary below, fixed control bar at the bottom.
  // B: side by side, for landscape windows up to 1199 px wide: board on the left (as tall as the window), panel on the right.
  // Everything else (wide landscape) is the original desktop layout.
  const QA = '(orientation:portrait) and (max-width:1100px)';
  const QB = '(orientation:landscape) and (max-width:1199px)';
  const MODE = '(orientation:portrait) and (max-width:1100px),(orientation:landscape) and (max-width:1199px)';

  const css = `
:root{--sat:env(safe-area-inset-top,0px);--sab:env(safe-area-inset-bottom,0px);--sal:env(safe-area-inset-left,0px);--sar:env(safe-area-inset-right,0px);--barh:106px;--toph:48px}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
@supports (height:100dvh){body{height:100dvh}}
.m-only{display:none}
#mtoast{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(var(--barh) + var(--sab) + 12px);z-index:60;max-width:min(92vw,420px);padding:8px 14px;border-radius:18px;background:rgba(20,20,20,.88);color:#fff;font-size:.9rem;line-height:1.4;text-align:center;pointer-events:none;opacity:0;transition:opacity .15s}
#mtoast.on{opacity:1}#mtoast button{pointer-events:auto}
#mtoast.act{pointer-events:auto}
@media ${MODE}{
  /* the bar is two rows tall now (--barh 106px, it was one row of 56px), so the reserve for the text below the board shrinks by the same 50px and the board keeps its old size */
  :root{--bs:min(100vw,calc(100dvh - var(--barh) - var(--sab) - var(--sat) - var(--toph) - 170px),64dvh)}
  main{scrollbar-gutter:auto}
  html{font-size:100%}
  body{font-size:.9375rem;overflow-x:hidden;padding-left:var(--sal);padding-right:var(--sar);min-width:0}
  .m-only{display:inline-flex}
  /* touch targets and the iOS zoom rule */
  button,select,summary,.chip,.t,#path span,#list div{min-height:44px}
  button{min-width:44px;padding:6px 10px}
  input,select,textarea,#rc select,#rc input[type=text],#rc input[type=password],#ep select,#ep textarea{font-size:max(16px,1rem)!important}
  input[type=checkbox]{width:22px;height:22px;vertical-align:middle}
  #list div{display:flex;align-items:center;padding:6px 10px}
  .qz-go,.qz-pill{display:inline-flex;align-items:center;min-height:44px}
  .qz-btns button,.qz-head button{min-height:44px}
  .chip,.t{display:inline-flex;align-items:center;padding:4px 10px;margin:3px 2px}
  .card{font-size:1rem}.card h5{font-size:.8rem}
  #path{flex-wrap:nowrap;overflow-x:auto;font-size:.8rem;padding-bottom:4px;-webkit-overflow-scrolling:touch}#path span{flex:none;display:inline-flex;align-items:center;padding:0 12px}
  #info{font-size:.9rem;padding:2px 8px}
  #ver,#prog,.qz-s,.qz-n,.qz-m,.qz-io,.qz-cap{font-size:.8rem!important}
  footer{font-size:.75rem;padding-bottom:calc(3px + var(--sab))}
  img,canvas,table{max-width:100%}
  section,main,aside{overflow-wrap:anywhere}
  /* the board: no scroll, zoom or text selection while a finger is on it */
  canvas{touch-action:none;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent;width:var(--bs);max-width:100%;max-height:none;cursor:default}
  /* bottom control bar: the desktop buttons as a grid with fixed places, 6 columns by 2 rows. Row 1: home, back 5, back, next, forward 5, end.
     Row 2: zoom out, zoom in, a gap, variations, AI dots, more. The desktop rows dissolve (display:contents); nothing is added, removed or relabelled when the state changes,
     conditional buttons are only dimmed. The zoom pair sits in its own row, far from the step buttons, so a quick double tap on next can never hit it. */
  .bar{overflow-x:auto;scrollbar-width:none}
  .bar::-webkit-scrollbar{display:none}
  .bar{position:fixed;left:0;right:0;bottom:0;z-index:40;margin:0;display:grid;grid-template-columns:repeat(6,minmax(44px,1fr));grid-auto-rows:44px;align-content:start;align-items:stretch;justify-content:stretch;gap:4px;padding:6px max(calc(8px + var(--sar)),calc((100% - 600px) / 2)) calc(6px + var(--sab)) max(calc(8px + var(--sal)),calc((100% - 600px) / 2));background:var(--pn);border-top:1px solid var(--bd);box-shadow:0 -2px 8px rgba(0,0,0,.08)}
  .br{display:contents}
  .bar .sep,#zl{display:none}
  .bar button,.bar button.i,.bar button.s,.bar button.m{width:auto;height:auto;min-width:44px;min-height:44px;padding:4px 2px;font-size:.8rem;display:inline-flex;align-items:center;justify-content:center;text-align:center;white-space:normal;line-height:1.15;overflow:hidden}
  .bar button.i{font-size:1.15rem}
  #bzo{grid-column:1}#bzi{grid-column:2}#mvbtn{grid-column:4}#ba{grid-column:5}#mmbtn{grid-column:6}
  .bar button.on{background:var(--ac);color:#fff;border-color:var(--ac)}
  #hintb{min-height:32px;height:32px}
  #mmore{position:fixed;left:0;right:0;bottom:calc(var(--barh) + var(--sab));z-index:39;display:none;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:6px;padding:10px calc(10px + var(--sar)) 10px calc(10px + var(--sal));background:var(--pn);border-top:1px solid var(--bd);box-shadow:0 -4px 14px rgba(0,0,0,.18);max-height:50dvh;overflow:auto}
  body.mmore #mmore{display:grid}
  #mmore button{display:flex!important;align-items:center;justify-content:center;min-height:48px}
  #mmore button:disabled{opacity:.4} /* the ladder demo stays in its place, dimmed, when the commentary has no ladder */
  /* top strip, always in view: opens the drawer and names the current group */
  #mtop{display:flex;align-items:center;gap:8px;height:var(--toph);padding:2px 8px;background:var(--pn);border-bottom:1px solid var(--bd);z-index:35;cursor:pointer}
  #mtopb{flex:none;max-width:52%;min-height:44px;padding:2px 10px;font-size:.9rem;line-height:1.15;font-weight:600;color:#fff;background:var(--ac);border-color:var(--ac);text-align:left}
  #mtopn{flex:1;min-width:0;font-size:.85rem;line-height:1.25;max-height:2.5em;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}
  body.qz{--toph:0px}body.qz #mtop{display:none} /* training covers the list on the desktop too */
  /* the whole left panel of the desktop (language, search, teachers, list, version, compute) as a full height drawer. Only the list scrolls, so the switches above it and the compute row below stay in view */
  aside{position:fixed;z-index:50;background:var(--pn);max-height:none;top:0;bottom:0;left:0;width:min(calc(100vw - 48px),440px);visibility:hidden;transform:translateX(-105%);transition:transform .2s,visibility 0s .2s;border-right:1px solid var(--bd);box-shadow:6px 0 20px rgba(0,0,0,.25);
    padding:calc(8px + var(--sat)) 10px calc(6px + var(--sab)) calc(10px + var(--sal));display:grid;gap:6px 8px;grid-template-columns:auto minmax(0,1fr);grid-template-rows:auto auto auto auto auto minmax(96px,1fr) auto;
    grid-template-areas:"lang hd" "src q" "tch tch" "ver ver" "prog prog" "list list" "rc rc"}
  #langbox{grid-area:lang}#mdx{grid-area:hd}#src{grid-area:src;max-width:150px}#q{grid-area:q;margin:0!important;min-width:0;min-height:44px}#tch{grid-area:tch;max-height:34dvh;overflow:auto}#ver{grid-area:ver;margin:0!important}#prog{grid-area:prog}#list{grid-area:list}#rc{grid-area:rc}
  #langbox .lang,#tch{margin:0}
  #list{overflow-y:auto;overscroll-behavior:contain;min-height:0}
  #list h4{position:sticky;top:0;z-index:1;margin:0;padding:8px 4px;font-size:.8rem;opacity:1;color:var(--mu);background:var(--pn)}
  #list .on{border-left:4px solid var(--ac);font-weight:600}
  body.mdraw{overflow:hidden}
  body.mdraw aside{visibility:visible;transform:none;transition:transform .2s}
  #mdx{display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:.85rem;line-height:1.2}
  #mdx button{flex:none}
  #mscrim{position:fixed;inset:0;z-index:45;background:rgba(0,0,0,.4);display:none}
  body.mdraw #mscrim{display:block}
  #rc{position:static;margin:0;padding:0;font-size:.9rem;max-height:50dvh;overflow:auto}#rc summary{display:flex;align-items:center;gap:.3em}
  #rc .rcb{gap:8px}#rc .rcr button{font-size:.9rem}
  .mnote{margin:6px 0;padding:6px 10px;border-radius:6px;border:1px solid var(--ac);font-size:.8rem;line-height:1.5;color:var(--fg);background:rgba(224,160,96,.12)}
  #ep table{display:block;overflow-x:auto}
  body.qz #mdbtn{opacity:.4;pointer-events:none}
}
@media ${QA}{
  body{display:flex;flex-direction:column;height:auto;min-height:100dvh;padding-top:var(--sat);padding-bottom:calc(var(--barh) + var(--sab))}
  body.qz{padding-bottom:var(--sab)}
  main{display:contents}
  main>*{flex:none}
  #mtop{position:sticky;top:var(--sat);flex:none}
  canvas{position:sticky;top:calc(var(--sat) + var(--toph));z-index:20;align-self:center;box-shadow:0 0 0 100vmax var(--bg);clip-path:inset(-1px -100vmax -1px -100vmax)}
  #info,#path,#cap{margin-left:8px;margin-right:8px}
  #cap{max-width:none!important;height:auto;visibility:visible} /* below the sticky board nothing above it can move, so the strip need not reserve its height here */
  #cap:not(.on){display:none}
  #capt{overflow-y:visible}
  #qzt,#qzb{max-width:none!important;padding:0 10px}
  body.qz #qzt:not(:empty){margin-top:8px}
  section{flex:1 0 auto;overflow:visible;max-height:none;border-left-width:0;border-top-width:1px;padding:10px 12px}
  #vars{scroll-margin-top:calc(var(--bs) + var(--sat) + var(--toph) + 8px)}
  footer{order:9}
}
@media ${QB}{
  :root{--ft:40px;--bs:calc(100dvh - var(--ft) - var(--sat) - var(--sab))}
  body{grid-template-columns:minmax(0,var(--bs)) minmax(0,1fr);grid-template-rows:minmax(0,1fr) var(--ft);height:100dvh;padding-top:var(--sat)}
  main{padding:0;overflow:hidden;display:flex;flex-direction:column}
  main>*{flex:none}
  canvas{margin:0;width:var(--bs);max-width:100%}
  /* there is no room under the board here: placeStrips() moves the legend, the move line and the path into the panel */
  #mtop{position:fixed;top:var(--sat);left:calc(var(--bs) + var(--sal));right:0;padding-right:calc(8px + var(--sar))}
  #cap{max-width:none!important;height:auto;visibility:visible}#cap:not(.on){display:none}#capt{overflow-y:visible}
  section{padding-top:calc(var(--toph) + 8px);scroll-padding-top:calc(var(--toph) + 4px);padding-bottom:calc(var(--barh) + 12px);max-height:none}
  footer{grid-column:1/-1;height:var(--ft);overflow:auto;padding-bottom:var(--sab)}
  /* the bar is only the right column here (296 px on a 1024x768 tablet): the percentage padding of the portrait rule would refer to the whole window, so both sides are set, and the gap is tight enough for six 44px columns */
  .bar{left:calc(var(--bs) + var(--sal));bottom:calc(var(--ft) + var(--sab) - 0px);gap:3px;padding-left:6px;padding-right:calc(6px + var(--sar))}
  #mmore{left:calc(var(--bs) + var(--sal));bottom:calc(var(--barh) + var(--ft) + var(--sab))}
  body.qzh{grid-template-columns:minmax(0,1fr) minmax(0,300px)}
  body.qzh #qzt,body.qzh #qzb{overflow:auto}
  main{overflow:auto}
  #qzt,#qzb{max-width:none!important}
}
@media (orientation:landscape) and (max-width:700px){.bar{gap:2px;padding-left:4px;padding-right:calc(4px + var(--sar))}}
/* a phone on its side is short: the drawer is wider and packs its switches into two rows, the credit line takes one row */
@media (orientation:landscape) and (max-width:1199px) and (max-height:560px){
  :root{--ft:26px}
  aside{width:min(calc(100vw - 48px),660px);grid-template-columns:auto auto minmax(0,1fr) auto;grid-template-rows:auto auto auto minmax(88px,1fr) auto;grid-template-areas:"lang src q hd" "tch tch tch ver" "prog prog prog prog" "list list list list" "rc rc rc rc"}
  #mdx b,#ti{display:none}#ver{max-width:130px}
}
@media (prefers-reduced-motion:reduce){aside,#mtoast{transition:none!important}}
`;
  const st = document.createElement('style');
  st.id = 'mobile-css';
  st.textContent = css;
  document.head.appendChild(st);

  // ---------------------------------------------------------------- DOM work (after the page exists)
  const $ = id => document.getElementById(id);
  let mq, mqB, built = false;

  function toast(msg, ms) {
    let t = $('mtoast');
    if (!t) { t = document.createElement('div'); t.id = 'mtoast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.textContent = msg; t.className = 'on';
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.className = ''; }, ms || 1800);
  }
  window.mToast = toast;

  function mkBtn(id, label, title) {
    const b = document.createElement('button');
    b.id = id; b.textContent = label; if (title) b.title = title; b.className = 'm-only';
    return b;
  }

  // Phone bar (a 6 by 2 grid, see the css): steps and zoom stay where the desktop has them, "variations" and "more" are added to the second row.
  // Every other button (move numbers, ladder demo, copy SGF, training, the engine panel's button) moves into the "more" sheet.
  const BAR_KEEP = ['b0', 'br5', 'b1', 'b2', 'bf5', 'b3', 'bzo', 'zl', 'bzi', 'mvbtn', 'ba', 'mmbtn'];
  const TOOLS_ROW = ['bn', 'ba', 'bl', 'bk', 'bq', 'bep']; // order of the desktop tools row, used to put the buttons back
  let late = null;
  function build() {
    const bar = document.querySelector('.bar');
    if (!bar || built) return;
    built = true;
    const more = document.createElement('div'); more.id = 'mmore';
    const scrim = document.createElement('div'); scrim.id = 'mscrim';
    const bv = mkBtn('mvbtn', T('变化'), T('跳到变化列表')), bm = mkBtn('mmbtn', T('更多')), bd = mkBtn('mdbtn', T('定式目录')), bc = mkBtn('mcbtn', T('算力'));
    bv.onclick = () => { closeAll(); const v = $('vars'); if (v) v.scrollIntoView({ block: 'start', behavior: 'smooth' }); };
    bm.onclick = () => { document.body.classList.toggle('mmore'); };
    bd.onclick = () => openDrawer(false);
    bc.onclick = () => openDrawer(true);
    scrim.onclick = closeAll;
    Array.from(bar.querySelectorAll('button')).forEach(b => { if (!BAR_KEEP.includes(b.id)) more.appendChild(b); });
    const row2 = $('brt') || bar;
    row2.insertBefore(bv, $('ba') && $('ba').parentNode === row2 ? $('ba') : null); row2.appendChild(bm);
    more.appendChild(bd); more.appendChild(bc);
    if (window.I18N) { const ls = I18N.switcher(); ls.id = 'mlang'; ls.style.gridColumn = '1/-1'; ls.style.justifySelf = 'center'; more.appendChild(ls); } // language switch on the phone too (the drawer has the other one)
    // buttons added later by other modules go into the sheet
    late = new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.nodeType === 1 && n.tagName === 'BUTTON' && !BAR_KEEP.includes(n.id) && bar.contains(n)) more.appendChild(n); })));
    late.observe(bar, { childList: true, subtree: true });
    document.body.appendChild(more); document.body.appendChild(scrim);
    more.addEventListener('click', e => { if (e.target.closest('button') && !/^m(d|c)btn$/.test(e.target.closest('button').id)) document.body.classList.remove('mmore'); });
    // drawer header with a close button
    const as = document.querySelector('aside');
    if (as && !$('mdx')) { const h = document.createElement('div'); h.id = 'mdx'; h.innerHTML = '<b>' + T('定式目录') + '</b>'; const x = document.createElement('button'); x.id = 'mdxc'; x.textContent = '✕'; x.title = T('关闭'); x.setAttribute('aria-label', T('关闭')); x.onclick = closeAll; h.appendChild(x); as.insertBefore(h, as.firstChild); }
    // top strip: the list used to be reachable only through 更多 > 目录, which nobody found
    const top = document.createElement('div'); top.id = 'mtop';
    const tb = document.createElement('button'); tb.id = 'mtopb'; tb.type = 'button'; tb.textContent = '☰ ' + T('定式目录'); tb.setAttribute('aria-controls', 'mside');
    const tn = document.createElement('span'); tn.id = 'mtopn';
    top.append(tb, tn); top.onclick = () => openDrawer(false); if (as) as.id = 'mside';
    document.body.insertBefore(top, document.body.firstChild);
    nameTop();
    bar.setAttribute('role', 'toolbar'); bar.setAttribute('aria-label', T('棋谱控制'));
  }
  function unbuild() {
    const bar = document.querySelector('.bar');
    if (!bar || !built) return;
    built = false; closeAll();
    if (late) { late.disconnect(); late = null; }
    // the tools go back into the desktop row first (while they can still be found), in their original order; unknown late buttons follow
    const row2 = $('brt') || bar, sheet = $('mmore');
    const ml = $('mlang'); if (ml) ml.remove(); // the phone copy of the language switch is not a toolbar button
    const extra = sheet ? Array.from(sheet.querySelectorAll('button')).filter(b => !/^m(d|c)btn$/.test(b.id) && !TOOLS_ROW.includes(b.id)) : [];
    TOOLS_ROW.forEach(id => { const e = $(id); if (e) row2.appendChild(e); });
    extra.forEach(e => row2.appendChild(e));
    ['mtop', 'mmore', 'mscrim', 'mvbtn', 'mmbtn', 'mdbtn', 'mcbtn', 'mdx'].forEach(i => { const e = $(i); if (e) e.remove(); });
    bar.removeAttribute('role');
  }

  function openDrawer(toCompute) {
    engineNote();
    document.body.classList.remove('mmore');
    document.body.classList.add('mdraw');
    pushEntry();
    const rc = $('rc'); if (toCompute && rc) rc.open = true;
    showCurrent();
    const x = $('mdxc'); if (x) x.focus({ preventScroll: true });
  }
  // the current group in the middle of the list (only the list scrolls, never the page)
  function showCurrent() {
    const list = $('list'), on = list && list.querySelector('.on');
    if (on) list.scrollTop += on.getBoundingClientRect().top - list.getBoundingClientRect().top - (list.clientHeight - on.offsetHeight) / 2;
  }
  function nameTop() { const n = $('mtopn'), t = $('ti'); if (n && t) n.textContent = t.textContent; }

  // The back button closes the drawer instead of leaving the page: an open drawer owns one history entry, which closing it any other way takes back.
  // posSave() (index.html) keeps the group and move in the address; the entry we return to still has the old one, so it is written again.
  let pushed = false, popping = false;
  function pushEntry() { if (pushed || popping) return; try { history.pushState({ mdraw: 1 }, ''); pushed = true; } catch (e) { /* file:// in some browsers: no history, the other ways to close still work */ } }
  function popEntry() { popping = true; setTimeout(() => { popping = false; }, 1000); history.back(); }
  function hideAll() { document.body.classList.remove('mdraw', 'mmore'); }
  function closeAll() { hideAll(); if (pushed) { pushed = false; popEntry(); } }
  addEventListener('popstate', () => {
    const own = history.state && history.state.mdraw;
    if (popping) { popping = false; if (document.body.classList.contains('mdraw')) pushEntry(); } // reopened before the browser had gone back
    else if (pushed) { pushed = false; hideAll(); }
    else if (own && built) { pushed = true; document.body.classList.add('mdraw'); showCurrent(); } // forward button
    else return;
    if (typeof posSave === 'function') posSave();
  });
  addEventListener('keydown', e => { if (e.key === 'Escape') closeAll(); });

  // Side by side there is no room under the board, so the legend, the move line and the path (hidden there before) go to the panel and return to their place otherwise.
  let home = null;
  function placeStrips() {
    const info = $('info'), path = $('path'), cap = $('cap'), sec = document.querySelector('section'), vars = $('vars');
    if (!info || !path || !cap || !sec || !vars) return;
    if (mqB.matches && !home) { home = document.createComment('strips'); cap.parentNode.insertBefore(home, cap); sec.prepend(info, path); vars.after(cap); }
    else if (!mqB.matches && home) { [cap, info, path].forEach(e => home.parentNode.insertBefore(e, home)); home.remove(); home = null; }
  }

  function sync() { if (mq.matches) build(); else unbuild(); placeStrips(); engineNote(); } // engineNote also removes the phone notice when a narrow window becomes wide

  // ---------------------------------------------------------------- engine card notice (https and phones)
  function engineNote() {
    const https = location.protocol === 'https:';
    const m = $('rcm'), mode = m ? m.value : 'off';
    const text = T('手机无法连接电脑上的 127.0.0.1 KataGo:在手机上,127.0.0.1 指的是手机自己。')
      + (https ? T(' 当前页面通过 https 打开,浏览器会拦截 http 开头的桥接地址(混合内容),请使用 https 的远程 GPU 桥接地址;本机引擎只能在电脑上用本地版页面。') : T(' 想在手机上用算力,请填局域网内电脑的地址或 https 的远程 GPU 桥接地址;推荐保持默认的「缓存」,不联网。'));
    [$('rcn'), $('ep')].forEach((host, i) => {
      if (!host) return;
      let n = host.parentNode.querySelector(':scope > .mnote[data-k="' + i + '"]');
      const show = (mode !== 'off' || i === 1) && (https || mq.matches);
      if (!show) { if (n) n.remove(); return; }
      if (!n) { n = document.createElement('div'); n.className = 'mnote'; n.dataset.k = i; host.parentNode.insertBefore(n, i === 1 ? host : host.nextSibling); }
      if (n.textContent !== text) n.textContent = text;
    });
  }

  // ---------------------------------------------------------------- touch: long press previews, release clears, tap acts
  // Same rules as the mouse: the long press feeds the very same mouse handlers of the board (hover isolation, numbering from 1, colours, level hierarchy).
  function touchSetup() {
    const cv = $('cv');
    if (!cv || !window.PointerEvent) return;
    const HOLD = 320, SLOP = 10, QUIZ_R = 0.7;
    let pid = null, sx = 0, sy = 0, timer = 0, previewing = false, swallow = 0, lastTouch = 0, qpt = null, qtime = 0;
    const fake = (e) => ({ clientX: e.clientX, clientY: e.clientY, target: cv, type: 'mousemove', preventDefault() {}, stopPropagation() {} });
    const quizAsk = () => document.body.classList.contains('qz') && !!document.querySelector('#qzb [data-a=show]');
    const cell = () => { const r = cv.getBoundingClientRect(), V = window.Vnow || { x0: 0, x1: 18, y0: 0, y1: 18 }; return r.width / (Math.max(V.x1 - V.x0, V.y1 - V.y0) + (typeof PADT === 'number' ? PADT : 1.6)); };
    const isTouch = e => e.pointerType === 'touch' || e.pointerType === 'pen';

    // ignore the mouse events that browsers synthesise after a touch (they would start a hover by themselves)
    ['mousemove', 'mouseover', 'mouseout', 'mouseleave'].forEach(t => cv.addEventListener(t, e => { if (e.isTrusted && Date.now() - lastTouch < 900) e.stopImmediatePropagation(); }, true));
    // ghost click guard: the click that follows a long press must not act
    cv.addEventListener('click', e => { if (swallow && Date.now() < swallow) { e.stopImmediatePropagation(); e.preventDefault(); swallow = 0; } }, true);
    cv.addEventListener('contextmenu', e => { if (Date.now() - lastTouch < 1500) e.preventDefault(); });

    function endPreview() {
      clearTimeout(timer); timer = 0;
      if (previewing) { previewing = false; swallow = Date.now() + 600; if (quizAsk() && cv.onmouseleave) { /* quiz keeps its marked point until confirmed */ } else if (typeof clearHover === 'function') clearHover(); }
    }
    cv.addEventListener('pointerdown', e => {
      if (!isTouch(e) || pid !== null) return;
      pid = e.pointerId; sx = e.clientX; sy = e.clientY; lastTouch = Date.now(); previewing = false;
      try { cv.setPointerCapture(pid); } catch (x) { /* not all engines allow it */ }
      if (quizAsk()) return; // the quiz uses taps, see pointerup
      timer = setTimeout(() => { previewing = true; if (cv.onmousemove) cv.onmousemove(fake({ clientX: sx, clientY: sy })); if (navigator.vibrate) try { navigator.vibrate(8); } catch (x) { /* optional */ } }, HOLD);
    });
    cv.addEventListener('pointermove', e => {
      if (!isTouch(e) || e.pointerId !== pid) return;
      lastTouch = Date.now();
      if (previewing) { if (cv.onmousemove) cv.onmousemove(fake(e)); }
      else if (Math.hypot(e.clientX - sx, e.clientY - sy) > SLOP) { clearTimeout(timer); timer = 0; }
    });
    cv.addEventListener('pointerup', e => {
      if (!isTouch(e) || e.pointerId !== pid) return;
      lastTouch = Date.now(); pid = null;
      if (quizAsk() && !previewing) {
        // quiz: first tap marks a point, a second tap on the same point confirms; this is hard to misclick
        const m = cell(), now = Date.now();
        e.preventDefault();
        if (qpt && now - qtime < 8000 && Math.hypot(e.clientX - qpt.x, e.clientY - qpt.y) < m * QUIZ_R) { qpt = null; if (cv.onclick) cv.onclick(fake(e)); toast('', 1); }
        else {
          qpt = { x: e.clientX, y: e.clientY }; qtime = now;
          if (cv.onmousemove) cv.onmousemove(fake(e));
          toast(T('已标记这一点,再点一次同一位置确认落子;点别处可改选'), 2600);
        }
        swallow = Date.now() + 500; // the browser click that follows is replaced by the logic above
        return;
      }
      endPreview();
    });
    cv.addEventListener('pointercancel', e => { if (e.pointerId === pid) { pid = null; endPreview(); } });
    // leaving the quiz question forgets the marked point
    new MutationObserver(() => { if (!quizAsk()) qpt = null; }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
    // the page must never zoom by double tap on the board
    cv.addEventListener('dblclick', e => e.preventDefault());
    // a pinch on the board is not a gesture of the board: keep the page from zooming through it
    cv.addEventListener('gesturestart', e => e.preventDefault());
    // a second finger cancels a pending long press
    cv.addEventListener('touchstart', e => { if (e.touches.length > 1) { clearTimeout(timer); timer = 0; } }, { passive: true });
  }

  function init() {
    mq = matchMedia(MODE);
    if (mq.addEventListener) mq.addEventListener('change', sync); else if (mq.addListener) mq.addListener(sync);
    mqB = matchMedia(QB); if (mqB.addEventListener) mqB.addEventListener('change', sync); else if (mqB.addListener) mqB.addListener(sync);
    const list = $('list'); if (list) list.addEventListener('click', e => { if (e.target.closest('div[data-id]')) closeAll(); }); // choosing a group closes the drawer, a series heading does not
    const ti = $('ti'); if (ti) new MutationObserver(nameTop).observe(ti, { childList: true, characterData: true, subtree: true });
    if (history.state && history.state.mdraw) popEntry(); // reloaded with the drawer open (language switch): give its history entry back
    sync(); touchSetup();
    const m = $('rcm'); if (m) m.addEventListener('change', () => setTimeout(engineNote, 0));
    const rcd = $('rc'); if (rcd) rcd.addEventListener('toggle', engineNote);
    new MutationObserver(engineNote).observe(document.querySelector('section') || document.body, { childList: true });
    engineNote();
    addEventListener('resize', () => { if (!mq.matches) closeAll(); });
  }
  if (document.readyState === 'complete') init(); else addEventListener('load', init);
})();
