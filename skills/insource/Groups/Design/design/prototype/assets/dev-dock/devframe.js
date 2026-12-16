/* ============================================================================
 * devframe.js — the device-frame presentation layer for the `prototype` skill.
 *
 * ONE instance per page, loaded only where device framing makes sense (the
 * Dev Dock's Device tab decides; see references/prototype-dock.md). While
 * ?device=<id> is in the URL this script wraps the page's own content in a
 * device mockup — bezel, camera cutout, status bar, home indicator — inside an
 * infinite pan/zoom canvas with rotation, hand mode and a live zoom HUD.
 * Removing ?device= restores the page untouched.
 *
 * Wiring contract (same as devdock.js):
 *   - The URL is the single source of truth. Dock-initiated changes arrive via
 *     popstate and are applied here; chrome tweaks initiated inside the frame
 *     (rotate key, status bar, theme) write their params with replaceState
 *     ONLY — no popstate — so the project's state helper is not re-rendered
 *     for a chrome change. The URL still reproduces the choice for anyone
 *     who opens the link.
 *   - Params owned here: device=<id>, orientation=portrait|landscape,
 *     device_status=0|1 (absent = on), device_theme=light|dark|auto
 *     (absent = auto, follows prefers-color-scheme). Pan/zoom position is
 *     mechanics, never URL state.
 *   - The frame is presentation-layer chrome: it moves DOM nodes, it does not
 *     rewrite them. Nodes the page needs outside the frame (its own fixed
 *     chrome, the dock host) are left in place; anything else can opt out with
 *     a `data-devframe-skip` attribute.
 *
 * Self-contained: no dependencies, no build step, works over file:// and any
 * static server. The device chrome below is vendored from the
 * mobile_tablet_app_starter_template shell — treat it as DO NOT EDIT.
 * ==========================================================================*/
(() => {
  if (window.DevFrame) return;

  /* ===== CUSTOMIZE: device presets (the template's DEVICES table) ===== */
  const DEVICES = [
    // Phones
    { id: 'iphone-16-pro',     name: 'iPhone 16 Pro',      category: 'Phones',  width: 393,  height: 852,  style: 'dynamic-island' },
    { id: 'iphone-16-pro-max', name: 'iPhone 16 Pro Max',  category: 'Phones',  width: 430,  height: 932,  style: 'dynamic-island' },
    { id: 'iphone-se',         name: 'iPhone SE',          category: 'Phones',  width: 375,  height: 667,  style: 'classic' },
    { id: 'galaxy-s24',        name: 'Galaxy S24',         category: 'Phones',  width: 360,  height: 780,  style: 'punch-hole' },
    { id: 'pixel-9',           name: 'Pixel 9',            category: 'Phones',  width: 412,  height: 915,  style: 'punch-hole' },
    // Tablets
    { id: 'ipad-mini',         name: 'iPad Mini',          category: 'Tablets', width: 744,  height: 1133, style: 'tablet' },
    { id: 'ipad-air-11',       name: 'iPad Air 11"',       category: 'Tablets', width: 820,  height: 1180, style: 'tablet' },
    { id: 'ipad-pro-13',       name: 'iPad Pro 13"',       category: 'Tablets', width: 1032, height: 1376, style: 'tablet' },
    { id: 'galaxy-tab-s9',     name: 'Galaxy Tab S9',      category: 'Tablets', width: 800,  height: 1280, style: 'tablet' }
  ];

  /* ---------- URL helpers: the only channel, same shape as the dock's Q ---------- */
  const params = () => new URLSearchParams(location.search);
  const param = (k) => params().get(k);
  const deviceParam = () => {
    const id = param('device');
    return DEVICES.find((d) => d.id === id) || null;
  };
  /* replaceState ONLY — chrome tweaks must not popstate the project. */
  const writeParams = (changes) => {
    const p = params();
    for (const [k, v] of Object.entries(changes)) (v == null || v === false) ? p.delete(k) : p.set(k, String(v));
    const q = p.toString();
    history.replaceState(null, '', q ? '?' + q + location.hash : location.pathname + location.hash);
  };

  /* ---------- state (always derived from the URL) ---------- */
  const state = {
    deviceId: '',
    orientation: 'portrait',
    statusBar: true,
    studioTheme: 'auto',          // light | dark | auto (prefers-color-scheme)
    zoomMode: 'auto',
  };
  function syncFromUrl() {
    const dev = deviceParam();
    state.deviceId = dev ? dev.id : '';
    state.orientation = param('orientation') === 'landscape' ? 'landscape' : 'portrait';
    state.statusBar = param('device_status') !== '0';
    const t = param('device_theme');
    state.studioTheme = t === 'light' || t === 'dark' ? t : 'auto';
  }

  /* ---------- panzoom: the template's built-in fallback, always used ----------
     Self-contained beats CDN here — the frame must work offline/file://. */
  function createPanzoom(elem, initialOpts) {
    const opts = Object.assign({
      canvas: true, excludeClass: 'panzoom-exclude',
      minScale: 0.25, maxScale: 3.0, step: 0.15,
      disablePan: false, disableZoom: false
    }, initialOpts || {});
    let scale = 1, panX = 0, panY = 0, dragging = false, pointerId = null;
    let startClientX = 0, startClientY = 0, startPanX = 0, startPanY = 0;
    const targetEl = opts.canvas && elem.parentElement ? elem.parentElement : elem;
    const clampScale = (s) => Math.min(opts.maxScale, Math.max(opts.minScale, s));
    const emit = (name) => elem.dispatchEvent(new CustomEvent(name, { detail: { x: panX, y: panY, scale } }));
    function applyTransform(animate) {
      elem.style.transition = animate ? 'transform 220ms cubic-bezier(0.32, 0.72, 0, 1)' : 'none';
      elem.style.transform = `scale(${scale}) translate(${panX}px, ${panY}px)`;
    }
    const isExcluded = (node) => !!(node && node.closest && node.closest('.' + opts.excludeClass));
    targetEl.addEventListener('pointerdown', (e) => {
      if (opts.disablePan || e.button !== 0 || isExcluded(e.target)) return;
      dragging = true; pointerId = e.pointerId;
      startClientX = e.clientX; startClientY = e.clientY; startPanX = panX; startPanY = panY;
      try { targetEl.setPointerCapture(pointerId); } catch (_) {}
    });
    targetEl.addEventListener('pointermove', (e) => {
      if (!dragging || e.pointerId !== pointerId) return;
      panX = startPanX + (e.clientX - startClientX) / scale;
      panY = startPanY + (e.clientY - startClientY) / scale;
      applyTransform(false); emit('panzoompan'); emit('panzoomchange');
    });
    function endDrag(e) {
      if (!dragging || (pointerId !== null && e.pointerId !== pointerId)) return;
      dragging = false;
      try { targetEl.releasePointerCapture(pointerId); } catch (_) {}
      pointerId = null;
    }
    targetEl.addEventListener('pointerup', endDrag);
    targetEl.addEventListener('pointercancel', endDrag);
    return {
      pan(x, y, o) { const p = o || {}; p.relative ? (panX += x, panY += y) : (panX = x, panY = y); applyTransform(!!p.animate); emit('panzoompan'); emit('panzoomchange'); },
      zoom(to, o) { scale = clampScale(to); applyTransform(!!(o && o.animate)); emit('panzoomzoom'); emit('panzoomchange'); },
      zoomWithWheel(e) {
        if (opts.disableZoom) return;
        e.preventDefault();
        const delta = e.deltaY < 0 ? 1 : -1;
        const next = clampScale(scale * Math.exp(delta * opts.step));
        if (next === scale) return;
        const rect = targetEl.getBoundingClientRect();
        const cx = e.clientX - (rect.left + rect.width / 2), cy = e.clientY - (rect.top + rect.height / 2);
        const ratio = 1 / next - 1 / scale;
        panX += cx * ratio; panY += cy * ratio; scale = next;
        applyTransform(false); emit('panzoomzoom'); emit('panzoomchange');
      },
      getScale: () => scale,
      getPan: () => ({ x: panX, y: panY }),
      reset(o) { scale = 1; panX = 0; panY = 0; applyTransform(!!(o && o.animate)); emit('panzoomchange'); },
      setOptions(n) { Object.assign(opts, n || {}); },
    };
  }

  /* ---------- shell markup (toolbar/pill removed — the dock is the control surface) ---------- */
  const SHELL = `
  <div class="sim-shell" id="sim-shell">
    <main class="sim-stage" id="sim-stage">
      <div class="sim-canvas-layer" id="sim-canvas-layer">
        <div class="sim-device-rotator" id="sim-device-rotator">
          <div class="sim-device" id="sim-device" data-sim-style="dynamic-island">
            <div class="sim-hw-btn sim-hw-vol-up"></div>
            <div class="sim-hw-btn sim-hw-vol-dn"></div>
            <div class="sim-hw-btn sim-hw-power"></div>
            <div class="sim-classic-speaker"></div>
            <div class="sim-classic-home"></div>
            <div class="sim-screen" id="sim-screen">
              <div class="sim-hand-overlay" id="sim-hand-overlay"></div>
              <div class="sim-cutout"></div>
              <div class="sim-statusbar" id="sim-statusbar" dir="ltr" aria-hidden="true">
                <span id="sim-clock">9:41</span>
                <div class="sim-status-icons">
                  <svg width="15" height="11" viewBox="0 0 15 11" fill="currentColor">
                    <rect x="0" y="7" width="2.4" height="4" rx="0.8"/>
                    <rect x="4" y="5" width="2.4" height="6" rx="0.8"/>
                    <rect x="8" y="2.5" width="2.4" height="8.5" rx="0.8"/>
                    <rect x="12" y="0" width="2.4" height="11" rx="0.8"/>
                  </svg>
                  <svg width="14" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round">
                    <path d="M5 12.55a11 11 0 0 1 14.08 0"/>
                    <path d="M8.53 16.11a6 6 0 0 1 6.95 0"/>
                    <circle cx="12" cy="19.5" r="1.2" fill="currentColor"/>
                  </svg>
                  <svg width="22" height="11" viewBox="0 0 24 12" fill="none">
                    <rect x="1" y="1" width="19" height="10" rx="2.5" stroke="currentColor" stroke-width="1.5"/>
                    <rect x="3" y="3" width="15" height="6" rx="1" fill="currentColor"/>
                    <path d="M21.5 4.2v3.6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
                  </svg>
                </div>
              </div>
              <div id="app-root" class="panzoom-exclude"></div>
              <div class="sim-home-indicator" aria-hidden="true"></div>
            </div>
          </div>
        </div>
      </div>
      <div class="sim-canvas-hud panzoom-exclude" id="sim-canvas-hud">
        <span id="sim-hud-zoom" style="font-variant-numeric: tabular-nums;">100%</span>
        <span class="sim-hud-sep"></span>
        <span class="sim-hud-mode" id="sim-hud-mode">Interact</span>
        <span class="sim-hud-sep"></span>
        <button type="button" class="sim-hud-reset" id="sim-hud-reset" title="Reset View (0)">Reset</button>
      </div>
    </main>
  </div>`;

  /* ---------- mount / unmount ---------- */
  const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'LINK', 'META', 'TEMPLATE', 'NOSCRIPT']);
  let mounted = false, moved = [], pz = null, isRotating = false, handMode = false, spaceHeld = false, userMovedCanvas = false;
  let stageEl, canvasLayerEl, rotatorEl, deviceEl, screenEl, statusbarEl, appRootEl, clockEl;
  let hudZoomEl, hudModeEl, hudResetEl;

  function eligible(node) {
    return node.nodeType === 1 && !SKIP_TAGS.has(node.tagName) &&
      node.id !== 'dev-dock' && !node.hasAttribute('data-devframe-skip') && !node.classList.contains('sim-shell');
  }

  function mount() {
    if (mounted || !state.deviceId) return;
    // collect the page's own nodes BEFORE the shell exists
    moved = [...document.body.children].filter(eligible);
    const tpl = document.createElement('template');
    tpl.innerHTML = SHELL;
    const shell = tpl.content.firstElementChild;
    document.body.classList.add('sim-body');
    document.body.appendChild(shell);

    stageEl = shell.querySelector('#sim-stage');
    canvasLayerEl = shell.querySelector('#sim-canvas-layer');
    rotatorEl = shell.querySelector('#sim-device-rotator');
    deviceEl = shell.querySelector('#sim-device');
    screenEl = shell.querySelector('#sim-screen');
    statusbarEl = shell.querySelector('#sim-statusbar');
    appRootEl = shell.querySelector('#app-root');
    clockEl = shell.querySelector('#sim-clock');
    hudZoomEl = shell.querySelector('#sim-hud-zoom');
    hudModeEl = shell.querySelector('#sim-hud-mode');
    hudResetEl = shell.querySelector('#sim-hud-reset');

    moved.forEach((n) => appRootEl.appendChild(n));

    pz = createPanzoom(canvasLayerEl, { canvas: true, excludeClass: 'panzoom-exclude', minScale: 0.25, maxScale: 3.0, step: 0.15 });
    bindStage();
    mounted = true;
    applyState(true);
  }

  function unmount() {
    if (!mounted) return;
    // give the page its nodes back, then drop the chrome
    while (appRootEl.firstChild) document.body.appendChild(appRootEl.firstChild);
    document.body.classList.remove('sim-body');
    document.getElementById('sim-shell')?.remove();
    mounted = false; pz = null; moved = [];
    stageEl = canvasLayerEl = rotatorEl = deviceEl = screenEl = statusbarEl = appRootEl = null;
    hudZoomEl = hudModeEl = hudResetEl = clockEl = null;
  }

  /* ---------- stage behavior (template's pan/zoom/rotate/hand logic) ---------- */
  function getActiveDevice() { return DEVICES.find((d) => d.id === state.deviceId) || DEVICES[0]; }

  function computeFitScale(orientationOverride) {
    const device = getActiveDevice();
    const isLandscape = (orientationOverride || state.orientation) === 'landscape';
    const screenW = isLandscape ? device.height : device.width;
    const screenH = isLandscape ? device.width : device.height;
    let padX = 26, padY = 26;
    if (device.style === 'classic') { padX = isLandscape ? 120 : 32; padY = isLandscape ? 32 : 120; }
    else if (device.style === 'tablet') { padX = 36; padY = 36; }
    const totalW = screenW + padX + 16, totalH = screenH + padY + 16;
    const availW = Math.max(160, stageEl.clientWidth - 48);
    const availH = Math.max(160, stageEl.clientHeight - 48);
    return Math.max(0.25, Math.min(1, availW / totalW, availH / totalH));
  }
  function fitToStage(animate) {
    const target = computeFitScale();
    pz.zoom(target, { animate: !!animate });
    pz.pan(0, 0, { animate: !!animate });
    updateZoomReadouts(target);
  }
  function updateZoomReadouts(scaleOverride) {
    const s = typeof scaleOverride === 'number' ? scaleOverride : pz.getScale();
    const pct = Math.round(s * 100);
    hudZoomEl.textContent = `${pct}%`;
  }
  function syncHandModeUI() {
    const active = handMode || spaceHeld;
    stageEl.classList.toggle('sim-hand-active', active);
    if (active) appRootEl.classList.remove('panzoom-exclude');
    else appRootEl.classList.add('panzoom-exclude');
    hudModeEl.textContent = active ? 'Pan' : 'Interact';
    hudModeEl.classList.toggle('sim-hud-pan', active);
  }
  function triggerRotation() {
    if (isRotating) return;
    isRotating = true;
    const next = state.orientation === 'portrait' ? 'landscape' : 'portrait';
    const angle = next === 'landscape' ? -90 : 90;
    if (state.zoomMode === 'auto' && !userMovedCanvas) {
      const ns = computeFitScale(next);
      pz.zoom(ns, { animate: true }); pz.pan(0, 0, { animate: true }); updateZoomReadouts(ns);
    }
    const dimTimer = setTimeout(() => screenEl.classList.add('sim-dimmed'), 230);
    rotatorEl.classList.remove('sim-no-transition');
    rotatorEl.style.transform = `rotate(${angle}deg)`;
    let finished = false;
    function finalize() {
      if (finished) return; finished = true;
      clearTimeout(dimTimer);
      rotatorEl.classList.add('sim-no-transition');
      state.orientation = next;
      writeParams({ orientation: next === 'portrait' ? null : next });
      applyDeviceGeometry();
      rotatorEl.style.transform = 'rotate(0deg)';
      void rotatorEl.offsetHeight;
      requestAnimationFrame(() => requestAnimationFrame(() => {
        rotatorEl.classList.remove('sim-no-transition');
        screenEl.classList.remove('sim-dimmed');
        isRotating = false;
      }));
    }
    rotatorEl.addEventListener('transitionend', function onEnd(e) {
      if (e.target === rotatorEl && e.propertyName === 'transform') { rotatorEl.removeEventListener('transitionend', onEnd); finalize(); }
    });
    setTimeout(finalize, 440);
  }
  function applyDeviceGeometry() {
    const device = getActiveDevice();
    const isLandscape = state.orientation === 'landscape';
    const w = isLandscape ? device.height : device.width;
    const h = isLandscape ? device.width : device.height;
    deviceEl.setAttribute('data-sim-style', device.style);
    deviceEl.classList.toggle('sim-landscape', isLandscape);
    screenEl.style.width = `${w}px`;
    screenEl.style.height = `${h}px`;
  }
  function applyStudioTheme() {
    let theme = state.studioTheme;
    if (theme === 'auto') {
      theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    if (theme === 'dark') document.documentElement.setAttribute('data-sim-theme', 'dark');
    else document.documentElement.removeAttribute('data-sim-theme');
  }
  function applyState(refit) {
    applyStudioTheme();
    statusbarEl.classList.toggle('sim-hidden', !state.statusBar);
    applyDeviceGeometry();
    syncHandModeUI();
    if (refit) {
      requestAnimationFrame(() => {
        if (state.zoomMode === 'auto' && !userMovedCanvas) fitToStage(false);
        else if (state.zoomMode !== 'auto' && state.zoomMode !== 'custom') {
          pz.zoom(parseFloat(state.zoomMode), { animate: false });
          updateZoomReadouts();
        }
      });
    }
  }

  function bindStage() {
    canvasLayerEl.addEventListener('panzoomzoom', () => updateZoomReadouts());
    canvasLayerEl.addEventListener('panzoompan', () => { userMovedCanvas = true; });

    stageEl.addEventListener('pointerdown', (e) => {
      const excluded = e.target && e.target.closest && e.target.closest('.panzoom-exclude');
      if (e.button === 1 || (e.button === 0 && !excluded)) stageEl.classList.add('sim-is-panning');
    });
    window.addEventListener('pointerup', () => stageEl.classList.remove('sim-is-panning'));
    window.addEventListener('pointercancel', () => stageEl.classList.remove('sim-is-panning'));

    let midDragging = false, midLastX = 0, midLastY = 0;
    stageEl.addEventListener('pointerdown', (e) => {
      if (e.button !== 1) return;
      e.preventDefault(); midDragging = true;
      midLastX = e.clientX; midLastY = e.clientY;
      stageEl.classList.add('sim-is-panning');
      try { stageEl.setPointerCapture(e.pointerId); } catch (_) {}
    });
    stageEl.addEventListener('pointermove', (e) => {
      if (!midDragging) return;
      const s = pz.getScale() || 1;
      const dx = (e.clientX - midLastX) / s, dy = (e.clientY - midLastY) / s;
      midLastX = e.clientX; midLastY = e.clientY;
      userMovedCanvas = true;
      pz.pan(dx, dy, { relative: true });
    });
    function stopMid(e) { if (!midDragging) return; midDragging = false; stageEl.classList.remove('sim-is-panning'); try { stageEl.releasePointerCapture(e.pointerId); } catch (_) {} }
    stageEl.addEventListener('pointerup', stopMid);
    stageEl.addEventListener('pointercancel', stopMid);

    stageEl.addEventListener('wheel', (e) => {
      const insideApp = appRootEl.contains(e.target);
      const appHasScroll = appRootEl.scrollHeight > appRootEl.clientHeight + 2;
      const shouldZoom = e.ctrlKey || e.metaKey || handMode || spaceHeld || !insideApp || (insideApp && !appHasScroll);
      if (shouldZoom) {
        e.preventDefault();
        state.zoomMode = 'custom'; userMovedCanvas = true;
        pz.zoomWithWheel(e); updateZoomReadouts();
      }
    }, { passive: false });

    stageEl.addEventListener('dblclick', (e) => {
      if (e.target !== stageEl) return;
      state.zoomMode = 'auto'; userMovedCanvas = false;
      fitToStage(true);
    });

    hudResetEl.addEventListener('click', () => { state.zoomMode = 'auto'; userMovedCanvas = false; fitToStage(true); });

    if (typeof ResizeObserver !== 'undefined') {
      new ResizeObserver(() => {
        if (state.zoomMode === 'auto' && !userMovedCanvas && !isRotating) fitToStage(false);
      }).observe(stageEl);
    }

    function updateClock() {
      const now = new Date();
      clockEl.textContent = `${now.getHours() % 12 || 12}:${String(now.getMinutes()).padStart(2, '0')}`;
    }
    updateClock();
    setInterval(updateClock, 30000);
  }

  /* ---------- keyboard: the template's shortcuts, minus toolbar-only ones ---------- */
  function isTypingTarget(t) {
    if (!t) return false;
    const tag = t.tagName ? t.tagName.toLowerCase() : '';
    return tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable;
  }
  function onKeyDown(e) {
    if (!mounted || isTypingTarget(e.target)) return;
    if (e.code === 'Space' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault();
      if (!spaceHeld) { spaceHeld = true; syncHandModeUI(); }
      return;
    }
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k === 'r') { e.preventDefault(); triggerRotation(); }
    else if (k === 's') { e.preventDefault(); state.statusBar = !state.statusBar; writeParams({ device_status: state.statusBar ? null : '0' }); applyState(false); }
    else if (k === 't') {
      e.preventDefault();
      const next = state.studioTheme === 'dark' ? 'light' : state.studioTheme === 'light' ? 'auto' : 'dark';
      state.studioTheme = next;
      writeParams({ device_theme: next === 'auto' ? null : next });
      applyStudioTheme();
    }
    else if (k === '0') { e.preventDefault(); state.zoomMode = 'auto'; userMovedCanvas = false; fitToStage(true); }
    else if (k === '+' || k === '=') { e.preventDefault(); state.zoomMode = 'custom'; userMovedCanvas = true; pz.zoom(Math.min(3, pz.getScale() + 0.15), { animate: true }); updateZoomReadouts(); }
    else if (k === '-') { e.preventDefault(); state.zoomMode = 'custom'; userMovedCanvas = true; pz.zoom(Math.max(0.25, pz.getScale() - 0.15), { animate: true }); updateZoomReadouts(); }
  }
  function onKeyUp(e) { if (e.code === 'Space' && spaceHeld) { spaceHeld = false; syncHandModeUI(); } }

  /* ---------- sync: URL is the truth; dock writes arrive via popstate ---------- */
  function sync() {
    const prevDevice = state.deviceId;
    syncFromUrl();
    if (state.deviceId && !mounted) { mount(); return; }
    if (!state.deviceId) { if (mounted) unmount(); return; }
    if (!mounted) return;
    // the project re-rendered and lost nodes that lived inside the frame —
    // rebuild rather than frame stale/empty chrome
    if (moved.some((n) => !n.isConnected || !appRootEl.contains(n))) { unmount(); mount(); return; }
    applyState(state.deviceId !== prevDevice);
  }

  document.addEventListener('keydown', onKeyDown);
  document.addEventListener('keyup', onKeyUp);
  window.addEventListener('blur', () => { if (spaceHeld) { spaceHeld = false; if (mounted) syncHandModeUI(); } });
  for (const ev of ['popstate', 'hashchange', 'prototype:render']) addEventListener(ev, sync);
  if (typeof matchMedia === 'function') {
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { if (mounted && state.studioTheme === 'auto') applyStudioTheme(); });
  }

  /* ---------- public API ---------- */
  window.DevFrame = {
    DEVICES,
    refresh: sync,
    isActive: () => mounted,
  };

  /* ---------- boot ---------- */
  syncFromUrl();
  if (state.deviceId) mount();
})();
