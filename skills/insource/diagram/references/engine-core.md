# Universal Interactive Diagram Studio — Core Engine Assets

Inline both blocks below into the generated standalone HTML file (`<style>` for CSS and `<script>` for JS) before calling `createDiagram(...)`.

## 1. Core Styles (`diagram-engine.css`)

```css
/* =====================================================================
   Universal Interactive Diagram Studio — Core Styles
   Fixed UI shell: Canvas, Floating Header, Selection Pill,
   Auto-Collapsing Toolbox, Export FAB, Inline Editor, Toast
   ===================================================================== */
:root {
  --ds-accent: #5B8FF9;
  --ds-accent-dark: #3B6DD8;
  --ds-accent-ring: rgba(91, 143, 249, 0.22);
  --ds-bg: #f8fafc;
  --ds-text: #0f172a;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body {
  width: 100%;
  height: 100%;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--ds-bg);
  color: var(--ds-text);
  user-select: none;
}

/* Full-viewport interactive diagram canvas */
#graph-container {
  width: 100vw;
  height: 100vh;
  cursor: grab;
  position: relative;
  z-index: 1;
}

#graph-container:active {
  cursor: grabbing;
}

/* Subtle visual depth on live SVG nodes (containers excluded) */
.x6-node:not([data-shape^="container:"]) rect,
.x6-node:not([data-shape^="container:"]) polygon,
.x6-node:not([data-shape^="container:"]) ellipse,
.x6-node:not([data-shape^="container:"]) path,
.x6-node:not([data-shape^="container:"]) circle:first-of-type {
  filter: drop-shadow(0px 2px 3px rgba(15, 23, 42, 0.10));
}

.x6-node:not([data-shape^="container:"]) {
  cursor: move;
}

.x6-edge {
  cursor: pointer;
}

/* X6 interactive widget polish */
.x6-widget-selection-box {
  border: 2px solid var(--ds-accent) !important;
  border-radius: 6px;
  box-shadow: 0 0 0 3px var(--ds-accent-ring);
  pointer-events: none !important;
}

.x6-widget-transform {
  border: 1.5px dashed var(--ds-accent) !important;
  pointer-events: none !important;
}

.x6-widget-transform > div {
  pointer-events: auto !important;
  border: 2px solid var(--ds-accent) !important;
  background: #ffffff !important;
  border-radius: 50%;
  width: 10px !important;
  height: 10px !important;
  margin-left: -5px !important;
  margin-top: -5px !important;
}

.x6-widget-snapline-horizontal,
.x6-widget-snapline-vertical {
  border-color: var(--ds-accent) !important;
}

/* Top-left floating title card */
.floating-header {
  position: fixed;
  top: 16px;
  left: 16px;
  z-index: 9000;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 10px 16px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08);
  max-width: calc(100vw - 120px);
}

.diagram-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: #0f172a;
  outline: none;
  border-radius: 6px;
  padding: 2px 6px;
  margin: -2px -6px;
  transition: background 0.15s, box-shadow 0.15s;
  user-select: text;
  cursor: text;
}

.diagram-title:hover {
  background: #f1f5f9;
}

.diagram-title:focus {
  background: #ffffff;
  box-shadow: 0 0 0 2px var(--ds-accent);
}

.hint-bar {
  margin-top: 4px;
  font-size: 0.74rem;
  color: #64748b;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.hint-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #cbd5e1;
  display: inline-block;
}

/* Contextual quick edit pill */
.selection-pill {
  position: fixed;
  bottom: 22px;
  left: 50%;
  transform: translateX(-50%) translateY(16px);
  z-index: 9500;
  background: #0f172a;
  color: #ffffff;
  border-radius: 999px;
  padding: 6px 8px 6px 14px;
  display: flex;
  align-items: center;
  gap: 10px;
  box-shadow: 0 10px 28px rgba(15, 23, 42, 0.25);
  font-size: 0.8rem;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.16s ease, transform 0.16s ease;
}

.selection-pill.visible {
  opacity: 1;
  transform: translateX(-50%) translateY(0);
  pointer-events: auto;
}

.selection-pill-name {
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #e2e8f0;
  font-weight: 500;
}

.selection-pill-btn {
  border: none;
  background: var(--ds-accent);
  color: #ffffff;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  transition: filter 0.15s;
}

.selection-pill-btn:hover {
  filter: brightness(1.1);
}

/* Bottom-Left Auto-Collapsing Toolbox */
.canvas-controls {
  position: fixed;
  bottom: 20px;
  left: 20px;
  z-index: 9000;
  display: inline-flex;
  align-items: center;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 5px;
  box-shadow: 0 6px 20px rgba(15, 23, 42, 0.09);
  transition:
    border-radius 0.38s cubic-bezier(0.22, 1, 0.36, 1),
    padding 0.35s cubic-bezier(0.22, 1, 0.36, 1),
    opacity 0.3s ease,
    box-shadow 0.3s ease,
    transform 0.25s ease;
}

.canvas-controls.collapsed {
  border-radius: 999px;
  padding: 4px;
  opacity: 0.84;
  box-shadow: 0 6px 20px rgba(15, 23, 42, 0.14);
}

.canvas-controls.collapsed:hover {
  opacity: 1;
  transform: translateY(-1px);
}

.toolbox-anchor {
  width: 36px;
  height: 36px;
  min-width: 36px;
  padding: 0;
  border-radius: 10px;
  color: var(--ds-accent);
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  position: relative;
  flex-shrink: 0;
  transition:
    border-radius 0.36s cubic-bezier(0.22, 1, 0.36, 1),
    background 0.2s ease,
    color 0.2s ease,
    border-color 0.2s ease;
}

.toolbox-anchor:hover {
  background: #f1f5f9 !important;
  border-color: #cbd5e1;
}

.toolbox-anchor svg {
  transition: transform 0.4s cubic-bezier(0.22, 1, 0.36, 1);
}

.canvas-controls.collapsed .toolbox-anchor {
  border-radius: 999px;
  background: #ffffff;
  border-color: transparent;
}

.canvas-controls.collapsed .toolbox-anchor svg {
  transform: rotate(90deg) scale(1.04);
}

.toolbox-status-dot {
  position: absolute;
  top: 5px;
  right: 5px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--ds-accent);
  opacity: 0;
  transform: scale(0.4);
  transition: opacity 0.25s ease 0.15s, transform 0.25s ease 0.15s;
  pointer-events: none;
}

.canvas-controls.collapsed .toolbox-status-dot {
  opacity: 0.85;
  transform: scale(1);
}

.toolbox-tray {
  display: grid;
  grid-template-columns: 1fr;
  opacity: 1;
  transform: translateX(0);
  transition:
    grid-template-columns 0.42s cubic-bezier(0.22, 1, 0.36, 1),
    opacity 0.26s ease 0.08s,
    transform 0.38s cubic-bezier(0.22, 1, 0.36, 1);
}

.canvas-controls.collapsed .toolbox-tray {
  grid-template-columns: 0fr;
  opacity: 0;
  transform: translateX(-10px);
  pointer-events: none;
  transition:
    grid-template-columns 0.38s cubic-bezier(0.4, 0, 0.2, 1),
    opacity 0.18s ease,
    transform 0.3s ease;
}

.toolbox-tray-inner {
  display: flex;
  align-items: center;
  gap: 4px;
  overflow: hidden;
  white-space: nowrap;
  min-width: 0;
  padding-left: 4px;
}

.ctrl-btn {
  height: 34px;
  min-width: 34px;
  padding: 0 8px;
  border: none;
  background: transparent;
  color: #334155;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.82rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  transition: background 0.15s, color 0.15s;
  flex-shrink: 0;
}

.ctrl-btn:hover:not(:disabled) {
  background: #f1f5f9;
  color: #0f172a;
}

.ctrl-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.ctrl-divider {
  width: 1px;
  height: 20px;
  background: #e2e8f0;
  margin: 0 2px;
  flex-shrink: 0;
}

.zoom-readout {
  min-width: 52px;
  font-variant-numeric: tabular-nums;
  font-size: 0.8rem;
  color: #334155;
}

/* Bottom-Right Floating Action Button (FAB) + Export Menu */
.fab-wrapper {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  pointer-events: auto;
}

.fab-menu {
  position: absolute;
  bottom: 68px;
  right: 0;
  width: 274px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 8px;
  box-shadow: 0 16px 40px rgba(15, 23, 42, 0.18), 0 2px 6px rgba(15, 23, 42, 0.06);
  opacity: 0;
  visibility: hidden;
  transform: translateY(10px) scale(0.95);
  transform-origin: bottom right;
  pointer-events: none;
  transition: opacity 0.18s ease, transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), visibility 0.18s ease;
}

.fab-wrapper.open .fab-menu {
  opacity: 1;
  visibility: visible;
  transform: translateY(0) scale(1);
  pointer-events: auto;
}

.fab-menu-header {
  padding: 4px 8px 6px;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #94a3b8;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.export-dims-badge {
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0;
  text-transform: none;
  color: #475569;
  background: #f1f5f9;
  padding: 2px 7px;
  border-radius: 999px;
  font-variant-numeric: tabular-nums;
}

.export-settings-panel {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 11px;
  padding: 10px;
  margin-bottom: 8px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.setting-row {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.setting-label-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.74rem;
  font-weight: 600;
  color: #334155;
}

.setting-value-tag {
  font-variant-numeric: tabular-nums;
  color: var(--ds-accent);
  font-weight: 700;
  font-size: 0.74rem;
}

.segmented-group {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 4px;
  background: #e2e8f0;
  padding: 3px;
  border-radius: 8px;
}

.segmented-group.two-col {
  grid-template-columns: repeat(2, 1fr);
}

.seg-btn {
  border: none;
  background: transparent;
  color: #475569;
  font-size: 0.74rem;
  font-weight: 600;
  padding: 5px 4px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
}

.seg-btn:hover:not(.active) {
  color: #0f172a;
}

.seg-btn.active {
  background: #ffffff;
  color: #0f172a;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.12);
}

.quality-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 6px;
  border-radius: 999px;
  background: #cbd5e1;
  outline: none;
  cursor: pointer;
}

.quality-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--ds-accent);
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.3);
  cursor: pointer;
  transition: transform 0.12s ease;
}

.quality-slider::-webkit-slider-thumb:hover {
  transform: scale(1.12);
}

.quality-slider::-moz-range-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--ds-accent);
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.3);
  cursor: pointer;
}

.fab-menu-divider {
  height: 1px;
  background: #e2e8f0;
  margin: 2px 4px 6px;
}

.fab-menu-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 9px 10px;
  border: none;
  background: transparent;
  border-radius: 9px;
  cursor: pointer;
  text-align: left;
  color: #1e293b;
  transition: background 0.15s ease;
}

.fab-menu-item:hover {
  background: #f1f5f9;
}

.fab-menu-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  pointer-events: none;
}

.fab-menu-icon.png { background: #eff6ff; color: #2563eb; }
.fab-menu-icon.jpg { background: #ecfdf5; color: #059669; }
.fab-menu-icon.pdf { background: #fef2f2; color: #dc2626; }

.fab-menu-text {
  display: flex;
  flex-direction: column;
  pointer-events: none;
}

.fab-menu-title {
  font-size: 0.86rem;
  font-weight: 600;
  color: #0f172a;
  line-height: 1.2;
}

.fab-menu-sub {
  font-size: 0.71rem;
  color: #64748b;
  margin-top: 2px;
}

.fab-button {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: none;
  background: linear-gradient(135deg, var(--ds-accent) 0%, var(--ds-accent-dark) 100%);
  color: #ffffff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 24px rgba(74, 122, 216, 0.42), 0 2px 6px rgba(0, 0, 0, 0.15);
  transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.2s ease;
}

.fab-button:hover {
  transform: translateY(-2px) scale(1.04);
  box-shadow: 0 12px 28px rgba(74, 122, 216, 0.42), 0 4px 10px rgba(0, 0, 0, 0.18);
}

.fab-button:active {
  transform: scale(0.96);
}

.fab-button svg {
  pointer-events: none;
  transition: transform 0.22s ease;
}

.fab-button .icon-close { display: none; }
.fab-wrapper.open .fab-button .icon-export { display: none; }
.fab-wrapper.open .fab-button .icon-close { display: block; }

/* Floating inline text editor popover */
.inline-editor {
  position: fixed;
  z-index: 10000;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 12px;
  padding: 14px;
  width: 300px;
  box-shadow: 0 18px 40px rgba(15, 23, 42, 0.22);
  display: none;
}

.inline-editor.visible {
  display: block;
}

.inline-editor-label {
  display: block;
  font-size: 0.72rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: 5px;
}

.inline-editor textarea,
.inline-editor input[type="text"] {
  width: 100%;
  padding: 8px 10px;
  border: 1.5px solid #cbd5e1;
  border-radius: 8px;
  font-family: inherit;
  font-size: 0.875rem;
  color: #0f172a;
  outline: none;
  resize: vertical;
  margin-bottom: 10px;
  user-select: text;
}

.inline-editor textarea:focus,
.inline-editor input[type="text"]:focus {
  border-color: var(--ds-accent);
  box-shadow: 0 0 0 3px var(--ds-accent-ring);
}

.inline-editor-tip {
  font-size: 0.7rem;
  color: #94a3b8;
  margin-bottom: 10px;
}

.inline-editor-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.editor-btn {
  padding: 6px 13px;
  border-radius: 7px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: background 0.15s;
}

.editor-btn.cancel { background: #f1f5f9; color: #475569; }
.editor-btn.cancel:hover { background: #e2e8f0; }
.editor-btn.save { background: var(--ds-accent); color: #ffffff; }
.editor-btn.save:hover { filter: brightness(0.92); }

/* Toast notification */
.toast {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 10001;
  background: #0f172a;
  color: #ffffff;
  padding: 10px 16px;
  border-radius: 10px;
  font-size: 0.84rem;
  font-weight: 500;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.25);
  opacity: 0;
  transform: translateY(-10px);
  pointer-events: none;
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.toast.show {
  opacity: 1;
  transform: translateY(0);
}

@media print {
  .floating-header,
  .canvas-controls,
  .selection-pill,
  .fab-wrapper,
  .inline-editor,
  .toast {
    display: none !important;
  }
  #graph-container {
    width: 100% !important;
    height: 100% !important;
  }
}

```

## 2. Core Engine (`diagram-engine.js`)

```javascript
/*!
 * Universal Interactive Diagram Studio (AntV X6 Engine)
 * Reusable template engine for Activity Diagrams, Flowcharts, Use-Case Diagrams,
 * Architecture Diagrams, and any custom node-and-edge diagram.
 *
 * Public API:
 *   defineObject(name, spec)     -> Register a custom node, container, or line type
 *   defineLine(name, spec)       -> Shorthand for defineObject(name, { ...spec, kind: 'line' })
 *   defineContainer(name, spec)  -> Shorthand for defineObject(name, { ...spec, kind: 'container' })
 *   createDiagram(config)        -> Mount UI shell, build canvas, render diagram
 */
(function (global) {
  'use strict';

  const FONT_FAMILY =
    '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
  const MIN_ZOOM = 0.2;
  const MAX_ZOOM = 2.5;
  const MAX_EXPORT_DIM = 12000;
  const TOOLBOX_IDLE_MS = 3200;
  const TOOLBOX_LEAVE_MS = 2000;

  const SCALE_NAMES = {
    1: '1x (Standard)',
    2: '2x (High)',
    3: '3x (Ultra)',
    4: '4x (Print 4K)'
  };

  // Registries for reusable object & line definitions
  const objectRegistry = new Map(); // name -> normalized node/container spec
  const lineRegistry = new Map();   // name -> normalized line spec
  const registeredX6Shapes = new Set();

  // =========================================================================
  // 1. Arrow / Marker Presets for Lines
  // =========================================================================
  function buildMarker(arrowType, color) {
    if (!arrowType || arrowType === 'none') return null;
    if (typeof arrowType === 'object') return arrowType;

    switch (arrowType) {
      case 'block':
        return { name: 'block', width: 10, height: 7, fill: color, stroke: color };
      case 'classic':
        return { name: 'classic', width: 11, height: 8, fill: color, stroke: color };
      case 'open':
        return {
          name: 'path',
          d: 'M 10 -5 L 0 0 L 10 5',
          fill: 'none',
          stroke: color,
          strokeWidth: 1.8
        };
      case 'hollow':
        return {
          name: 'path',
          d: 'M 12 -6 L 0 0 L 12 6 Z',
          fill: '#ffffff',
          stroke: color,
          strokeWidth: 1.8
        };
      case 'diamond':
        return {
          name: 'diamond',
          width: 12,
          height: 8,
          fill: color,
          stroke: color
        };
      case 'hollow-diamond':
        return {
          name: 'diamond',
          width: 12,
          height: 8,
          fill: '#ffffff',
          stroke: color
        };
      default:
        return { name: 'block', width: 10, height: 7, fill: color, stroke: color };
    }
  }

  // =========================================================================
  // 2. Shape Blueprint Factory (converts high-level spec -> AntV X6 shape)
  // =========================================================================
  function buildX6ShapeDefinition(spec) {
    // Allow full custom X6 markup/attrs escape hatch
    if (spec.markup && spec.attrs) {
      return {
        inherit: spec.inherit || 'rect',
        width: spec.width,
        height: spec.height,
        markup: spec.markup,
        attrs: spec.attrs
      };
    }

    const base = spec.base || (spec.kind === 'container' ? 'container' : 'rect');
    const fill = spec.fill || '#ffffff';
    const stroke = spec.stroke || '#3b82f6';
    const strokeWidth = spec.strokeWidth != null ? spec.strokeWidth : 2;
    const dash = spec.dashed === true ? '6,4' : (typeof spec.dashed === 'string' ? spec.dashed : null);
    const titleColor = spec.titleColor || '#1f2937';
    const subtitleColor = spec.subtitleColor || '#6b7280';

    if (base === 'container' || spec.kind === 'container') {
      const headerHeight = spec.headerHeight != null ? spec.headerHeight : 42;
      return {
        inherit: 'rect',
        markup: [
          { tagName: 'rect', selector: 'body' },
          { tagName: 'rect', selector: 'header' },
          { tagName: 'text', selector: 'label' }
        ],
        attrs: {
          body: {
            refWidth: '100%',
            refHeight: '100%',
            fill,
            stroke,
            strokeWidth,
            strokeDasharray: dash !== null ? dash : '8,4',
            rx: spec.radius != null ? spec.radius : 8,
            ry: spec.radius != null ? spec.radius : 8,
            pointerEvents: 'none'
          },
          header: {
            refWidth: '100%',
            height: headerHeight,
            x: 0,
            y: 0,
            rx: spec.radius != null ? spec.radius : 8,
            ry: spec.radius != null ? spec.radius : 8,
            fill: spec.headerFill || 'rgba(255,255,255,0.82)',
            stroke,
            strokeWidth: 1.5,
            cursor: 'move',
            pointerEvents: 'all'
          },
          label: {
            refX: '50%',
            refY: Math.round(headerHeight / 2),
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 15,
            fontWeight: 700,
            fill: titleColor,
            fontFamily: FONT_FAMILY,
            cursor: 'move',
            pointerEvents: 'all'
          }
        }
      };
    }

    if (base === 'circle') {
      const size = spec.width || 32;
      const r = Math.floor(size / 2) - 1;
      return {
        width: size,
        height: size,
        markup: [
          { tagName: 'circle', selector: 'body' },
          { tagName: 'text', selector: 'title' },
          { tagName: 'text', selector: 'tag' }
        ],
        attrs: {
          body: {
            cx: size / 2,
            cy: size / 2,
            r,
            fill,
            stroke,
            strokeWidth,
            strokeDasharray: dash
          },
          title: {
            x: size / 2,
            y: size / 2,
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 12,
            fontWeight: 600,
            fill: titleColor,
            fontFamily: FONT_FAMILY
          },
          tag: {
            x: size + 10,
            y: size / 2,
            textAnchor: 'start',
            textVerticalAnchor: 'middle',
            fontSize: 11,
            fontStyle: 'italic',
            fill: subtitleColor,
            fontFamily: FONT_FAMILY,
            pointerEvents: 'all'
          }
        }
      };
    }

    if (base === 'bullseye') {
      const size = spec.width || 34;
      const half = size / 2;
      return {
        width: size,
        height: size,
        markup: [
          { tagName: 'circle', selector: 'body' },
          { tagName: 'circle', selector: 'inner' },
          { tagName: 'text', selector: 'tag' }
        ],
        attrs: {
          body: {
            cx: half,
            cy: half,
            r: half - 2,
            fill: '#ffffff',
            stroke,
            strokeWidth: 3
          },
          inner: {
            cx: half,
            cy: half,
            r: Math.max(4, half - 7.5),
            fill: spec.innerFill || '#1f2937',
            pointerEvents: 'none'
          },
          tag: {
            x: size + 10,
            y: half,
            textAnchor: 'start',
            textVerticalAnchor: 'middle',
            fontSize: 11,
            fontStyle: 'italic',
            fill: subtitleColor,
            fontFamily: FONT_FAMILY,
            pointerEvents: 'all'
          }
        }
      };
    }

    if (base === 'diamond') {
      return {
        inherit: 'polygon',
        markup: [
          { tagName: 'polygon', selector: 'body' },
          { tagName: 'text', selector: 'title' },
          { tagName: 'text', selector: 'tag' }
        ],
        attrs: {
          body: {
            refPoints: '0,10 10,0 20,10 10,20',
            fill,
            stroke,
            strokeWidth,
            strokeDasharray: dash
          },
          title: {
            refX: '50%',
            refY: '50%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 12.5,
            fontWeight: 600,
            fill: titleColor,
            fontFamily: FONT_FAMILY
          },
          tag: {
            refX: '100%',
            refX2: 10,
            refY: '50%',
            textAnchor: 'start',
            textVerticalAnchor: 'middle',
            fontSize: 10.5,
            fontStyle: 'italic',
            fill: subtitleColor,
            fontFamily: FONT_FAMILY,
            pointerEvents: 'all'
          }
        }
      };
    }

    if (base === 'ellipse') {
      return {
        inherit: 'ellipse',
        markup: [
          { tagName: 'ellipse', selector: 'body' },
          { tagName: 'text', selector: 'title' },
          { tagName: 'text', selector: 'subtitle' },
          { tagName: 'text', selector: 'tag' }
        ],
        attrs: {
          body: {
            refCx: '50%',
            refCy: '50%',
            refRx: '50%',
            refRy: '50%',
            fill,
            stroke,
            strokeWidth,
            strokeDasharray: dash
          },
          title: {
            refX: '50%',
            refY: '50%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 13,
            fontWeight: 600,
            fill: titleColor,
            fontFamily: FONT_FAMILY
          },
          subtitle: {
            refX: '50%',
            refY: '70%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: 10.5,
            fill: subtitleColor,
            fontFamily: FONT_FAMILY
          },
          tag: {
            refX: '50%',
            refY: -12,
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: 10.5,
            fontStyle: 'italic',
            fill: subtitleColor,
            fontFamily: FONT_FAMILY
          }
        }
      };
    }

    if (base === 'parallelogram') {
      return {
        inherit: 'polygon',
        markup: [
          { tagName: 'polygon', selector: 'body' },
          { tagName: 'text', selector: 'title' },
          { tagName: 'text', selector: 'subtitle' }
        ],
        attrs: {
          body: {
            refPoints: '14,0 100,0 86,100 0,100',
            fill,
            stroke,
            strokeWidth,
            strokeDasharray: dash
          },
          title: {
            refX: '50%',
            refY: '50%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 13,
            fontWeight: 600,
            fill: titleColor,
            fontFamily: FONT_FAMILY
          },
          subtitle: {
            refX: '50%',
            refY: '70%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: 11,
            fill: subtitleColor,
            fontFamily: FONT_FAMILY
          }
        }
      };
    }

    if (base === 'actor') {
      return {
        width: spec.width || 64,
        height: spec.height || 100,
        markup: [
          { tagName: 'rect', selector: 'hitarea' },
          { tagName: 'circle', selector: 'head' },
          { tagName: 'path', selector: 'stick' },
          { tagName: 'text', selector: 'title' }
        ],
        attrs: {
          hitarea: {
            refWidth: '100%',
            refHeight: '100%',
            fill: 'transparent',
            stroke: 'none'
          },
          head: {
            cx: 32,
            cy: 16,
            r: 12,
            fill: '#ffffff',
            stroke,
            strokeWidth: 2.2
          },
          stick: {
            d: 'M 32 28 L 32 56 M 14 38 L 50 38 M 32 56 L 16 76 M 32 56 L 48 76',
            fill: 'none',
            stroke,
            strokeWidth: 2.2,
            strokeLinecap: 'round',
            strokeLinejoin: 'round'
          },
          title: {
            x: 32,
            y: 92,
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 13,
            fontWeight: 600,
            fill: titleColor,
            fontFamily: FONT_FAMILY
          }
        }
      };
    }

    if (base === 'cylinder') {
      return {
        width: spec.width || 130,
        height: spec.height || 82,
        markup: [
          { tagName: 'path', selector: 'body' },
          { tagName: 'ellipse', selector: 'top' },
          { tagName: 'text', selector: 'title' },
          { tagName: 'text', selector: 'subtitle' }
        ],
        attrs: {
          body: {
            refD: 'M 0 12 L 0 70 C 0 80 130 80 130 70 L 130 12 Z',
            fill,
            stroke,
            strokeWidth
          },
          top: {
            refCx: '50%',
            cy: 12,
            refRx: '50%',
            ry: 10,
            fill: spec.topFill || '#e0f2fe',
            stroke,
            strokeWidth
          },
          title: {
            refX: '50%',
            refY: '54%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 13,
            fontWeight: 600,
            fill: titleColor,
            fontFamily: FONT_FAMILY
          },
          subtitle: {
            refX: '50%',
            refY: '75%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: 10.5,
            fill: subtitleColor,
            fontFamily: FONT_FAMILY
          }
        }
      };
    }

    if (base === 'note') {
      return {
        inherit: 'rect',
        markup: [
          { tagName: 'rect', selector: 'body' },
          { tagName: 'text', selector: 'title' },
          { tagName: 'text', selector: 'subtitle' }
        ],
        attrs: {
          body: {
            refWidth: '100%',
            refHeight: '100%',
            rx: 4,
            ry: 4,
            fill: spec.fill || '#fef9c3',
            stroke: spec.stroke || '#eab308',
            strokeWidth: 1.8,
            strokeDasharray: dash
          },
          title: {
            refX: '50%',
            refY: '50%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: spec.fontSize || 12.5,
            fontWeight: 600,
            fill: '#713f12',
            fontFamily: FONT_FAMILY
          },
          subtitle: {
            refX: '50%',
            refY: '70%',
            textAnchor: 'middle',
            textVerticalAnchor: 'middle',
            fontSize: 10.5,
            fill: '#854d0e',
            fontFamily: FONT_FAMILY
          }
        }
      };
    }

    if (base === 'bar') {
      return {
        inherit: 'rect',
        markup: [
          { tagName: 'rect', selector: 'body' },
          { tagName: 'text', selector: 'tag' }
        ],
        attrs: {
          body: {
            refWidth: '100%',
            refHeight: '100%',
            rx: 3,
            ry: 3,
            fill: spec.fill || '#1f2937',
            stroke: spec.stroke || '#1f2937',
            strokeWidth: 1
          },
          tag: {
            refX: '100%',
            refX2: 12,
            refY: '50%',
            textAnchor: 'start',
            textVerticalAnchor: 'middle',
            fontSize: 10.5,
            fontStyle: 'italic',
            fill: subtitleColor,
            fontFamily: FONT_FAMILY,
            pointerEvents: 'all'
          }
        }
      };
    }

    // Default: 'rect' or 'rounded'
    const radius = spec.radius != null ? spec.radius : (base === 'rounded' ? 14 : 10);
    return {
      inherit: 'rect',
      markup: [
        { tagName: 'rect', selector: 'body' },
        { tagName: 'text', selector: 'title' },
        { tagName: 'text', selector: 'subtitle' },
        { tagName: 'text', selector: 'tag' }
      ],
      attrs: {
        body: {
          refWidth: '100%',
          refHeight: '100%',
          rx: radius,
          ry: radius,
          fill,
          stroke,
          strokeWidth,
          strokeDasharray: dash
        },
        title: {
          refX: '50%',
          refY: '50%',
          textAnchor: 'middle',
          textVerticalAnchor: 'middle',
          fontSize: spec.fontSize || 13.5,
          fontWeight: spec.titleWeight || 600,
          fill: titleColor,
          fontFamily: FONT_FAMILY
        },
        subtitle: {
          refX: '50%',
          refY: '69%',
          textAnchor: 'middle',
          textVerticalAnchor: 'middle',
          fontSize: 11,
          fontWeight: 400,
          fill: subtitleColor,
          fontFamily: FONT_FAMILY
        },
        tag: {
          refX: '100%',
          refX2: 10,
          refY: '50%',
          textAnchor: 'start',
          textVerticalAnchor: 'middle',
          fontSize: 10.5,
          fontStyle: 'italic',
          fill: subtitleColor,
          fontFamily: FONT_FAMILY,
          pointerEvents: 'all'
        }
      }
    };
  }

  function defaultEditableFields(spec) {
    if (spec.editableFields) return spec.editableFields;
    const base = spec.base || (spec.kind === 'container' ? 'container' : 'rect');

    if (spec.kind === 'container' || base === 'container') {
      return {
        primary: { selector: 'label', label: 'Container Title', rows: 1 }
      };
    }
    if (base === 'circle' || base === 'bullseye' || base === 'bar') {
      return {
        primary: { selector: 'tag', label: 'Stereotype / Label', rows: 1 }
      };
    }
    if (base === 'actor') {
      return {
        primary: { selector: 'title', label: 'Actor Name', rows: 1 }
      };
    }
    if (base === 'diamond') {
      return {
        primary: { selector: 'title', label: 'Condition Text', rows: 2 },
        secondary: { selector: 'tag', label: 'Stereotype Tag' }
      };
    }
    return {
      primary: { selector: 'title', label: 'Label', rows: 2 },
      secondary: { selector: 'subtitle', label: 'Subtitle (optional)', adjustTitleY: true }
    };
  }

  // =========================================================================
  // 3. Public Registration Functions: defineObject / defineLine / defineContainer
  // =========================================================================
  function defineObject(name, spec) {
    if (!name || typeof name !== 'string') {
      throw new Error('defineObject requires a string name.');
    }
    const cfg = Object.assign({}, spec || {});
    const kind = cfg.kind || 'node';

    if (kind === 'line' || kind === 'edge') {
      lineRegistry.set(name, {
        name,
        stroke: cfg.stroke || '#5B8FF9',
        strokeWidth: cfg.strokeWidth != null ? cfg.strokeWidth : 2,
        dashed: cfg.dashed || false,
        router: cfg.router || 'manhattan',
        connector: cfg.connector || 'rounded',
        targetArrow: cfg.targetArrow !== undefined ? cfg.targetArrow : 'block',
        sourceArrow: cfg.sourceArrow !== undefined ? cfg.sourceArrow : 'none',
        defaultLabel: cfg.defaultLabel || '',
        labelColor: cfg.labelColor || null,
        padding: cfg.padding || 20
      });
      return;
    }

    const x6ShapeName = kind === 'container' ? `container:${name}` : `node:${name}`;
    const normalized = Object.assign({}, cfg, {
      name,
      kind,
      x6ShapeName,
      resizable: cfg.resizable !== false,
      editableFields: defaultEditableFields(cfg)
    });

    objectRegistry.set(name, normalized);

    // If AntV X6 is already loaded, register immediately
    if (global.X6 && global.X6.Graph) {
      global.X6.Graph.registerNode(x6ShapeName, buildX6ShapeDefinition(normalized), true);
      registeredX6Shapes.add(x6ShapeName);
    }
  }

  function defineLine(name, spec) {
    defineObject(name, Object.assign({}, spec, { kind: 'line' }));
  }

  function defineContainer(name, spec) {
    defineObject(name, Object.assign({}, spec, { kind: 'container' }));
  }

  function syncRegistryToX6(Graph) {
    objectRegistry.forEach((spec) => {
      if (!registeredX6Shapes.has(spec.x6ShapeName)) {
        Graph.registerNode(spec.x6ShapeName, buildX6ShapeDefinition(spec), true);
        registeredX6Shapes.add(spec.x6ShapeName);
      }
    });
  }

  // =========================================================================
  // 4. Built-in Reusable Presets (Activity, Flowchart, Use-Case, Architecture)
  // =========================================================================
  function registerBuiltInPresets() {
    // --- Containers ---
    defineContainer('swimlane', {
      fill: '#f0f9ff',
      stroke: '#5B8FF9',
      dashed: '8,4',
      headerHeight: 42
    });

    defineContainer('system-boundary', {
      fill: 'rgba(255,255,255,0.75)',
      stroke: '#475569',
      dashed: false,
      radius: 12,
      headerHeight: 40,
      headerFill: '#f1f5f9'
    });

    // --- Activity & Flowchart Nodes ---
    defineObject('start', {
      base: 'circle',
      width: 32,
      height: 32,
      fill: '#1f2937',
      stroke: '#1f2937',
      strokeWidth: 1,
      resizable: false
    });

    defineObject('end', {
      base: 'bullseye',
      width: 34,
      height: 34,
      stroke: '#1f2937',
      innerFill: '#1f2937',
      resizable: false
    });

    defineObject('action', {
      base: 'rounded',
      width: 180,
      height: 62,
      radius: 14,
      fill: '#ffffff',
      stroke: '#5B8FF9'
    });

    defineObject('process', {
      base: 'rect',
      width: 180,
      height: 62,
      radius: 8,
      fill: '#ffffff',
      stroke: '#5B8FF9'
    });

    defineObject('decision', {
      base: 'diamond',
      width: 104,
      height: 96,
      fill: '#fef3c7',
      stroke: '#f59e0b'
    });

    defineObject('merge', {
      base: 'diamond',
      width: 28,
      height: 28,
      fill: '#1f2937',
      stroke: '#1f2937',
      resizable: false,
      editableFields: {
        primary: { selector: 'tag', label: 'Label / Tag', rows: 1 }
      }
    });

    defineObject('highlight', {
      base: 'rect',
      width: 360,
      height: 80,
      radius: 10,
      fill: '#dcfce7',
      stroke: '#10b981',
      strokeWidth: 3,
      titleColor: '#16a34a',
      titleWeight: 700,
      fontSize: 14.5,
      editableFields: {
        primary: { selector: 'title', label: 'Heading', rows: 1 },
        secondary: { selector: 'subtitle', label: 'Description', adjustTitleY: true }
      }
    });

    defineObject('bar', {
      base: 'bar',
      width: 110,
      height: 10,
      fill: '#1f2937',
      stroke: '#1f2937',
      resizable: false
    });

    defineObject('io', {
      base: 'parallelogram',
      width: 180,
      height: 60,
      fill: '#f0f9ff',
      stroke: '#0284c7'
    });

    defineObject('database', {
      base: 'cylinder',
      width: 140,
      height: 84,
      fill: '#f0f9ff',
      topFill: '#bae6fd',
      stroke: '#0284c7'
    });

    defineObject('note', {
      base: 'note',
      width: 180,
      height: 64,
      fill: '#fef9c3',
      stroke: '#eab308'
    });

    // --- Use-Case Nodes ---
    defineObject('actor', {
      base: 'actor',
      width: 64,
      height: 100,
      stroke: '#334155',
      resizable: false
    });

    defineObject('usecase', {
      base: 'ellipse',
      width: 180,
      height: 70,
      fill: '#eff6ff',
      stroke: '#3b82f6'
    });

    // --- Built-in Line Presets ---
    defineLine('solid', {
      stroke: '#5B8FF9',
      dashed: false,
      targetArrow: 'block',
      router: 'manhattan'
    });

    defineLine('dashed', {
      stroke: '#6b7280',
      dashed: '5,4',
      targetArrow: 'block',
      router: 'manhattan'
    });

    defineLine('association', {
      stroke: '#334155',
      dashed: false,
      targetArrow: 'none',
      router: 'normal',
      connector: 'normal'
    });

    defineLine('include', {
      stroke: '#64748b',
      dashed: '6,4',
      targetArrow: 'open',
      router: 'normal',
      connector: 'normal',
      defaultLabel: '«include»',
      labelColor: '#475569'
    });

    defineLine('extend', {
      stroke: '#059669',
      dashed: '6,4',
      targetArrow: 'open',
      router: 'normal',
      connector: 'normal',
      defaultLabel: '«extend»',
      labelColor: '#059669'
    });

    defineLine('inheritance', {
      stroke: '#334155',
      dashed: false,
      targetArrow: 'hollow',
      router: 'manhattan'
    });

    defineLine('bidirectional', {
      stroke: '#5B8FF9',
      dashed: false,
      sourceArrow: 'block',
      targetArrow: 'block',
      router: 'manhattan'
    });
  }

  registerBuiltInPresets();

  // =========================================================================
  // 5. Auto-Mount Fixed UI Shell (Header, Canvas, Toolbox, FAB, Editor, Toast)
  // =========================================================================
  function ensureUIShell(titleText) {
    if (document.getElementById('graph-container')) {
      const existingTitle = document.getElementById('diagram-title');
      if (existingTitle && titleText) existingTitle.textContent = titleText;
      return;
    }

    const shellHTML = `
  <div class="floating-header">
    <div id="diagram-title" class="diagram-title" contenteditable="true" spellcheck="false" title="Click to edit title"></div>
    <div class="hint-bar">
      <span>Drag canvas (or right-drag) to pan</span>
      <span class="hint-dot"></span>
      <span>Scroll to zoom</span>
      <span class="hint-dot"></span>
      <span>Drag nodes &amp; containers</span>
      <span class="hint-dot"></span>
      <span>Click line to reshape</span>
      <span class="hint-dot"></span>
      <span>Double-click (or F2) to edit text</span>
    </div>
  </div>

  <div id="graph-container"></div>

  <div class="selection-pill" id="selection-pill">
    <span class="selection-pill-name" id="selection-pill-name">Selected element</span>
    <button type="button" class="selection-pill-btn" id="btn-quick-edit">
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
      <span>Edit Text</span>
    </button>
  </div>

  <div class="canvas-controls" id="canvas-controls" aria-label="Canvas controls">
    <button type="button" class="ctrl-btn toolbox-anchor" id="btn-toolbox-toggle" title="Canvas Tools (auto-hides when idle, hover or interact to open)">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
        <line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/>
        <line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>
        <line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/>
        <line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>
      </svg>
      <span class="toolbox-status-dot" aria-hidden="true"></span>
    </button>

    <div class="toolbox-tray" id="toolbox-tray">
      <div class="toolbox-tray-inner">
        <div class="ctrl-divider"></div>
        <button type="button" class="ctrl-btn" id="btn-undo" title="Undo (Ctrl+Z)" disabled>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"/></svg>
        </button>
        <button type="button" class="ctrl-btn" id="btn-redo" title="Redo (Ctrl+Y)" disabled>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 7v6h-6"/><path d="M3 17a9 9 0 0 1 9-9 9 9 0 0 1 6 2.3L21 13"/></svg>
        </button>
        <div class="ctrl-divider"></div>
        <button type="button" class="ctrl-btn" id="btn-zoom-out" title="Zoom Out">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="5" y1="12" x2="19" y2="12"/></svg>
        </button>
        <button type="button" class="ctrl-btn zoom-readout" id="btn-zoom-reset" title="Reset Zoom to 100%">100%</button>
        <button type="button" class="ctrl-btn" id="btn-zoom-in" title="Zoom In">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
        </button>
        <div class="ctrl-divider"></div>
        <button type="button" class="ctrl-btn" id="btn-fit" title="Fit Diagram to Screen">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg>
          <span>Fit</span>
        </button>
        <button type="button" class="ctrl-btn" id="btn-reset-layout" title="Restore Original Layout">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/></svg>
          <span>Reset</span>
        </button>
      </div>
    </div>
  </div>

  <div class="fab-wrapper" id="fab-wrapper">
    <div class="fab-menu" id="fab-menu" role="menu" aria-label="Export options">
      <div class="fab-menu-header">
        <span>Export Settings</span>
        <span class="export-dims-badge" id="export-dims-badge">-- &times; -- px</span>
      </div>

      <div class="export-settings-panel" id="export-settings-panel">
        <div class="setting-row">
          <div class="setting-label-line">
            <span>Resolution Scale</span>
            <span class="setting-value-tag" id="export-scale-label">3x (Ultra)</span>
          </div>
          <div class="segmented-group" id="scale-selector" role="group" aria-label="Export resolution scale">
            <button type="button" class="seg-btn" data-scale="1">1x</button>
            <button type="button" class="seg-btn" data-scale="2">2x</button>
            <button type="button" class="seg-btn active" data-scale="3">3x</button>
            <button type="button" class="seg-btn" data-scale="4">4x</button>
          </div>
        </div>

        <div class="setting-row">
          <div class="setting-label-line">
            <span>Image Quality</span>
            <span class="setting-value-tag" id="export-quality-label">100%</span>
          </div>
          <input type="range" id="export-quality-slider" class="quality-slider" min="50" max="100" step="5" value="100" aria-label="Export image quality" />
        </div>

        <div class="setting-row">
          <div class="setting-label-line">
            <span>PNG Background</span>
            <span class="setting-value-tag" id="export-bg-label">White</span>
          </div>
          <div class="segmented-group two-col" id="bg-selector" role="group" aria-label="PNG background mode">
            <button type="button" class="seg-btn active" data-bg="white">White</button>
            <button type="button" class="seg-btn" data-bg="transparent">Transparent</button>
          </div>
        </div>
      </div>

      <div class="fab-menu-divider"></div>

      <button type="button" class="fab-menu-item" id="btn-save-png" role="menuitem">
        <span class="fab-menu-icon png">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>
        </span>
        <span class="fab-menu-text">
          <span class="fab-menu-title">Save as PNG</span>
          <span class="fab-menu-sub" id="png-sub-label">3x &middot; Lossless &middot; White BG</span>
        </span>
      </button>

      <button type="button" class="fab-menu-item" id="btn-save-jpg" role="menuitem">
        <span class="fab-menu-icon jpg">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><path d="M3 16l5-5 4 4 3-3 6 6"/><circle cx="8.5" cy="8.5" r="1.5"/></svg>
        </span>
        <span class="fab-menu-text">
          <span class="fab-menu-title">Save as JPG</span>
          <span class="fab-menu-sub" id="jpg-sub-label">3x &middot; 100% Quality</span>
        </span>
      </button>

      <button type="button" class="fab-menu-item" id="btn-save-pdf" role="menuitem">
        <span class="fab-menu-icon pdf">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
        </span>
        <span class="fab-menu-text">
          <span class="fab-menu-title">Save as PDF</span>
          <span class="fab-menu-sub" id="pdf-sub-label">3x &middot; Lossless Document</span>
        </span>
      </button>
    </div>

    <button type="button" class="fab-button" id="fab-toggle" aria-haspopup="true" aria-expanded="false" title="Export Diagram & Quality Settings">
      <svg class="icon-export" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
        <polyline points="7 10 12 15 17 10"/>
        <line x1="12" y1="15" x2="12" y2="3"/>
      </svg>
      <svg class="icon-close" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round">
        <line x1="18" y1="6" x2="6" y2="18"/>
        <line x1="6" y1="6" x2="18" y2="18"/>
      </svg>
    </button>
  </div>

  <div class="inline-editor" id="inline-editor">
    <div id="editor-primary-wrap">
      <label class="inline-editor-label" id="editor-primary-label" for="editor-primary">Label</label>
      <textarea id="editor-primary" rows="2"></textarea>
    </div>
    <div id="editor-secondary-wrap" style="display: none;">
      <label class="inline-editor-label" id="editor-secondary-label" for="editor-secondary">Subtitle / Tag</label>
      <input type="text" id="editor-secondary" />
    </div>
    <div class="inline-editor-tip">Enter to apply &middot; Shift+Enter for new line &middot; Esc to cancel</div>
    <div class="inline-editor-actions">
      <button type="button" class="editor-btn cancel" id="editor-cancel">Cancel</button>
      <button type="button" class="editor-btn save" id="editor-save">Apply</button>
    </div>
  </div>

  <div class="toast" id="toast"></div>
`;

    document.body.insertAdjacentHTML('afterbegin', shellHTML);
    const titleEl = document.getElementById('diagram-title');
    if (titleEl) titleEl.textContent = titleText || 'Interactive Diagram';
  }

  // =========================================================================
  // 6. Main Engine: createDiagram(config)
  // =========================================================================
  function createDiagram(config) {
    const cfg = Object.assign({
      title: 'Interactive Diagram',
      exportName: 'diagram',
      containers: [],
      swimlanes: [], // alias for containers
      nodes: [],
      lines: [],
      edges: []      // alias for lines
    }, config || {});

    if (cfg.theme) {
      const root = document.documentElement.style;
      if (cfg.theme.accent) root.setProperty('--ds-accent', cfg.theme.accent);
      if (cfg.theme.accentDark) root.setProperty('--ds-accent-dark', cfg.theme.accentDark);
      if (cfg.theme.bg) root.setProperty('--ds-bg', cfg.theme.bg);
    }

    ensureUIShell(cfg.title);
    document.title = cfg.title;

    const container = document.getElementById('graph-container');
    const titleElDom = document.getElementById('diagram-title');
    const canvasControls = document.getElementById('canvas-controls');
    const btnToolboxToggle = document.getElementById('btn-toolbox-toggle');
    const zoomReadout = document.getElementById('btn-zoom-reset');
    const btnZoomIn = document.getElementById('btn-zoom-in');
    const btnZoomOut = document.getElementById('btn-zoom-out');
    const btnFit = document.getElementById('btn-fit');
    const btnResetLayout = document.getElementById('btn-reset-layout');
    const btnUndo = document.getElementById('btn-undo');
    const btnRedo = document.getElementById('btn-redo');

    const selectionPill = document.getElementById('selection-pill');
    const selectionPillName = document.getElementById('selection-pill-name');
    const btnQuickEdit = document.getElementById('btn-quick-edit');

    const fabWrapper = document.getElementById('fab-wrapper');
    const fabMenu = document.getElementById('fab-menu');
    const fabToggle = document.getElementById('fab-toggle');
    const exportDimsBadge = document.getElementById('export-dims-badge');
    const exportScaleLabel = document.getElementById('export-scale-label');
    const scaleSelector = document.getElementById('scale-selector');
    const exportQualityLabel = document.getElementById('export-quality-label');
    const exportQualitySlider = document.getElementById('export-quality-slider');
    const exportBgLabel = document.getElementById('export-bg-label');
    const bgSelector = document.getElementById('bg-selector');
    const pngSubLabel = document.getElementById('png-sub-label');
    const jpgSubLabel = document.getElementById('jpg-sub-label');
    const pdfSubLabel = document.getElementById('pdf-sub-label');
    const btnSavePng = document.getElementById('btn-save-png');
    const btnSaveJpg = document.getElementById('btn-save-jpg');
    const btnSavePdf = document.getElementById('btn-save-pdf');

    const editorEl = document.getElementById('inline-editor');
    const primaryWrap = document.getElementById('editor-primary-wrap');
    const primaryLabel = document.getElementById('editor-primary-label');
    const primaryInput = document.getElementById('editor-primary');
    const secondaryWrap = document.getElementById('editor-secondary-wrap');
    const secondaryLabel = document.getElementById('editor-secondary-label');
    const secondaryInput = document.getElementById('editor-secondary');
    const btnEditorSave = document.getElementById('editor-save');
    const btnEditorCancel = document.getElementById('editor-cancel');
    const toastEl = document.getElementById('toast');

    let activeEdge = null;
    let selectedTarget = null;
    let editingTarget = null;
    let toastTimer = null;
    let toolboxIdleTimer = null;
    let isToolboxHovered = false;
    let isToolboxFocused = false;

    const exportConfig = { scale: 3, quality: 1.0, bg: 'white' };

    function showToast(msg) {
      toastEl.textContent = msg;
      toastEl.classList.add('show');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2400);
    }

    if (!global.X6) {
      container.innerHTML =
        '<div style="padding:40px;text-align:center;font-size:16px;color:#b91c1c;">Failed to load AntV X6 library from CDN. Please check your internet connection and reload.</div>';
      return null;
    }

    const { Graph } = global.X6;
    syncRegistryToX6(Graph);

    // --- Toolbox Auto-Collapse ---
    function scheduleToolboxCollapse(delayMs) {
      clearTimeout(toolboxIdleTimer);
      if (isToolboxHovered || isToolboxFocused) return;
      toolboxIdleTimer = setTimeout(() => {
        if (!isToolboxHovered && !isToolboxFocused) {
          canvasControls.classList.add('collapsed');
        }
      }, typeof delayMs === 'number' ? delayMs : TOOLBOX_IDLE_MS);
    }

    function wakeToolbox(delayMs) {
      canvasControls.classList.remove('collapsed');
      scheduleToolboxCollapse(delayMs);
    }

    canvasControls.addEventListener('pointerenter', () => {
      isToolboxHovered = true;
      clearTimeout(toolboxIdleTimer);
      canvasControls.classList.remove('collapsed');
    });
    canvasControls.addEventListener('pointerleave', () => {
      isToolboxHovered = false;
      scheduleToolboxCollapse(TOOLBOX_LEAVE_MS);
    });
    canvasControls.addEventListener('focusin', () => {
      isToolboxFocused = true;
      clearTimeout(toolboxIdleTimer);
      canvasControls.classList.remove('collapsed');
    });
    canvasControls.addEventListener('focusout', (e) => {
      if (!canvasControls.contains(e.relatedTarget)) {
        isToolboxFocused = false;
        scheduleToolboxCollapse(TOOLBOX_LEAVE_MS);
      }
    });
    btnToolboxToggle.addEventListener('click', (e) => {
      e.stopPropagation();
      if (canvasControls.classList.contains('collapsed')) {
        wakeToolbox(TOOLBOX_IDLE_MS);
      } else {
        clearTimeout(toolboxIdleTimer);
        isToolboxFocused = false;
        canvasControls.classList.add('collapsed');
      }
    });

    // --- Initialize X6 Graph ---
    const graph = new Graph({
      container,
      autoResize: true,
      background: { color: (cfg.theme && cfg.theme.bg) || '#f8fafc' },
      grid: {
        size: 16,
        visible: true,
        type: 'dot',
        args: { color: '#cbd5e1', thickness: 1.2 }
      },
      panning: { enabled: true, eventTypes: ['leftMouseDown', 'rightMouseDown'] },
      mousewheel: false,
      snapline: { enabled: true, sharp: true },
      history: { enabled: true },
      selecting: {
        enabled: true,
        rubberband: false,
        showNodeSelectionBox: true,
        showEdgeSelectionBox: false
      },
      resizing: {
        enabled(node) {
          const d = node.getData() || {};
          return d.resizable !== false;
        },
        minWidth: 60,
        minHeight: 36,
        orthogonal: true,
        preserveAspectRatio: false
      },
      interacting: {
        nodeMovable: true,
        edgeMovable: true,
        edgeLabelMovable: true,
        vertexMovable: true,
        vertexAddable: true,
        vertexDeletable: true
      }
    });

    container.addEventListener('contextmenu', (e) => e.preventDefault());

    // --- Cursor-Anchored Zoom ---
    function updateZoomReadout() {
      zoomReadout.textContent = Math.round(graph.zoom() * 100) + '%';
    }

    function applyZoomAtPoint(targetScale, clientX, clientY) {
      const oldScale = graph.zoom();
      const newScale = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, targetScale));
      if (Math.abs(newScale - oldScale) < 0.0005) {
        updateZoomReadout();
        return;
      }
      const rect = container.getBoundingClientRect();
      const mx = clientX - rect.left;
      const my = clientY - rect.top;
      const { tx, ty } = graph.translate();
      const gx = (mx - tx) / oldScale;
      const gy = (my - ty) / oldScale;
      graph.zoomTo(newScale);
      graph.translate(mx - gx * newScale, my - gy * newScale);
      updateZoomReadout();
    }

    function zoomByStep(direction) {
      const rect = container.getBoundingClientRect();
      const factor = direction > 0 ? 1.15 : 1 / 1.15;
      applyZoomAtPoint(graph.zoom() * factor, rect.left + rect.width / 2, rect.top + rect.height / 2);
    }

    container.addEventListener('wheel', (e) => {
      e.preventDefault();
      wakeToolbox();
      let delta = -e.deltaY;
      if (e.deltaMode === 1) delta *= 32;
      else if (e.deltaMode === 2) delta *= 400;
      if (delta === 0) return;

      const rawStep = delta * 0.0014;
      const clampedStep = Math.max(-0.22, Math.min(0.22, rawStep));
      const step = Math.abs(clampedStep) < 0.035 ? Math.sign(clampedStep) * 0.035 : clampedStep;
      applyZoomAtPoint(graph.zoom() * Math.exp(step), e.clientX, e.clientY);
    }, { passive: false });

    function fitView() {
      graph.zoomToFit({ padding: 72, minScale: MIN_ZOOM, maxScale: 1.0 });
      updateZoomReadout();
    }

    function updateHistoryButtons() {
      btnUndo.disabled = !graph.canUndo();
      btnRedo.disabled = !graph.canRedo();
    }

    function clearHistorySafe() {
      if (typeof graph.cleanHistory === 'function') graph.cleanHistory();
      else if (graph.history && typeof graph.history.clean === 'function') graph.history.clean();
    }

    function makeEdgeLabel(text, color, position) {
      return {
        attrs: {
          label: {
            text,
            fill: color || '#374151',
            fontSize: 11.5,
            fontWeight: 600,
            fontStyle: 'italic',
            fontFamily: FONT_FAMILY
          },
          body: {
            ref: 'label',
            fill: '#ffffff',
            fillOpacity: 0.94,
            stroke: 'none',
            rx: 4,
            ry: 4,
            refWidth: 10,
            refHeight: 6,
            refX: -5,
            refY: -3
          }
        },
        position: { distance: typeof position === 'number' ? position : 0.5 }
      };
    }

    // --- Populate Cells from Config ---
    function loadDiagram() {
      syncRegistryToX6(Graph);
      graph.clearCells();
      clearHistorySafe();

      const allContainers = [].concat(cfg.containers || [], cfg.swimlanes || []);
      const containerShapes = [];

      allContainers.forEach((c) => {
        const typeName = c.type || 'swimlane';
        const spec = objectRegistry.get(typeName) || objectRegistry.get('swimlane');
        containerShapes.push(spec.x6ShapeName);

        const attrs = {
          body: {},
          header: {},
          label: { text: c.title || '' }
        };
        if (c.fill) attrs.body.fill = c.fill;
        if (c.stroke) {
          attrs.body.stroke = c.stroke;
          attrs.header.stroke = c.stroke;
        }
        if (c.dashed !== undefined) {
          attrs.body.strokeDasharray = c.dashed === true ? '8,4' : (c.dashed || null);
        }
        if (c.attrs) Object.assign(attrs, c.attrs);

        graph.addNode({
          id: c.id,
          shape: spec.x6ShapeName,
          x: c.x,
          y: c.y,
          width: c.width || 380,
          height: c.height || 600,
          zIndex: 0,
          data: {
            objectType: typeName,
            kind: 'container',
            resizable: c.resizable !== false
          },
          attrs
        });
      });

      (cfg.nodes || []).forEach((n) => {
        const typeName = n.type || n.shape || 'action';
        const spec = objectRegistry.get(typeName);
        if (!spec) {
          console.warn(`[DiagramStudio] Unknown node type "${typeName}" for node "${n.id}". Falling back to "action".`);
        }
        const resolved = spec || objectRegistry.get('action');

        const nodeCfg = {
          id: n.id,
          shape: resolved.x6ShapeName,
          x: n.x,
          y: n.y,
          zIndex: 10,
          data: {
            objectType: resolved.name,
            kind: 'node',
            resizable: n.resizable !== undefined ? n.resizable : resolved.resizable
          },
          attrs: {}
        };

        if (n.width || resolved.width) nodeCfg.width = n.width || resolved.width;
        if (n.height || resolved.height) nodeCfg.height = n.height || resolved.height;

        // Style overrides
        const bodyAttr = {};
        if (n.fill) bodyAttr.fill = n.fill;
        if (n.stroke) bodyAttr.stroke = n.stroke;
        if (n.dashed !== undefined) bodyAttr.strokeDasharray = n.dashed === true ? '6,4' : (n.dashed || null);
        if (Object.keys(bodyAttr).length) nodeCfg.attrs.body = bodyAttr;

        if (resolved.base === 'actor' && n.stroke) {
          nodeCfg.attrs.head = { stroke: n.stroke };
          nodeCfg.attrs.stick = { stroke: n.stroke };
        }

        // Text fields
        const hasSub = Boolean(n.subtitle);
        if (n.title !== undefined) {
          nodeCfg.attrs.title = { text: n.title };
          if (resolved.editableFields && resolved.editableFields.secondary && resolved.editableFields.secondary.adjustTitleY) {
            nodeCfg.attrs.title.refY = hasSub ? '38%' : '50%';
          }
        }
        if (n.subtitle !== undefined) {
          nodeCfg.attrs.subtitle = { text: n.subtitle };
        }
        if (n.tag !== undefined) {
          nodeCfg.attrs.tag = { text: n.tag };
          if (n.tagLeft && resolved.base === 'bullseye') {
            nodeCfg.attrs.tag.x = -10;
            nodeCfg.attrs.tag.textAnchor = 'end';
          }
        }
        if (n.attrs) {
          Object.keys(n.attrs).forEach((k) => {
            nodeCfg.attrs[k] = Object.assign({}, nodeCfg.attrs[k], n.attrs[k]);
          });
        }

        graph.addNode(nodeCfg);
      });

      const allLines = [].concat(cfg.lines || [], cfg.edges || []);
      const uniqueContainerShapes = Array.from(new Set(containerShapes));

      allLines.forEach((e, idx) => {
        const lineType = e.type || (e.dashed ? 'dashed' : 'solid');
        const preset = lineRegistry.get(lineType) || lineRegistry.get('solid');

        const strokeColor = e.stroke || preset.stroke;
        const isDashed = e.dashed !== undefined ? e.dashed : preset.dashed;
        const dashVal = isDashed === true ? '5,4' : (typeof isDashed === 'string' ? isDashed : null);
        const targetArrow = e.targetArrow !== undefined ? e.targetArrow : preset.targetArrow;
        const sourceArrow = e.sourceArrow !== undefined ? e.sourceArrow : preset.sourceArrow;

        const sourceId = e.from || e.source;
        const targetId = e.to || e.target;
        const sourceObj = { cell: sourceId };
        const targetObj = { cell: targetId };

        if (e.sourceAnchor) sourceObj.anchor = e.sourceAnchor;
        else sourceObj.connectionPoint = 'boundary';

        if (e.targetAnchor) targetObj.anchor = e.targetAnchor;
        else targetObj.connectionPoint = 'boundary';

        const routerName = e.router || preset.router || 'manhattan';
        const routerArgs = {
          padding: e.padding || preset.padding || 20,
          excludeShapes: uniqueContainerShapes
        };
        if (e.startDirections) routerArgs.startDirections = e.startDirections;
        if (e.endDirections) routerArgs.endDirections = e.endDirections;

        const connectorName = e.connector || preset.connector || 'rounded';
        const connectorObj = connectorName === 'rounded'
          ? { name: 'rounded', args: { radius: 8 } }
          : { name: connectorName };

        const lineAttrs = {
          stroke: strokeColor,
          strokeWidth: e.strokeWidth || preset.strokeWidth || 2,
          strokeDasharray: dashVal,
          targetMarker: buildMarker(targetArrow, strokeColor),
          sourceMarker: buildMarker(sourceArrow, strokeColor)
        };

        const edgeConfig = {
          id: e.id || `line_${idx + 1}`,
          source: sourceObj,
          target: targetObj,
          zIndex: 5,
          router: routerName === 'normal' ? { name: 'normal' } : { name: routerName, args: routerArgs },
          connector: connectorObj,
          attrs: { line: lineAttrs },
          data: {
            labelColor: e.labelColor || preset.labelColor || strokeColor
          }
        };

        if (e.vertices && e.vertices.length) edgeConfig.vertices = e.vertices;

        const labelText = e.label !== undefined ? e.label : preset.defaultLabel;
        if (labelText) {
          edgeConfig.labels = [makeEdgeLabel(labelText, edgeConfig.data.labelColor, e.labelPos)];
        }

        graph.addEdge(edgeConfig);
      });

      clearHistorySafe();
      updateHistoryButtons();
    }

    // --- Selection Pill, Edge Reshaping & Generic Inline Editor ---
    function getSpecForNode(node) {
      const data = node.getData() || {};
      return objectRegistry.get(data.objectType) || null;
    }

    function getTargetDisplayName(target) {
      if (!target) return '';
      if (target.type === 'edge') {
        const labels = target.cell.getLabels();
        const txt = labels.length ? (labels[0].attrs?.label?.text || '') : '';
        return txt ? 'Line: ' + txt.replace(/\n/g, ' ') : 'Line (add label)';
      }
      const n = target.cell;
      const spec = getSpecForNode(n);
      const primarySel = spec?.editableFields?.primary?.selector || 'title';
      const val = n.attr(`${primarySel}/text`) || n.attr('label/text') || n.attr('tag/text') || spec?.name || 'Object';
      return String(val).replace(/\n/g, ' ');
    }

    function setSelectedTarget(target) {
      selectedTarget = target;
      if (target) {
        selectionPillName.textContent = getTargetDisplayName(target);
        selectionPill.classList.add('visible');
      } else {
        selectionPill.classList.remove('visible');
      }
    }

    function clearEdgeSelection() {
      if (activeEdge) {
        activeEdge.removeTools();
        activeEdge.attr('line/strokeWidth', 2);
        activeEdge = null;
      }
    }

    function positionEditor(clientX, clientY) {
      editorEl.classList.add('visible');
      const rect = editorEl.getBoundingClientRect();
      let left = Math.max(12, Math.min(window.innerWidth - rect.width - 12, clientX - rect.width / 2));
      let top = Math.max(12, Math.min(window.innerHeight - rect.height - 12, clientY - rect.height / 2));
      editorEl.style.left = left + 'px';
      editorEl.style.top = top + 'px';
    }

    function openNodeEditor(node, clientX, clientY) {
      editingTarget = { type: 'node', cell: node };
      const spec = getSpecForNode(node);
      const fields = (spec && spec.editableFields) || {
        primary: { selector: 'title', label: 'Label', rows: 2 }
      };

      primaryWrap.style.display = 'block';
      primaryLabel.textContent = fields.primary.label || 'Label';
      primaryInput.rows = fields.primary.rows || 2;
      primaryInput.value = node.attr(`${fields.primary.selector}/text`) || '';

      if (fields.secondary) {
        secondaryWrap.style.display = 'block';
        secondaryLabel.textContent = fields.secondary.label || 'Subtitle';
        secondaryInput.value = node.attr(`${fields.secondary.selector}/text`) || '';
      } else {
        secondaryWrap.style.display = 'none';
      }

      positionEditor(clientX, clientY);
      primaryInput.focus();
      primaryInput.select();
    }

    function openEdgeEditor(edge, clientX, clientY) {
      editingTarget = { type: 'edge', cell: edge };
      const labels = edge.getLabels();
      const existingText = labels.length ? (labels[0].attrs?.label?.text || '') : '';

      primaryWrap.style.display = 'block';
      primaryLabel.textContent = 'Line Label / Guard (leave empty to clear)';
      primaryInput.rows = 2;
      primaryInput.value = existingText;
      secondaryWrap.style.display = 'none';

      positionEditor(clientX, clientY);
      primaryInput.focus();
      primaryInput.select();
    }

    function openEditorForSelected() {
      if (!selectedTarget) return;
      const cx = window.innerWidth / 2;
      const cy = window.innerHeight / 2;
      if (selectedTarget.type === 'node') openNodeEditor(selectedTarget.cell, cx, cy);
      else openEdgeEditor(selectedTarget.cell, cx, cy);
    }

    function closeInlineEditor(commit) {
      if (!editingTarget) return;
      if (commit) {
        const val1 = primaryInput.value.trim();
        const val2 = secondaryInput.value.trim();

        if (editingTarget.type === 'node') {
          const node = editingTarget.cell;
          const spec = getSpecForNode(node);
          const fields = (spec && spec.editableFields) || {
            primary: { selector: 'title' }
          };
          node.attr(`${fields.primary.selector}/text`, val1);
          if (fields.secondary) {
            node.attr(`${fields.secondary.selector}/text`, val2);
            if (fields.secondary.adjustTitleY) {
              node.attr(`${fields.primary.selector}/refY`, val2 ? '38%' : '50%');
            }
          }
        } else if (editingTarget.type === 'edge') {
          const edge = editingTarget.cell;
          const labelColor = edge.getData()?.labelColor || edge.attr('line/stroke') || '#374151';
          const prevLabels = edge.getLabels();
          const prevPos = prevLabels.length && prevLabels[0].position ? prevLabels[0].position.distance : 0.5;
          edge.setLabels(val1 ? [makeEdgeLabel(val1, labelColor, prevPos)] : []);
        }

        if (selectedTarget && selectedTarget.cell === editingTarget.cell) {
          selectionPillName.textContent = getTargetDisplayName(selectedTarget);
        }
      }

      editingTarget = null;
      editorEl.classList.remove('visible');
    }

    // --- Export Bounds & Quality Controls ---
    function computeExportBounds() {
      const cells = graph.getCells();
      if (!cells.length) return null;

      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      cells.forEach((cell) => {
        const bbox = cell.getBBox();
        if (bbox && isFinite(bbox.x) && isFinite(bbox.y)) {
          minX = Math.min(minX, bbox.x);
          minY = Math.min(minY, bbox.y);
          maxX = Math.max(maxX, bbox.x + bbox.width);
          maxY = Math.max(maxY, bbox.y + bbox.height);
        }
      });

      const padX = 56, padTop = 78, padBottom = 48, rightExtra = 100;
      const width = Math.ceil((maxX - minX) + padX * 2 + rightExtra);
      const height = Math.ceil((maxY - minY) + padTop + padBottom);
      const effectiveScale = Math.min(exportConfig.scale, MAX_EXPORT_DIM / Math.max(width, height));

      return {
        minX, minY, padX, padTop, width, height, effectiveScale,
        pixelWidth: Math.round(width * effectiveScale),
        pixelHeight: Math.round(height * effectiveScale)
      };
    }

    function syncExportUI() {
      const pct = Math.round(exportConfig.quality * 100);
      const scaleTag = exportConfig.scale + 'x';
      const bgName = exportConfig.bg === 'transparent' ? 'Transparent' : 'White';

      exportScaleLabel.textContent = SCALE_NAMES[exportConfig.scale] || scaleTag;
      exportQualityLabel.textContent = pct + '%';
      exportBgLabel.textContent = bgName;

      pngSubLabel.textContent = `${scaleTag} · Lossless · ${bgName} BG`;
      jpgSubLabel.textContent = `${scaleTag} · ${pct}% Quality`;
      pdfSubLabel.textContent = pct === 100
        ? `${scaleTag} · Lossless Document`
        : `${scaleTag} · ${pct}% Compressed`;

      const bounds = computeExportBounds();
      if (bounds) exportDimsBadge.textContent = `${bounds.pixelWidth} × ${bounds.pixelHeight} px`;
    }

    scaleSelector.addEventListener('click', (e) => {
      const btn = e.target.closest('.seg-btn');
      if (!btn) return;
      e.stopPropagation();
      exportConfig.scale = parseFloat(btn.dataset.scale) || 3;
      scaleSelector.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b === btn));
      syncExportUI();
    });

    exportQualitySlider.addEventListener('input', (e) => {
      e.stopPropagation();
      exportConfig.quality = parseInt(exportQualitySlider.value, 10) / 100;
      syncExportUI();
    });

    bgSelector.addEventListener('click', (e) => {
      const btn = e.target.closest('.seg-btn');
      if (!btn) return;
      e.stopPropagation();
      exportConfig.bg = btn.dataset.bg === 'transparent' ? 'transparent' : 'white';
      bgSelector.querySelectorAll('.seg-btn').forEach((b) => b.classList.toggle('active', b === btn));
      syncExportUI();
    });

    fabMenu.addEventListener('click', (e) => e.stopPropagation());

    function closeFabMenu() {
      fabWrapper.classList.remove('open');
      fabToggle.setAttribute('aria-expanded', 'false');
    }

    fabToggle.addEventListener('click', (e) => {
      e.stopPropagation();
      closeInlineEditor(false);
      const isOpen = fabWrapper.classList.toggle('open');
      fabToggle.setAttribute('aria-expanded', String(isOpen));
      if (isOpen) syncExportUI();
    });

    document.addEventListener('click', (e) => {
      if (!fabWrapper.contains(e.target)) closeFabMenu();
    });

    // --- Graph Events & Shortcuts ---
    graph.on('translate', () => wakeToolbox());
    graph.on('scale', () => { updateZoomReadout(); wakeToolbox(); });
    graph.on('blank:mousedown', () => wakeToolbox());
    graph.on('node:mousedown', () => wakeToolbox());
    graph.on('node:moving', () => wakeToolbox());
    graph.on('node:moved', () => wakeToolbox());
    graph.on('node:resized', () => wakeToolbox());

    graph.on('node:click', ({ node }) => {
      clearEdgeSelection();
      closeFabMenu();
      setSelectedTarget({ type: 'node', cell: node });
      wakeToolbox();
    });

    graph.on('edge:click', ({ edge }) => {
      if (activeEdge && activeEdge !== edge) clearEdgeSelection();
      closeFabMenu();
      activeEdge = edge;
      edge.attr('line/strokeWidth', 2.8);
      edge.addTools([
        { name: 'vertices', args: { snapRadius: 12 } },
        { name: 'segments', args: { snapRadius: 12 } }
      ]);
      setSelectedTarget({ type: 'edge', cell: edge });
      wakeToolbox();
    });

    graph.on('blank:click', () => {
      clearEdgeSelection();
      setSelectedTarget(null);
      closeInlineEditor(false);
      closeFabMenu();
    });

    graph.on('node:dblclick', ({ node, e }) => {
      e.stopPropagation();
      closeFabMenu();
      setSelectedTarget({ type: 'node', cell: node });
      openNodeEditor(node, e.clientX, e.clientY);
      wakeToolbox();
    });

    graph.on('edge:dblclick', ({ edge, e }) => {
      e.stopPropagation();
      closeFabMenu();
      setSelectedTarget({ type: 'edge', cell: edge });
      openEdgeEditor(edge, e.clientX, e.clientY);
      wakeToolbox();
    });

    graph.on('history:change', () => { updateHistoryButtons(); wakeToolbox(); });
    if (graph.history && typeof graph.history.on === 'function') {
      graph.history.on('change', updateHistoryButtons);
    }

    btnQuickEdit.addEventListener('click', (e) => { e.stopPropagation(); openEditorForSelected(); });
    btnEditorSave.addEventListener('click', () => closeInlineEditor(true));
    btnEditorCancel.addEventListener('click', () => closeInlineEditor(false));

    primaryInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); closeInlineEditor(true); }
      else if (e.key === 'Escape') closeInlineEditor(false);
    });
    secondaryInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); closeInlineEditor(true); }
      else if (e.key === 'Escape') closeInlineEditor(false);
    });

    btnZoomIn.addEventListener('click', () => { zoomByStep(1); wakeToolbox(); });
    btnZoomOut.addEventListener('click', () => { zoomByStep(-1); wakeToolbox(); });
    zoomReadout.addEventListener('click', () => {
      graph.zoomTo(1);
      graph.centerContent();
      updateZoomReadout();
      wakeToolbox();
    });
    btnFit.addEventListener('click', () => { fitView(); wakeToolbox(); });
    btnUndo.addEventListener('click', () => { graph.undo(); wakeToolbox(); });
    btnRedo.addEventListener('click', () => { graph.redo(); wakeToolbox(); });
    btnResetLayout.addEventListener('click', () => {
      clearEdgeSelection();
      setSelectedTarget(null);
      closeInlineEditor(false);
      loadDiagram();
      fitView();
      wakeToolbox();
      showToast('Diagram layout restored');
    });

    window.addEventListener('keydown', (e) => {
      const tag = document.activeElement?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || document.activeElement?.isContentEditable) return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) graph.redo(); else graph.undo();
        wakeToolbox();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        graph.redo();
        wakeToolbox();
      } else if (e.key === 'F2' && selectedTarget) {
        e.preventDefault();
        openEditorForSelected();
      } else if (e.key === 'Escape') {
        clearEdgeSelection();
        setSelectedTarget(null);
        closeFabMenu();
      }
    });

    // --- High-Resolution Export (PNG, JPG, PDF) ---
    function buildExportCanvas(options) {
      const useTransparent = Boolean(options && options.transparent);
      return new Promise((resolve, reject) => {
        clearEdgeSelection();
        setSelectedTarget(null);
        graph.cleanSelection();
        closeInlineEditor(false);

        const bounds = computeExportBounds();
        if (!bounds) return reject(new Error('Diagram is empty'));

        const { minX, minY, padX, padTop, width, height, effectiveScale, pixelWidth, pixelHeight } = bounds;
        const origSvg = container.querySelector('svg.x6-graph-svg') || container.querySelector('svg');
        if (!origSvg) return reject(new Error('SVG canvas not found'));

        const clone = origSvg.cloneNode(true);
        clone.querySelectorAll('.x6-graph-svg-decorator, .x6-graph-svg-primer').forEach((el) => el.remove());

        const viewport = clone.querySelector('.x6-graph-svg-viewport');
        if (viewport) viewport.setAttribute('transform', `translate(${padX - minX}, ${padTop - minY})`);

        clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
        clone.setAttribute('xmlns:xlink', 'http://www.w3.org/1999/xlink');
        clone.setAttribute('width', String(width));
        clone.setAttribute('height', String(height));
        clone.setAttribute('viewBox', `0 0 ${width} ${height}`);
        clone.removeAttribute('style');

        const ns = 'http://www.w3.org/2000/svg';
        const styleEl = document.createElementNS(ns, 'style');
        styleEl.textContent = `text { font-family: ${FONT_FAMILY}; }`;

        const titleSvg = document.createElementNS(ns, 'text');
        titleSvg.setAttribute('x', String(width / 2));
        titleSvg.setAttribute('y', '42');
        titleSvg.setAttribute('text-anchor', 'middle');
        titleSvg.setAttribute('font-family', FONT_FAMILY);
        titleSvg.setAttribute('font-size', '21');
        titleSvg.setAttribute('font-weight', '700');
        titleSvg.setAttribute('fill', '#111827');
        titleSvg.textContent = titleElDom.textContent.trim();

        let bgRect = null;
        if (!useTransparent) {
          bgRect = document.createElementNS(ns, 'rect');
          bgRect.setAttribute('x', '0');
          bgRect.setAttribute('y', '0');
          bgRect.setAttribute('width', String(width));
          bgRect.setAttribute('height', String(height));
          bgRect.setAttribute('fill', '#ffffff');
        }

        const defs = clone.querySelector('defs');
        if (defs) {
          clone.insertBefore(styleEl, defs);
          const anchor = defs.nextSibling;
          if (bgRect) {
            if (anchor) clone.insertBefore(bgRect, anchor);
            else clone.appendChild(bgRect);
          }
          const titleAnchor = bgRect ? bgRect.nextSibling : defs.nextSibling;
          if (titleAnchor) clone.insertBefore(titleSvg, titleAnchor);
          else clone.appendChild(titleSvg);
        } else {
          clone.prepend(titleSvg);
          if (bgRect) clone.prepend(bgRect);
          clone.prepend(styleEl);
        }

        const svgStr = new XMLSerializer().serializeToString(clone);
        const img = new Image();
        img.onload = () => {
          const canvas = document.createElement('canvas');
          canvas.width = pixelWidth;
          canvas.height = pixelHeight;
          const ctx = canvas.getContext('2d');
          ctx.imageSmoothingEnabled = true;
          ctx.imageSmoothingQuality = 'high';
          if (!useTransparent) {
            ctx.fillStyle = '#ffffff';
            ctx.fillRect(0, 0, canvas.width, canvas.height);
          }
          ctx.scale(effectiveScale, effectiveScale);
          ctx.drawImage(img, 0, 0, width, height);
          resolve({ canvas, width, height, pixelWidth, pixelHeight, effectiveScale });
        };
        img.onerror = () => reject(new Error('Failed to render diagram SVG'));
        img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgStr);
      });
    }

    async function exportPNG() {
      closeFabMenu();
      const transparent = exportConfig.bg === 'transparent';
      showToast(`Generating ${exportConfig.scale}x PNG...`);
      try {
        const { canvas, pixelWidth, pixelHeight } = await buildExportCanvas({ transparent });
        canvas.toBlob((blob) => {
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `${cfg.exportName}-${exportConfig.scale}x.png`;
          a.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
          showToast(`PNG saved (${pixelWidth} × ${pixelHeight} px)`);
        }, 'image/png', exportConfig.quality);
      } catch (err) {
        console.error(err);
        showToast('Error exporting PNG');
      }
    }

    async function exportJPG() {
      closeFabMenu();
      const pct = Math.round(exportConfig.quality * 100);
      showToast(`Generating ${exportConfig.scale}x JPG (${pct}% quality)...`);
      try {
        const { canvas, pixelWidth, pixelHeight } = await buildExportCanvas({ transparent: false });
        canvas.toBlob((blob) => {
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `${cfg.exportName}-${exportConfig.scale}x-q${pct}.jpg`;
          a.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
          showToast(`JPG saved (${pixelWidth} × ${pixelHeight} px · ${pct}%)`);
        }, 'image/jpeg', exportConfig.quality);
      } catch (err) {
        console.error(err);
        showToast('Error exporting JPG');
      }
    }

    async function exportPDF() {
      closeFabMenu();
      const pct = Math.round(exportConfig.quality * 100);
      showToast(`Generating ${exportConfig.scale}x PDF...`);
      try {
        const { canvas, width, height } = await buildExportCanvas({ transparent: false });
        if (global.jspdf && global.jspdf.jsPDF) {
          const { jsPDF } = global.jspdf;
          const pdf = new jsPDF({
            orientation: width > height ? 'landscape' : 'portrait',
            unit: 'pt',
            format: [width * 0.75, height * 0.75]
          });
          const useLossless = exportConfig.quality >= 0.99;
          const imgData = canvas.toDataURL(useLossless ? 'image/png' : 'image/jpeg', exportConfig.quality);
          pdf.addImage(imgData, useLossless ? 'PNG' : 'JPEG', 0, 0, width * 0.75, height * 0.75, undefined, 'FAST');
          pdf.save(`${cfg.exportName}-${exportConfig.scale}x.pdf`);
          showToast(`PDF saved (${exportConfig.scale}x · ${useLossless ? 'Lossless' : pct + '%'})`);
        } else {
          window.print();
        }
      } catch (err) {
        console.error(err);
        window.print();
      }
    }

    btnSavePng.addEventListener('click', exportPNG);
    btnSaveJpg.addEventListener('click', exportJPG);
    btnSavePdf.addEventListener('click', exportPDF);

    // Boot
    loadDiagram();
    syncExportUI();
    requestAnimationFrame(() => {
      fitView();
      scheduleToolboxCollapse(TOOLBOX_IDLE_MS);
    });

    return { graph, reload: loadDiagram, fitView, exportPNG, exportJPG, exportPDF, showToast };
  }

  // Expose globally
  const DiagramStudio = {
    defineObject,
    defineLine,
    defineContainer,
    createDiagram,
    listObjects: () => Array.from(objectRegistry.keys()),
    listLines: () => Array.from(lineRegistry.keys())
  };

  global.DiagramStudio = DiagramStudio;
  global.defineObject = defineObject;
  global.defineLine = defineLine;
  global.defineContainer = defineContainer;
  global.createDiagram = createDiagram;
})(window);

```
