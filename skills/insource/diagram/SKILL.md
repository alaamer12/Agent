---
name: diagram
state: stable
last_updated_at: 2026/12/17
description: Generate interactive, editable, high-resolution exportable HTML diagrams powered by the Universal Interactive Diagram Studio (AntV X6 engine). Use whenever the user invokes /diagram (such as "/diagram flowchart", "/diagram use-case", "/diagram activity", "/diagram architecture", "/diagram state", "/diagram er") or asks to create, draw, visualize, or export an interactive diagram, flowchart, use-case diagram, UML activity diagram, swimlane workflow, system architecture diagram, state machine, or node-and-edge graph.
specialized: none
argument-hint: "[flowchart|use-case|activity|architecture|state] <description>"

---

# Universal Interactive Diagram Generator

Generate standalone, interactive HTML diagrams using the Universal Interactive Diagram Studio (AntV X6 engine) stored in `references/engine-core.md` (and `assets/`), with complete reference implementations in `references/examples.md` (and `examples/`).

Every generated diagram automatically renders a fixed, polished UI shell:

- Full-viewport interactive dot-grid canvas with cursor-anchored wheel zoom and left/right-drag panning
- Snapline alignment, resizable nodes and containers, and draggable/reshapeable arrows with vertex handles
- Double-click (or `F2`) inline text editing for titles, subtitles, tags, container headers, and line labels
- Auto-collapsing bottom-left toolbox (`Undo`, `Redo`, `Zoom In/Out`, `100%`, `Fit`, `Reset`)
- Bottom-right Export FAB with resolution scale (`1x` to `4x`), quality slider (`50%` to `100%`), transparent/white PNG background toggle, and direct `PNG`, `JPG`, and `PDF` download

## When to Use

- The user invokes `/diagram <type> <description>` (for example: `/diagram flowchart`, `/diagram use-case`, `/diagram activity`, `/diagram architecture`, `/diagram state`).
- The user asks for an interactive diagram, UML chart, swimlane workflow, system architecture diagram, state machine, or process map.
- Do not use this skill for statistical data charts (bar/line/pie charts from CSV/financial data) or when the user explicitly requests plain ASCII art only.

## Step-by-Step Workflow

### Step 1: Load Bundled Engine & Reference Examples

Always fetch `references/engine-core.md` (and `references/examples.md` whenever you want to match one of the reference diagram patterns) in a single batched call:

```text
skills:get_skill_resources(name="diagram", filenames=["references/engine-core.md", "references/examples.md"])
```

### Step 2: Choose Diagram Architecture & Plan Coordinates

Design clean `(x, y, width, height)` coordinates before writing code so nodes never collide and arrows route around shapes:

1. **Flowchart (`/diagram flowchart`)**
   - **Objects:** Custom pill terminals (`base: 'rounded', radius: 23`) or `start` / `end`, `process` rectangles, `decision` diamonds (`[Yes]` / `[No]`), `io` parallelograms, `database` cylinders, and `note` callouts.
   - **Layout:** Top-to-bottom spine with `100-120 px` vertical spacing between centers; place `Yes`/`No` or error branches `220-260 px` left/right of the main spine.

2. **Use-Case Diagram (`/diagram use-case`)**
   - **Objects:** `system-boundary` container in the center (`x: 260, y: 40, width: 540-660`), `actor` stick figures outside on the left (`x: 80-100`) and right (`x: 900+`), `usecase` ellipses inside (`width: 180, height: 70`), and custom accent ellipses via `defineObject`.
   - **Lines:** `association` (solid, no arrowhead) between actors and use cases; `include` (dashed with open arrow and `«include»`) and `extend` (dashed with open arrow and `«extend»`) between use cases.

3. **UML Activity Diagram (`/diagram activity`)**
   - **Objects:** Side-by-side `swimlane` containers (`width: 380-480` each, contiguous `x` offsets like `40`, `440`, `840`), `start` solid circle, `action` rounded rectangles with optional `subtitle`, `decision` diamonds with bracketed guards (`[passed]`, `[failed]`), `bar` fork/join synchronization bars, `highlight` callout banners, and `end` bullseye.
   - **Lines:** `solid` control flow arrows and `dashed` object/data flow arrows (`{payload}`).

4. **System Architecture / State Machine / Custom (`/diagram architecture`, `/diagram state`)**
   - **Objects:** `system-boundary` or `swimlane` grouping zones for tiers (Client, API Gateway, Microservices, Data Layer), `database` cylinders, `process` / `action` service boxes, and custom domain shapes registered with `defineObject`.
   - **Lines:** `solid`, `dashed`, `bidirectional`, or custom protocol lines registered with `defineLine`.

### Step 3: Complete API Reference

#### `defineObject(name, spec)` — Register Custom Nodes, Containers, or Lines

Call `defineObject` (or shorthand `defineLine` / `defineContainer`) before `createDiagram(...)`:

```javascript
defineObject('custom-node', {
  kind: 'node',            // 'node' | 'container' | 'line'
  base: 'rounded',         // 'rect' | 'rounded' | 'circle' | 'bullseye' | 'diamond' | 'ellipse' | 'parallelogram' | 'cylinder' | 'note' | 'bar' | 'actor'
  width: 180,              // default width in px
  height: 62,              // default height in px
  radius: 14,              // corner radius (for rect/rounded/container)
  fill: '#ffffff',         // body fill color
  stroke: '#5B8FF9',       // border stroke color
  strokeWidth: 2,          // border width
  dashed: false,           // true -> '6,4', or custom SVG dasharray e.g. '8,4'
  titleColor: '#1f2937',   // primary text color
  subtitleColor: '#6b7280',// secondary/tag text color
  fontSize: 13.5,          // title font size
  resizable: true          // false locks size (recommended for circles, actors, bars)
});

defineLine('custom-line', {
  stroke: '#ef4444',
  strokeWidth: 2,
  dashed: true,            // true -> '5,4', or custom dasharray string
  targetArrow: 'open',     // 'block' | 'classic' | 'open' | 'hollow' | 'diamond' | 'hollow-diamond' | 'none'
  sourceArrow: 'none',     // same arrow presets as targetArrow
  router: 'manhattan',     // 'manhattan' (orthogonal obstacle-avoiding) | 'normal' (straight) | 'orth' | 'metro'
  connector: 'rounded',    // 'rounded' | 'smooth' | 'normal'
  defaultLabel: '',        // optional automatic label (e.g. '«include»')
  labelColor: '#ef4444',
  padding: 20              // routing clearance around obstacles
});

defineContainer('custom-zone', {
  fill: '#f8fafc',
  stroke: '#475569',
  dashed: '8,4',           // or false for solid border
  radius: 10,
  headerHeight: 42,
  headerFill: 'rgba(255,255,255,0.85)'
});
```

#### Built-in Presets (Ready Without Registration)

- **Containers:** `swimlane`, `system-boundary`
- **Nodes:** `start`, `end`, `action`, `process`, `decision`, `merge`, `highlight`, `bar`, `io`, `database`, `note`, `actor`, `usecase`
- **Lines:** `solid`, `dashed`, `association`, `include`, `extend`, `inheritance`, `bidirectional`

#### `createDiagram(config)` — Render the Interactive Diagram

```javascript
createDiagram({
  title: 'Diagram Title Shown in Header & Exports',
  exportName: 'kebab-case-filename-prefix',
  theme: {
    accent: '#5B8FF9',      // primary UI accent color
    accentDark: '#3B6DD8',  // FAB gradient dark stop
    bg: '#f8fafc'           // canvas background color
  },
  containers: [
    { id: 'c1', type: 'swimlane', title: 'Lane Title', x: 40, y: 40, width: 400, height: 800, fill: '#f0f9ff', stroke: '#5B8FF9' }
  ],
  nodes: [
    { id: 'n1', type: 'start', x: 224, y: 110, tag: '<<start>>' },
    { id: 'n2', type: 'action', x: 150, y: 185, title: 'Primary Label', subtitle: '(Optional Subtitle)', stroke: '#5B8FF9' },
    { id: 'n3', type: 'decision', x: 188, y: 290, title: 'Condition?' },
    { id: 'n4', type: 'end', x: 223, y: 440, tag: '<<end>>', tagLeft: false }
  ],
  lines: [
    {
      from: 'n1',
      to: 'n2',
      type: 'solid',
      label: '',
      labelPos: 0.5,                     // 0.0 to 1.0 along path
      sourceAnchor: 'bottom',            // 'top' | 'bottom' | 'left' | 'right' | { name: 'bottom', args: { dx: -30 } }
      targetAnchor: 'top',
      startDirections: ['bottom'],       // enforces exit direction for manhattan router
      endDirections: ['top'],            // enforces entry direction for manhattan router
      vertices: [],                      // optional [{ x, y }] manual bend points
      padding: 20
    }
  ]
});
```

### Step 4: Assemble & Export Standalone Self-Contained HTML

Combine the CSS and JS from `references/engine-core.md` inline into a single `.html` file so the user can open it offline in any browser with zero broken relative paths:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Diagram Title</title>
  <style>
    /* Paste full CSS from references/engine-core.md */
  </style>
  <script src="https://cdn.jsdelivr.net/npm/@antv/x6@1.34.13/dist/x6.js"
          onerror="this.onerror=null;this.src='https://unpkg.com/@antv/x6@1.34.13/dist/x6.js'"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"
          onerror="this.onerror=null;this.src='https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'"></script>
  <script>
    /* Paste full JS from references/engine-core.md */
  </script>
</head>
<body>
  <script>
    // Optional defineObject / defineLine calls here
    createDiagram({
      title: 'Diagram Title',
      exportName: 'diagram-slug',
      containers: [],
      nodes: [],
      lines: []
    });
  </script>
</body>
</html>
```

Write the finished `.html` file using the Python interpreter (or `file_gen`) so the user receives a downloadable file immediately.

## Layout & Routing Gotchas

- **Prevent overlapping loop-back lines:** On retry or loop-back arrows (e.g., `[failed]` or `[yes]` returning to an earlier step), specify `sourceAnchor`, `targetAnchor`, `startDirections`, `endDirections`, and a larger `padding` (`26` to `48`) so the `manhattan` router routes cleanly outside intervening boxes.
- **Fork/join bar anchor offsets:** When multiple arrows exit a wide `bar` node, pass object anchors such as `{ name: 'bottom', args: { dx: -30 } }`, `{ name: 'bottom', args: { dx: 0 } }`, and `{ name: 'bottom', args: { dx: 30 } }` so lines separate cleanly instead of stacking.
- **Container bounding math:** Always size `swimlane` and `system-boundary` containers to enclose their deepest and widest child nodes with at least `40 px` margin on left/right/bottom and `60 px` below the top edge (to clear the `42 px` header bar).
- **Use `
` for multi-line SVG labels:** AntV X6 renders SVG `<text>` elements; use `
` in `title` or `subtitle` instead of `<br>`.
- **Keep `<body>` clean:** Never add `#graph-container` or toolbar HTML manually; `createDiagram()` mounts the entire UI shell automatically.
