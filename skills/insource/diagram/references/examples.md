# Diagram Template Kit — Complete Reference Examples

These four complete examples come directly from `diagram-template-kit`. When building a standalone HTML file, replace the `<link rel="stylesheet" ...>` and `<script src="...diagram-engine.js">` tags with inline `<style>` and `<script>` blocks from `references/engine-core.md` so the output file runs offline with zero external local dependencies.

---

## Example 1: Minimal Starter Template (`template-minimal.html`)

Demonstrates `defineObject` for a custom start node and custom dashed line alongside `createDiagram(...)`.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>New Interactive Diagram</title>

  <!-- Fixed UI & Canvas Styles -->
  <link rel="stylesheet" href="./core/diagram-engine.css" />

  <!-- AntV X6 & jsPDF (with fallback CDNs) -->
  <script src="https://cdn.jsdelivr.net/npm/@antv/x6@1.34.13/dist/x6.js"
          onerror="this.onerror=null;this.src='https://unpkg.com/@antv/x6@1.34.13/dist/x6.js'"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"
          onerror="this.onerror=null;this.src='https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'"></script>

  <!-- Reusable Diagram Engine -->
  <script src="./core/diagram-engine.js"></script>
</head>
<body>
  <script>
    // 1. (Optional) Define any custom objects or lines you need
    defineObject('start-point', {
      base: 'circle',
      width: 34,
      fill: '#10b981',
      stroke: '#059669',
      resizable: false
    });

    defineObject('custom-dashed-line', {
      kind: 'line',
      dashed: true,
      stroke: '#64748b',
      targetArrow: 'open'
    });

    // 2. Render the diagram (all UI, toolbox, zoom, undo/redo, export are automatic!)
    createDiagram({
      title: 'My New Diagram',
      exportName: 'my-new-diagram',
      containers: [
        // { id: 'c1', type: 'swimlane', title: 'Lane 1', x: 40, y: 40, width: 380, height: 480 }
      ],
      nodes: [
        { id: 'n1', type: 'start-point', x: 220, y: 80, tag: '<<start>>' },
        { id: 'n2', type: 'process', x: 147, y: 170, title: 'Step 1', subtitle: '(Double-click to edit)' },
        { id: 'n3', type: 'decision', x: 185, y: 280, title: 'Valid?' },
        { id: 'n4', type: 'end', x: 220, y: 430, tag: '<<done>>' }
      ],
      lines: [
        { from: 'n1', to: 'n2', type: 'solid' },
        { from: 'n2', to: 'n3', type: 'custom-dashed-line', label: '{data}' },
        { from: 'n3', to: 'n4', type: 'solid', stroke: '#10b981', label: '[yes]' }
      ]
    });
  </script>
</body>
</html>

```

---

## Example 2: Use-Case Diagram (`examples/usecase-diagram.html`)

Demonstrates `system-boundary`, `actor` stick figures, `usecase` ellipses, custom `security-usecase` via `defineObject`, solid `association` lines, and dashed `include` / `extend` arrows.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Use-Case Diagram Example</title>
  <link rel="stylesheet" href="../core/diagram-engine.css" />
  <script src="https://cdn.jsdelivr.net/npm/@antv/x6@1.34.13/dist/x6.js"
          onerror="this.onerror=null;this.src='https://unpkg.com/@antv/x6@1.34.13/dist/x6.js'"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"
          onerror="this.onerror=null;this.src='https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'"></script>
  <script src="../core/diagram-engine.js"></script>
</head>
<body>
  <script>
    // Custom accent use-case oval using defineObject
    defineObject('security-usecase', {
      base: 'ellipse',
      width: 190,
      height: 68,
      fill: '#fef3c7',
      stroke: '#f59e0b'
    });

    createDiagram({
      title: 'E-Commerce Store — Use-Case Diagram',
      exportName: 'ecommerce-usecase-diagram',
      theme: { accent: '#3b82f6' },
      containers: [
        {
          id: 'sys_store',
          type: 'system-boundary',
          title: 'Online Store System',
          x: 260,
          y: 40,
          width: 560,
          height: 520,
          fill: '#ffffff',
          stroke: '#475569'
        }
      ],
      nodes: [
        // Actors
        { id: 'actor_customer', type: 'actor', x: 90, y: 150, title: 'Customer', stroke: '#2563eb' },
        { id: 'actor_admin', type: 'actor', x: 90, y: 380, title: 'Admin', stroke: '#7c3aed' },
        { id: 'actor_gateway', type: 'actor', x: 910, y: 260, title: 'Payment
Gateway', stroke: '#059669' },

        // Use Cases inside boundary
        { id: 'uc_browse', type: 'usecase', x: 310, y: 110, title: 'Browse Products' },
        { id: 'uc_cart', type: 'usecase', x: 310, y: 220, title: 'Checkout Order' },
        { id: 'uc_auth', type: 'security-usecase', x: 580, y: 150, title: 'Authenticate User' },
        { id: 'uc_pay', type: 'usecase', x: 580, y: 270, title: 'Process Payment' },
        { id: 'uc_coupon', type: 'usecase', x: 580, y: 390, title: 'Apply Discount' },
        { id: 'uc_manage', type: 'usecase', x: 310, y: 420, title: 'Manage Inventory', fill: '#f5f3ff', stroke: '#7c3aed' }
      ],
      lines: [
        // Actor associations (solid, no arrow)
        { from: 'actor_customer', to: 'uc_browse', type: 'association' },
        { from: 'actor_customer', to: 'uc_cart', type: 'association' },
        { from: 'actor_admin', to: 'uc_manage', type: 'association' },
        { from: 'uc_pay', to: 'actor_gateway', type: 'association' },

        // <<include>> and <<extend>> dashed UML arrows
        { from: 'uc_cart', to: 'uc_auth', type: 'include' },
        { from: 'uc_cart', to: 'uc_pay', type: 'include' },
        { from: 'uc_coupon', to: 'uc_cart', type: 'extend' },
        { from: 'uc_manage', to: 'uc_auth', type: 'include' }
      ]
    });
  </script>
</body>
</html>

```

---

## Example 3: Flowchart (`examples/flowchart-diagram.html`)

Demonstrates custom `pill-terminal` rounded pills, `defineLine('error-line', ...)`, `io` parallelograms, `database` cylinders, `process` boxes, `decision` diamonds, `note` callouts, and retry loop routing with `startDirections` / `endDirections`.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Flowchart Example</title>
  <link rel="stylesheet" href="../core/diagram-engine.css" />
  <script src="https://cdn.jsdelivr.net/npm/@antv/x6@1.34.13/dist/x6.js"
          onerror="this.onerror=null;this.src='https://unpkg.com/@antv/x6@1.34.13/dist/x6.js'"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"
          onerror="this.onerror=null;this.src='https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'"></script>
  <script src="../core/diagram-engine.js"></script>
</head>
<body>
  <script>
    // Define custom error line & pill start/end objects
    defineObject('pill-terminal', {
      base: 'rounded',
      width: 150,
      height: 46,
      radius: 23,
      fill: '#ecfdf5',
      stroke: '#10b981',
      titleColor: '#065f46'
    });

    defineLine('error-line', {
      stroke: '#ef4444',
      dashed: true,
      targetArrow: 'block',
      labelColor: '#ef4444'
    });

    createDiagram({
      title: 'User Authentication — Flowchart',
      exportName: 'auth-flowchart',
      nodes: [
        { id: 'start', type: 'pill-terminal', x: 300, y: 40, title: 'Start Login' },
        { id: 'input', type: 'io', x: 285, y: 125, title: 'Enter Credentials', subtitle: '(Email + Password)' },
        { id: 'query', type: 'database', x: 560, y: 215, title: 'Users DB', subtitle: 'Lookup hash' },
        { id: 'verify', type: 'process', x: 285, y: 225, title: 'Verify Password', subtitle: '(bcrypt compare)' },
        { id: 'valid', type: 'decision', x: 323, y: 330, title: 'Match?' },
        { id: 'err', type: 'note', x: 50, y: 348, title: 'Show Error', subtitle: 'Invalid credentials', fill: '#fef2f2', stroke: '#ef4444' },
        { id: 'token', type: 'process', x: 285, y: 470, title: 'Issue JWT Token', stroke: '#10b981' },
        { id: 'done', type: 'pill-terminal', x: 300, y: 575, title: 'Redirect Home', fill: '#eff6ff', stroke: '#3b82f6' }
      ],
      lines: [
        { from: 'start', to: 'input', type: 'solid', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'input', to: 'verify', type: 'solid', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'verify', to: 'query', type: 'dashed', label: 'SELECT', sourceAnchor: 'right', targetAnchor: 'left' },
        { from: 'verify', to: 'valid', type: 'solid', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'valid', to: 'err', type: 'error-line', label: '[No]', sourceAnchor: 'left', targetAnchor: 'right' },
        { from: 'err', to: 'input', type: 'error-line', label: 'Retry', sourceAnchor: 'top', targetAnchor: 'left', startDirections: ['top'], endDirections: ['left'] },
        { from: 'valid', to: 'token', type: 'solid', stroke: '#10b981', label: '[Yes]', labelColor: '#10b981', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'token', to: 'done', type: 'solid', stroke: '#10b981', sourceAnchor: 'bottom', targetAnchor: 'top' }
      ]
    });
  </script>
</body>
</html>

```

---

## Example 4: Full Multi-Swimlane UML Activity Diagram (`examples/activity-diagram.html`)

Demonstrates complex 3-swimlane layout (`Extension Creator`, `Carets CLI & SDK`, `Grand Stage & Polyphony`), `start`, `action` with subtitles, `decision` with `[passed]`/`[failed]` and `[yes]`/`[no]` guard labels, `highlight` callout banner, `bar` fork node with `dx` anchor offsets (`{ name: 'bottom', args: { dx: -30 } }`), long loop-back arrows with custom `padding`, and `end` bullseye.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Symphony IDE - Activity Diagram: Extension Development Workflow</title>
  <link rel="stylesheet" href="../core/diagram-engine.css" />
  <script src="https://cdn.jsdelivr.net/npm/@antv/x6@1.34.13/dist/x6.js"
          onerror="this.onerror=null;this.src='https://unpkg.com/@antv/x6@1.34.13/dist/x6.js'"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"
          onerror="this.onerror=null;this.src='https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js'"></script>
  <script src="../core/diagram-engine.js"></script>
</head>
<body>
  <script>
    createDiagram({
      title: 'Symphony IDE - Activity Diagram: Extension Development Workflow (Carets CLI)',
      exportName: 'symphony-extension-development',
      containers: [
        { id: 'lane_creator', type: 'swimlane', title: 'Extension Creator', x: 40, y: 40, width: 400, height: 1880, fill: '#f0f9ff', stroke: '#5B8FF9' },
        { id: 'lane_cli', type: 'swimlane', title: 'Carets CLI & SDK', x: 440, y: 40, width: 400, height: 1880, fill: '#fef3c7', stroke: '#f59e0b' },
        { id: 'lane_stage', type: 'swimlane', title: 'Grand Stage & Polyphony', x: 840, y: 40, width: 520, height: 1880, fill: '#ffffff', stroke: '#5B8FF9' }
      ],
      nodes: [
        { id: 'initial', type: 'start', x: 224, y: 110, tag: '<<start>>' },
        { id: 'carets_new', type: 'action', x: 150, y: 175, title: 'Run: carets new', subtitle: '(my-instrument)', stroke: '#5B8FF9' },
        { id: 'gen_template', type: 'action', x: 550, y: 285, title: 'Generate Template', subtitle: '(Scaffold Structure)', stroke: '#f59e0b' },
        { id: 'create_manifest', type: 'action', x: 550, y: 380, title: 'Create Manifest', subtitle: '(Symphony.toml)', stroke: '#f59e0b' },
        { id: 'develop_ext', type: 'action', x: 150, y: 475, title: 'Develop Extension', subtitle: '(Write Code)', stroke: '#5B8FF9' },
        { id: 'carets_test', type: 'action', x: 150, y: 570, height: 58, title: 'Run: carets test', stroke: '#5B8FF9' },
        { id: 'run_tests', type: 'action', x: 550, y: 675, title: 'Run Test Suite', subtitle: '(Unit + Integration)', stroke: '#f59e0b' },
        { id: 'dec_pass', type: 'decision', x: 590, y: 775, width: 100, height: 96, title: 'Pass?', fill: '#fef3c7', stroke: '#f59e0b' },
        { id: 'carets_publish', type: 'action', x: 150, y: 930, height: 58, title: 'Run: carets publish', stroke: '#5B8FF9' },
        { id: 'validate_manifest', type: 'action', x: 550, y: 1035, title: 'Validate Manifest', subtitle: '(Check Dependencies)', stroke: '#f59e0b' },
        { id: 'sign_pkg', type: 'action', x: 550, y: 1130, height: 58, title: 'Sign Package', stroke: '#f59e0b' },
        { id: 'upload_stage', type: 'action', x: 1010, y: 1220, title: 'Upload to Grand Stage', subtitle: '(Marketplace)', stroke: '#5B8FF9' },
        { id: 'register_reg', type: 'action', x: 1010, y: 1315, title: 'Register in Registry', subtitle: '(Semantic Version)', stroke: '#5B8FF9' },
        { id: 'index_search', type: 'action', x: 1010, y: 1410, height: 58, title: 'Index for Search', stroke: '#5B8FF9' },
        { id: 'polyphony', type: 'highlight', x: 875, y: 1500, width: 450, height: 80, title: 'POLYPHONY LIFECYCLE', subtitle: 'Extension Monitoring & Analytics\n(Downloads, Ratings, Reviews)' },
        { id: 'fork_mon', type: 'bar', x: 1045, y: 1605, width: 110, height: 10 },
        { id: 'track_dl', type: 'action', x: 910, y: 1650, width: 160, height: 50, title: 'Track Downloads', stroke: '#10b981' },
        { id: 'collect_rat', type: 'action', x: 1105, y: 1650, width: 160, height: 50, title: 'Collect Ratings', stroke: '#10b981' },
        { id: 'monitor_rev', type: 'action', x: 1008, y: 1730, width: 160, height: 50, title: 'Monitor Reviews', stroke: '#10b981' },
        { id: 'view_analytics', type: 'action', x: 150, y: 1665, height: 58, title: 'View Analytics', stroke: '#5B8FF9' },
        { id: 'dec_update', type: 'decision', x: 188, y: 1765, width: 104, height: 100, title: 'Update\nNeeded?', fill: '#f0f9ff', stroke: '#5B8FF9' },
        { id: 'final_node', type: 'end', x: 1083, y: 1848, tag: '<<complete>>', stroke: '#5B8FF9' }
      ],
      lines: [
        { from: 'initial', to: 'carets_new', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'carets_new', to: 'gen_template', type: 'dashed', label: '{extension name}', sourceAnchor: 'bottom', targetAnchor: 'top', startDirections: ['bottom'], endDirections: ['top'] },
        { from: 'gen_template', to: 'create_manifest', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'create_manifest', to: 'develop_ext', sourceAnchor: 'bottom', targetAnchor: 'right', startDirections: ['bottom'], endDirections: ['right'] },
        { from: 'develop_ext', to: 'carets_test', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'carets_test', to: 'run_tests', type: 'dashed', label: '{test request}', sourceAnchor: 'bottom', targetAnchor: 'top', startDirections: ['bottom'], endDirections: ['top'] },
        { from: 'run_tests', to: 'dec_pass', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'dec_pass', to: 'develop_ext', stroke: '#EF4444', label: '[failed]', labelColor: '#ef4444', labelPos: 0.35, sourceAnchor: 'left', targetAnchor: 'right', startDirections: ['left'], endDirections: ['right'], padding: 26 },
        { from: 'dec_pass', to: 'carets_publish', stroke: '#10b981', label: '[passed]', labelColor: '#10b981', labelPos: 0.3, sourceAnchor: 'bottom', targetAnchor: 'right', startDirections: ['bottom'], endDirections: ['right'] },
        { from: 'carets_publish', to: 'validate_manifest', type: 'dashed', label: '{extension package}', sourceAnchor: 'bottom', targetAnchor: 'top', startDirections: ['bottom'], endDirections: ['top'] },
        { from: 'validate_manifest', to: 'sign_pkg', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'sign_pkg', to: 'upload_stage', type: 'dashed', label: '{signed package}', sourceAnchor: 'right', targetAnchor: 'top', startDirections: ['right'], endDirections: ['top'] },
        { from: 'upload_stage', to: 'register_reg', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'register_reg', to: 'index_search', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'index_search', to: 'polyphony', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'polyphony', to: 'fork_mon', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'fork_mon', to: 'track_dl', sourceAnchor: { name: 'bottom', args: { dx: -30 } }, targetAnchor: 'top', startDirections: ['bottom'], endDirections: ['top'] },
        { from: 'fork_mon', to: 'collect_rat', sourceAnchor: { name: 'bottom', args: { dx: 30 } }, targetAnchor: 'top', startDirections: ['bottom'], endDirections: ['top'] },
        { from: 'fork_mon', to: 'monitor_rev', sourceAnchor: { name: 'bottom', args: { dx: 0 } }, targetAnchor: 'top', startDirections: ['bottom'], endDirections: ['top'] },
        { from: 'fork_mon', to: 'view_analytics', sourceAnchor: 'left', targetAnchor: 'right', startDirections: ['left'], endDirections: ['right'] },
        { from: 'view_analytics', to: 'dec_update', sourceAnchor: 'bottom', targetAnchor: 'top' },
        { from: 'dec_update', to: 'develop_ext', stroke: '#10b981', label: '[yes]', labelColor: '#10b981', labelPos: 0.5, sourceAnchor: 'left', targetAnchor: 'left', startDirections: ['left'], endDirections: ['left'], padding: 44 },
        { from: 'dec_update', to: 'final_node', label: '[no]', labelColor: '#4a90e2', labelPos: 0.45, sourceAnchor: 'right', targetAnchor: 'left', startDirections: ['right'], endDirections: ['left'] }
      ]
    });
  </script>
</body>
</html>

```
