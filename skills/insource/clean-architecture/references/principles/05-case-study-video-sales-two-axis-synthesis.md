# 05 - Capstone Case Study: Video Sales (Ch. 33) - Unifying Two Axes of Separation

Chapter 33 (`cleancoders.com`) unites every skill in this 6-part suite on one real commercial product:

## 1. Actors First (SRP Vertical Axis), Abstract Use Cases Only When Truly Shared

- **4 Actors:** `Viewer` (stream/download), `Purchaser` (buy individual/batch licenses), `Author` (upload videos/exams/code), `Administrator` (manage catalog & pricing).
- **Abstract Use Case (`View Catalog`):** Extracted optionally because `View Catalog as Viewer` and `View Catalog as Purchaser` genuinely share core catalog policy while differing in presentation/pricing (never forced dogmatically!).

## 2. The Two-Axis Architectural Grid (Fig. 33.2)

```text
  HORIZONTAL AXIS: Policy Level (OCP / Dependency Rule - arrows point inward to Interactors!)
  ----------------------------------------------------------------------------------------->
                     Views   --->   Presenters   --->   Interactors   <---   Controllers
  VERTICAL AXIS (SRP / Actors)
  |  Viewer     [ ViewerView ]    [ ViewerPres ]    [ ViewerInter ]    [ ViewerCtrl ]
  |  Purchaser  [ PurchView  ]    [ PurchPres  ]    [ PurchInter  ]    [ PurchCtrl  ]
  |  Author     [ AuthorView ]    [ AuthorPres ]    [ AuthorInter ]    [ AuthorCtrl ]
  v  Admin      [ AdminView  ]    [ AdminPres  ]    [ AdminInter  ]    [ AdminCtrl  ]
```

- **Vertical Split (SRP/CCP):** Changes for `Admin` never break `Viewer` or `Purchaser`.
- **Horizontal Split (OCP/DIP):** Control flows `Controller -> Interactor -> Presenter -> View`, while compile-time dependencies all point inward toward `Interactors`.

## 3. Elastic Deployment Packaging (Ch. 15, 16 & 33)

Never deploy 18 tiny microservices on Day 1! Keep source boundaries crisp along the 2D grid, start as **1 Modular Monolith** (single-action deploy, Ch. 15), split out ONLY a measured hotspot later (e.g. heavy `VideoStreaming`), and preserve the freedom to **slide back down** whenever operational needs change. Complete `assets/principles/actor-use-case-matrix.template.md` on every greenfield or major feature build.
