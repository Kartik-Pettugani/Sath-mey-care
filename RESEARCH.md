# RESEARCH.md — Indian Medicine Intelligence API (Phase 1)

Research date: 2026-11-30. Method: web search + fetch from a cloud sandbox. Nothing here was tested against a live API.

**Legend:** `[V]` verified from a retrieved source (URL given) · `[A]` assumption / inference, needs confirmation · `[X]` could not be accessed or confirmed.

---

## 0. Bottom line

| Source | Role in project | Machine access verified? | Production blocker |
|---|---|---|---|
| ABDM Drug Registry | Backbone (codes, brand/generic/substance, manufacturer) | **No** — portal and sandbox blocked my fetch; API spec not seen | Almost certainly registration/approval `[A]` |
| NPPA / Pharma Sahi Daam | Prices, ceiling prices, composition | **No official API found** | Licensing/permission unknown `[X]` |
| CDSCO | Cross-reference: new-drug approvals only | Yes, static PDFs `[V]` | Not a brand database; portal terms restrict commercial use of eCDSCO `[V]` |
| IPC | Terminology/standards reference only | Partial | Content is copyrighted, no download `[V]` |
| Manufacturer sites (10) | Images, catalogues | **Not individually checked** | Terms likely restrict copying `[A]` |

**Consequence:** the first genuinely importable dataset depends on getting ABDM sandbox credentials. Until then the real imported record count is **0** from automated sources. Do not seed fake data.

---

## 1. ABDM Drug Registry (priority 1)

### Verified `[V]`
- Launched by the Union Health Minister around 29 June 2026 as the fourth core ABDM registry (after ABHA, HPR, HFR).
  Sources: newkerala.com (Jun 29, 2026), asianetnews, outlookindia.com.
- Contents at launch: **>1.23 lakh branded drugs, >10,000 generic drugs, >29,000 substances**, with standardised drug codes.
- Built by NHA with CDSCO and NRCeS Pune; incorporates **SNOMED CT** (medboundtimes.com).
- Supports search by generic name, brand name, substance, manufacturer.
- Government announcement describes **open APIs** for HMIS, e-prescription platforms, doctor apps and "digital health developers" (outlookindia.com: integrate "with minimal changes").
- Earlier design intent (2022 NHA consultation paper, PIB release 1811849): a single centralised repository, initially allopathic only. Original concept described brand, generic and **individual unit/strip-level** codes (ABDM v3 deck: "unique code to each drug and strips").
- General ABDM sandbox: register at `sandbox.abdm.gov.in` (also the developer portal). Sandbox gateway session endpoint used by other ABDM modules: `https://dev.abdm.gov.in/api/hiecm/gateway/v3/sessions` (sandbox) and `https://apis.abdm.gov.in/api/hiecm/gateway/v3/sessions` (prod), using client_id/client_secret. (Third-party guides: nirmitee.io, Medium ABHA V3 reference.) This describes ABHA/gateway modules, **not confirmed for Drug Registry**.

### Could not verify `[X]`
- `https://drugregistry.abdm.gov.in` and `https://drugregistrysbx.abdm.gov.in/dr/v3`: both returned a bot-detection block to my fetch tool. **No endpoint list, request schema or auth flow was read.**
- A public GitHub project (Enervara-dev/Prescription-Intelligence) states it also failed to find a public Swagger/OpenAPI for the Drug Registry and left its ABDM client unimplemented (note: written against an older beta portal hostname, so may be outdated).
- Whether production access needs organisation registration, ABDM certification, or just credentials.
- Data licence / permitted storage and redistribution of registry data (critical, since this project plans to copy it into its own database).
- Update frequency, bulk download availability, rate limits.

### Assumptions `[A]`
- Sandbox access will need a sandbox.abdm.gov.in account and issued credentials (consistent with other ABDM modules).
- Production access likely needs an approved organisation/product entity; a pre-revenue individual developer may face friction.
- Drug records likely carry a registry code plus SNOMED CT-linked concept; field names unknown.

### Action items (human)
1. Register at `sandbox.abdm.gov.in`; ask via ABDM developer forum / support for the Drug Registry Swagger.
2. Open the sandbox URL in a normal browser and save the OpenAPI spec into `docs/abdm/`.
3. Ask ABDM in writing: (a) production access criteria, (b) whether caching/storing records locally is permitted, (c) attribution requirements.

---

## 2. NPPA / Pharma Sahi Daam

### Verified `[V]`
- NPPA fixes ceiling prices for scheduled formulations (NLEM-linked) under DPCO 2013; non-scheduled formulations have a 10% annual price-rise cap (PIB/DPCO 2013 PDF, pharma-dept.gov.in).
- Pharma Sahi Daam (PSD) mobile app + web portal lets consumers search by **brand name and composition** and see ceiling price and MRP; also compare brands with the same ingredients (devdiscourse.com, newsbytesapp.com).
- NPPA publishes price notifications/price lists on its website. Latest revised price lists (company submissions up to 11 Nov 2026) are on the NPPA site and PSD portal (menafn/IANS, Nov 2026).
- NPPA/DoP publish ceiling-price list PDFs (example: Punjab Health Dept mirror of the 2022 list). Parliament replies cite 926 scheduled formulations with ceiling prices (eparlib.sansad.in; date not confirmed).
- Price fields in lists: medicine, dosage form and strength, unit, ceiling price, notification S.O. number and date.

### Not found / unverified
- `[X]` **No official NPPA public API found.**
- `[X]` I did not fetch `nppaipdms.gov.in/NPPA/PharmaSahiDaam/searchMedicine`; terms of use, robots.txt and any bulk export not reviewed.
- Third-party: a commercial service at `nppa.sahayakonline.co.in` advertises a REST "ceiling price" API. It is **not an official NPPA service**; its data lineage and licence are unverified. **Recommendation: do not use as a source of truth.** Listed only so you know it exists.

### Assumptions `[A]`
- Brand-level MRP data (not just ceiling prices for scheduled drugs) exists inside PSD/IPDMS but may only be exposed via the search UI.
- Scheduled-drug ceiling price PDFs/notifications are the safest legitimate bulk source; brand MRP bulk data probably needs NPPA permission.

### Ingestion path
- Tier 1: ceiling prices from official notification PDFs (S.O. number + date preserved as provenance).
- Tier 2: brand MRP from PSD only after written permission or confirmed ToS allowance; otherwise lookup-on-demand links, not stored copies.

---

## 3. CDSCO

### Verified `[V]`
- CDSCO publishes **"List of New Drugs approved"** as per-year PDFs (e.g. 2026 list dated 2026-Mar-12; 2025 list; back to 1961). Also separate SND (subsequent new drug) and FDC lists. Page: `cdsco.gov.in/opencms/opencms/en/Approval_new/Approved-New-Drugs/`.
- Fields in sample PDFs: drug name (incl. strength/form), composition, indication, date of approval (e.g. SND 2022 list).
- SUGAM (`cdscoonline.gov.in`) is the **applicant submission portal** for approvals (launched Nov 2015), not a public drug-lookup database.
- The eCDSCO terms document (statedrugs.gov.in mirror) states **commercial use of the portal is prohibited** — verify whether the same terms apply to cdscoonline.gov.in.

### Limitations
- Covers **new drug approvals only**, not the ~lakh of marketed brands. Not usable as a brand/MRP backbone.
- No manufacturer, brand name or pack size in these lists in the samples seen `[A]` for other years.
- PDFs: parse quality varies; every parsed row needs manual spot-check.
- `[X]` No public CDSCO API found. Licensed manufacturer data (state/central licences) not assessed.

### Use in project
Cross-reference to flag "CDSCO-approved new drug (date)" on a substance. Do not present as proof a specific brand is approved.

---

## 4. Indian Pharmacopoeia Commission (IPC)

### Verified `[V]`
- IP is the official legally enforceable drug-standards book; IP Online (`iponline.ipc.gov.in`) offers 3000+ monographs plus reference substances.
- Terms: users get limited access to paid content and unlimited access to free content for personal use; **"You may not download (other than page caching) or modify any portion of the site."**
- Copyright policy: all site content including data compilations is IPC property.
- Draft monographs for comment are published on `ipc.gov.in` (public notice content, still subject to copyright policy).

### Decision
- **Do not ingest IP monograph text.** Use IPC only as a human reference when validating ingredient naming (e.g. confirming "Paracetamol" vs "Acetaminophen" nomenclature) and for an ingredient `standardized_name` seeded from ABDM substance names.
- If monograph data is needed, request a licence from IPC (publication-ipc@gov.in per their site).

---

## 5. Manufacturer websites

### Verified `[V]`
- Only limited reading done. Two retrieved terms pages (Biocon, Eli Lilly India) restrict use of site content and marks. These companies are **not** on your list, so treat as indicative only.

### Not verified `[X]`
- Terms of use, robots.txt, catalogue availability and image licensing for: Sun Pharma, Cipla, Dr. Reddy's, Lupin, Torrent, Zydus, Mankind, Abbott India, Alkem, Intas. **I did not check each one.**

### Assumptions `[A]`
- Most Indian pharma sites are corporate pages with limited consumer product catalogues, some Rx-restricted, and copyright over images.
- Pack-shot images will almost always need written permission.

### Policy for the project
- No scraping of manufacturer sites. Store `source_url` only.
- Ask each company's regulatory/communications team for a written image-use licence, or use a catalogue feed they provide.
- Primary image source in practice: **user-uploaded pack photos** with explicit consent, linked to a verified medicine record.

---

## 6. Data freshness summary

| Source | Freshness | Update signal |
|---|---|---|
| ABDM Drug Registry | Launched Jun 2026; counts as of launch | Unknown `[X]` |
| NPPA price lists | Revised lists dated Nov 2026 `[V]` | Notification dates on site |
| CDSCO new drugs | 2026 list dated 2026-Mar-12 `[V]` | Per-year PDF refresh |
| IPC | IP 2022 / 2026 conclave activity `[V]` | Not applicable |

---

## 7. Known limitations (project level)

1. No verified machine-readable brand + composition + MRP source yet. ABDM is the likeliest, pending access.
2. ABDM registry data may include brands without images, packs, or MRPs.
3. Prices change frequently; a stored MRP is a snapshot with date, never current truth.
4. Strength/form normalisation errors are a patient-safety risk. A voice-extracted name plus no strength must **not** auto-resolve to a single strength.
5. Legal: permission to store/redistribute registry data unconfirmed.

---

## 8. Recommended ingestion strategy

1. **Adapter interface** `SourceAdapter.fetch() -> RawRecord[]`, each record keeps `source_id`, `source_url`, `retrieved_at`, `raw_payload_hash`.
2. **ABDM adapter**: implement only after the real OpenAPI spec is in hand. Write contract tests against recorded sandbox responses (real captures), not invented fixtures. Until then, ship the adapter stub returning `NotConfigured`.
3. **NPPA price adapter v1**: parse official ceiling-price notification PDFs/Excel into `medicine_prices` (generic+strength+form level, `price_type=ceiling`), linked to medicines via normalised ingredient+strength+form. Brand-MRP adapter deferred pending permission.
4. **CDSCO adapter**: parse yearly new-drug PDFs into an `approvals` side table; flag low-confidence parses.
5. **Normaliser**: ingredient synonym table, unit canonicalisation (`mg`, `mcg`, `ml`, `IU`, `%w/v`), FDC detection (`+` / `&` / multi-ingredient), strength-aware dedupe key `(brand|generic, ingredients[strength], form, manufacturer)`.
6. **Conflict handling**: never overwrite; store competing values with sources and set `verification_status=conflict`.
7. **Audit log** on every ingest run: source, counts, hash, errors.
8. **Seed dataset**: hand-verified entries sourced from ABDM sandbox/NPPA lists only, each with its source citation. If none can be obtained, ship an empty seed and say so in the final report.

---

## 9. Sources that could not be accessed

- `drugregistry.abdm.gov.in` (blocked, bot detection)
- `drugregistrysbx.abdm.gov.in/dr/v3` (blocked, bot detection)
- `nppaipdms.gov.in/NPPA/PharmaSahiDaam/searchMedicine` (not fetched)
- `cdscoonline.gov.in` (not fetched; only cdsco.gov.in list pages seen)
- Manufacturer sites for all ten named companies (not individually fetched)

## 10. Verified facts vs assumptions — quick index

**Verified:** ABDM registry launch, counts, partners, SNOMED CT, search dimensions; CDSCO new-drug PDFs exist; NPPA ceiling-price regime and PSD app; IPC download prohibition and copyright.
**Assumptions:** ABDM production gating, ABDM auth flow for Drug Registry, NPPA brand-MRP bulk availability, manufacturer image/licence posture.
**Not found:** official Drug Registry OpenAPI spec, official NPPA API.

---

## Next step

Phase 2 can start in parallel (schema, normaliser, search, API skeleton) because none of it depends on source access. Phase 3 ABDM ingestion is blocked on the human action items in §1.
