# Pharmacy Availability & Shortage-Intelligence Dataset (synthetic, v1)

Built for the final-year project: *a platform that connects customers with pharmacies, shows verified medicine
availability, and uses AI/ML to predict demand, flag unusual stock movements and identify possible local shortages.*

**What is real and what is synthetic**
- REAL: the medicine catalogue (brand, manufacturer, MRP, composition) comes from `indian_pharmaceutical_products_clean.csv`.
- SYNTHETIC: pharmacies, users, stock, sales, searches, reservations, shortage events. No real people or pharmacies.
  Pharmacy names are invented; coordinates are approximate neighbourhood centres in three cities.
- Period simulated: 2025-12-11 to 2026-12-10 (365 days). Random seed 42, fully reproducible with `generate_dataset.py`.
- Because it is synthetic, results show that *your pipeline works*; they are not evidence about real-world pharmacy behaviour.
  Say this clearly in your report (limitations section).

## 1. Requirement -> table mapping

| Workflow step in your brief | Table(s) |
|---|---|
| 1 Pharmacy registration, 3 roles | `users`, `pharmacies` |
| 2 Inventory management (qty, price, expiry, last update) | `inventory_snapshot`, `daily_inventory_sales` |
| 3-4 Search + intelligent matching (typos, brand/generic) | `medicine_catalog`, `search_logs` |
| 5 Availability checking, verified vs stale | `inventory_snapshot.verification_status` |
| 6 Reservation management | `reservations` |
| 7 Demand prediction (time series) | `daily_inventory_sales` |
| 8 Stock anomaly detection | `daily_inventory_sales.gt_anomaly_type` |
| 9 Local shortage intelligence | `region_weekly_molecule`, `shortage_events` |
| 10 Pharmacy / admin dashboards | all tables |

## 2. Files

| File | Rows | Grain |
|---|---:|---|
| `medicine_catalog.csv` | 253,973 | one row per catalogue product (full upload, cleaned columns); 461 are in the inventory universe |
| `users.csv` | 3,038 | customers, pharmacy owners, administrators (no personal data) |
| `pharmacies.csv` | 36 | one row per pharmacy (12 in each of Bengaluru, Chennai, Hyderabad) |
| `inventory_snapshot.csv` | 6,565 | current stock per pharmacy x product as of 2026-12-10 |
| `daily_inventory_sales.csv` | 1,912,851 | pharmacy x product x reported day |
| `search_logs.csv` | 45,000 | one customer search |
| `reservations.csv` | 4,813 | one reservation request |
| `shortage_events.csv` | 15 | injected ground-truth shortage events |
| `region_weekly_molecule.csv` | 11,902 | city x molecule x week features + labels |

Convention: columns starting with `gt_` are **ground truth that a real system would not have** (the simulator's hidden state).
Use them only as labels or for evaluation. Never use them as model features (leakage).

## 3. Data dictionary

**medicine_catalog**: `product_id` (key, from source), `brand_name`, `manufacturer`, `dosage_form`, `pack_size`, `pack_unit`,
`mrp_inr` (price per pack), `generic_name` (primary ingredient), `strength`, `num_active_ingredients`, `therapeutic_class` (source label,
mostly "other"), `is_discontinued`, `composition` (all ingredients + strengths; inventory universe only), `category` (readable group,
inventory universe only), `in_inventory_universe` (stocked by at least one pharmacy).

**users**: `user_id`, `role` (customer / pharmacy_owner / administrator), `city`, `locality`, `latitude`, `longitude`, `created_at`.

**pharmacies**: `pharmacy_id`, `pharmacy_name`, `owner_user_id`, `city`, `locality`, `latitude`, `longitude`,
`size_tier` (small/medium/large), `registered_date`, `is_verified`, `gt_reporting_reliability` (share of days the pharmacy syncs stock).

**inventory_snapshot**: `pharmacy_id`, `product_id`, `quantity` (packs), `mrp_inr`, `selling_price_inr` (MRP minus a pharmacy discount of 0/5/10%),
`nearest_expiry_date` (blank for about 20%, as "if provided" in your brief), `last_updated`,
`verification_status` = verified (synced within 2 days) / stale (3-7 days) / unverified (over 7 days). Some pharmacies are deliberately silent
near the end of the period so the UI has stale and unverified cases to show.

**daily_inventory_sales**: `date`, `pharmacy_id`, `product_id`, `opening_stock`, `units_received`, `units_sold`, `closing_stock`
(all in packs), `gt_unmet_demand` (sales lost to stock-outs; hidden in real life, handy for censored-demand work),
`gt_anomaly_type` = none / bulk_purchase / stock_shrinkage / entry_error_zero / entry_error_x10.
Rows exist only for days the pharmacy synced, so gaps are realistic. For normal rows `opening + received - sold = closing` exactly;
it breaks on anomaly rows (shrinkage, recording errors), and a bulk purchase shows as an abnormal spike in `units_sold`.

**search_logs**: `search_id`, `user_id`, `search_timestamp`, `city`, `query_text` (what the customer typed), `query_kind`
(brand_full, brand_no_form, brand_first_word, brand_compact, generic, generic_strength, generic_form), `gt_typo_type`
(deletion, transposition, duplication, vowel_swap, phonetic, insertion, or blank), `gt_intended_product_id` (blank for generic queries),
`gt_intended_molecule`, `n_stock_listings_in_city` (pharmacy listings with stock above 0 in the customer's city; for generic queries
summed over brands), `result_status` (available / unavailable). About 31% of queries contain a typo; about 6% ask for products nobody stocks.
Short queries such as `brand_first_word` are ambiguous by design; evaluate them with top-k or molecule-level accuracy.

**reservations**: `reservation_id`, `search_id`, `user_id`, `pharmacy_id`, `product_id`, `quantity`, `requested_at`,
`status` (completed / accepted_not_collected / rejected_out_of_stock / rejected_other / no_response_expired), `responded_at`,
`response_minutes`, `completed_at`, `distance_km`. A reservation is only confirmed once the pharmacy accepts; `no_response_expired` and
`rejected_out_of_stock` (mostly stale listings) are modelled on purpose.

**shortage_events**: `event_id`, `region`, `event_type` (demand_surge or supply_disruption), `cause`, `molecules`, `start_date`, `end_date`,
`demand_multiplier_peak`, `supplier_fill_rate`, `extra_lead_days`. 15 events across the three cities.

**region_weekly_molecule** (the shortage-model table): `week_start`, `region`, `molecule`, `category`, `n_pharmacies_reporting`, `n_skus_tracked`,
`units_sold`, `demand_ratio_vs_prior4w`, `avg_days_of_cover`, `sku_stockout_share` (share of tracked pharmacy-product pairs with 2+ stock-out
days that week), `searches`, `unavailable_search_share`, labels `shortage_observed` (= `sku_stockout_share` >= 0.20),
`shortage_next_2w` (shortage observed in either of the next 2 weeks; this is the prediction target), `gt_event_active`.
Only rows with at least 3 reporting pharmacies are kept. The output is a **shortage-risk indicator**, not proof a medicine is unavailable
everywhere, matching your brief.

## 4. How the simulation behaves (so you can explain and defend it)
- Demand per pharmacy x product = base rate (popularity x pharmacy size) x seasonality (monsoon, winter, summer; Chennai's monsoon is Oct-Dec,
  the other two cities Jun-Sep) x weekday effect x yearly trend x event multiplier, with over-dispersed (gamma-Poisson) noise.
  Chronic medicines (diabetes, BP, thyroid) peak in the first 10 days of each month (refill behaviour).
- Replenishment uses a reorder-point / order-up-to policy driven by a moving average of sales, with supplier lead times. The lag in that
  average is what turns a demand surge into stock-outs.
- Two shortage mechanisms: **demand surges** (outbreaks, seasonal waves) and **supply disruptions** (low supplier fill rate, longer lead times,
  mild hoarding). About 74% of weeks inside an event show an observed shortage; the rest are mild events, which are useful hard negatives.
  Outside events, about 1% of weeks show chance shortages, so the label is not a perfect function of the event list.
- Anomalies are injected at about 0.2% of pharmacy-product-days (4,108 labelled rows), labels in `gt_anomaly_type`.
- Pharmacies miss sync days (maturity-dependent); a few have long outages.

## 5. Suggested tasks and evaluation
1. **Fuzzy / semantic matching**: index `medicine_catalog` (brand + generic), score `search_logs.query_text` against `gt_intended_product_id` /
   `gt_intended_molecule`; report top-1 / top-5 accuracy overall and by `gt_typo_type`.
2. **Demand forecasting**: per pharmacy x product, predict next 7-14 days of `units_sold`. Split by time, e.g. train to 2026-08-31, test
   September to 2026-12-10. Compare naive seasonal, Linear Regression, Random Forest, XGBoost. Report MAE / RMSE / sMAPE.
   Tip: sales are censored when stock hits zero; `gt_unmet_demand` lets you quantify that effect.
3. **Anomaly detection**: features such as expected-vs-recorded stock difference, rolling z-score of sales; Isolation Forest / rule baselines;
   evaluate precision, recall, F1 against `gt_anomaly_type`.
4. **Shortage-risk prediction**: use `region_weekly_molecule` with a time-based split (e.g. train to 2026-07-31, test from 2026-08-15; leave a gap
   because labels look 2 weeks ahead). Positives are rare (about 2%), so use class weights and report PR-AUC, recall at a fixed alert rate, and
   lead time. A quick Random Forest baseline on the 7 numeric features gave ROC-AUC about 0.83 and PR-AUC about 0.33 (prevalence 0.02), so there is clear room to improve
   with lag features, per-molecule baselines and neighbouring-city signals.
5. **System tests**: `inventory_snapshot` and `reservations` give realistic data for availability screens, reservation workflow and dashboards.

## 6. Limitations (put these in your report)
- Synthetic behaviour and parameters are my assumptions, not measured from real pharmacies; real data would be noisier and messier.
- Only about 461 products and 83 molecules are stocked, versus the full catalogue; controlled-substance and injection products were excluded.
- Three cities, 36 pharmacies, one year: seasonal patterns are learned from a single cycle.
- The catalogue's `therapeutic_class` is mostly "other", so `category` was assigned by me for the stocked molecules.
- Grouping by `molecule` is for shortage analytics only. The dataset deliberately contains no substitution or equivalence table;
  as your brief says, any alternative medicine needs professional verification.
- Prices are MRP-based; no GST, batch-level stock or supplier network modelled.

## 7. Regenerate or tweak
`python generate_dataset.py indian_pharmaceutical_products_clean.csv pharmacy_dataset`  (about 15 s, needs pandas and numpy).
Change `SEED`, `N_PHARM_PER_CITY`, `N_CUSTOMERS`, `N_SEARCHES`, the `SPEC` list (molecules, popularity, SKU counts) or the `EV` list (events) at the top.
