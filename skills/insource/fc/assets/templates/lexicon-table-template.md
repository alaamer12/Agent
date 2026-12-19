# Adaptive Lexicon Matrix Template

Use this matrix to verify every shared domain concept renders naturally in **single-source native mode** and **multi-source neutral mode** across all active languages.

> Replace `[en]` / `[de]` / `[es]` columns with the project's active BCP-47 language tags.

---

## Concept Vocabulary Table

| Concept Key (`<concept_key>`) | Mode / Provider | `[en]` (Singular / Plural) | `[de]` (Singular / Plural) | `[es]` / `[Other BCP-47 Locale]` |
|---|---|---|---|---|
| `<seller_entity>` | **Neutral (Multi-Source)** | Seller / Sellers | Verkäufer / Verkäufer | Vendedor / Vendedores |
| `<seller_entity>` | Provider A (Native) | Merchant / Merchants | Händler / Händler | Comerciante / Comerciantes |
| `<seller_entity>` | Provider B (Native) | Vendor / Vendors | Anbieter / Anbieter | Proveedor / Proveedores |
| `<order_unit>` | **Neutral (Multi-Source)** | Fulfillment / Fulfillments | Auftrag / Aufträge | Envío / Envíos |
| `<order_unit>` | Provider A (Native) | Order / Orders | Bestellung / Bestellungen | Pedido / Pedidos |
| `<order_unit>` | Provider B (Native) | Shipment / Shipments | Sendung / Sendungen | Despacho / Despachos |

---

## Checkpoints
- [ ] Every row provides both singular and plural forms (no hardcoded `+ "s"` in code).
- [ ] Neutral row uses branding-free language unbiased toward any single provider.
- [ ] Shared UI/analytics calls `LexiconResolver(selectedSources, term, language, isPlural)` — never hardcoded ternary expressions on `sourceId`.
