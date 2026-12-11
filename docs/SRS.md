# Software Requirements Specification (SRS) — MediFind

**Project:** MediFind — Intelligent Medicine Availability and Shortage Prediction Platform  
**Degree Program:** Final-Year BCA (AI Specialization)  
**Version:** 1.0 (Phase 1 Baseline)

---

## 1. Introduction

### 1.1 Purpose
MediFind connects patients/customers with nearby pharmacies, surfaces verified vs. stale medicine stock availability, manages reservation requests confirmed only by pharmacists, and applies machine learning to forecast demand, flag stock anomalies, and compute local shortage risk indicators.

### 1.2 Scope & Safety Guardrails
- **Medicine Catalogue:** Derived from `indian_pharmaceutical_products_clean.csv` (~253,973 products).
- **Hard Safety Constraints:**
  1. MediFind **never** recommends medicine substitutes or claims two medicines are medically equivalent. Any mention of alternatives displays only: *"Please consult a doctor or pharmacist before using any alternative."*
  2. MediFind **never** provides medical advice or dosage instructions.
  3. Demand forecasts and local shortage risk scores are strictly labelled as AI predictions / risk indicators, never guarantees.

---

## 2. User Roles & Actors

| Actor | Role Identifier | Primary Capabilities |
|---|---|---|
| **Customer** | `customer` | Register/login, search medicines (typo-tolerant + semantic), filter by distance/price, view verified vs. stale availability, request & track reservations. |
| **Pharmacy Owner** | `pharmacy_owner` | Register pharmacy with coordinates, manage inventory (CRUD + CSV bulk upload), accept/reject/complete reservations, review demand forecasts & anomaly alerts. |
| **Administrator** | `admin` | Verify pharmacies, monitor system-wide availability by locality, inspect top/unavailable searches, review shortage risk trends & ML metrics, manage users. |

---

## 3. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| **FR-1** | **Authentication & RBAC:** Support registration and login for `customer`, `pharmacy_owner`, and `admin` using bcrypt password hashing and JWT access/refresh tokens. Public signup is restricted to `customer` and `pharmacy_owner`. | High |
| **FR-2** | **Pharmacy Onboarding:** Allow `pharmacy_owner` accounts to register a pharmacy profile with name, city, locality, address, latitude/longitude, and size tier. | High |
| **FR-3** | **Inventory Management:** Allow pharmacy owners to add, update, delete, and bulk-upload (CSV) stock items (`quantity`, `mrp_inr`, `selling_price_inr`, optional `expiry_date`, `last_updated`). Log every stock change in `stock_movements`. | High |
| **FR-4** | **Intelligent Medicine Search:** Normalize queries, apply RapidFuzz fuzzy matching ("Did you mean...?"), and rerank with `sentence-transformers` semantic embeddings. Support radius filtering and distance/price sorting. | High |
| **FR-5** | **Availability Verification Separation:** Classify listings into **Confirmed Available** (updated within configurable `STALE_THRESHOLD_HOURS`, default 48h), **Stale/Unverified** (older than threshold), and **Out of Stock** (`quantity == 0`). | High |
| **FR-6** | **Reservation Lifecycle:** Customers create `requested` reservations (not confirmed until pharmacy accepts). Pharmacies `accept` or `reject`; on `completed` pickup, inventory is decremented and logged. Unanswered requests expire (`expired`). | High |
| **FR-7** | **Demand Forecasting:** Train and compare Linear Regression, Random Forest, XGBoost, and `statsmodels` time-series models using chronological train/test splits; report MAE, RMSE, and sMAPE/MAPE. | High |
| **FR-8** | **Stock Anomaly Detection:** Combine IsolationForest with rule-based checks (expected vs. recorded closing stock mismatch, sudden zero stock, abnormal sales spikes) and expose alerts for pharmacy review. | High |
| **FR-9** | **Local Shortage Risk Intelligence:** Aggregate regional stockout shares, days of cover, demand trends, and unavailable search shares into per-molecule, per-locality risk levels (`low`, `medium`, `high`). | High |
| **FR-10** | **Role Dashboards:** Provide Pharmacy Dashboard (stock, low stock, forecast, anomaly review) and Admin Dashboard (locality availability, search trends, unavailable medicines, shortage trends, user/pharmacy management). | Medium |

---

## 4. Non-Functional Requirements

| ID | Category | Specification |
|---|---|---|
| **NFR-1** | **Security** | Passwords hashed with `bcrypt`; secrets stored in `.env` (never committed); strict role guards on all protected endpoints; rate limiting (`slowapi`) on `/auth/*` and `/search/*`. |
| **NFR-2** | **Validation** | All API inputs validated via Pydantic v2 (coordinate bounds, positive quantities/prices, valid enums). |
| **NFR-3** | **Reproducibility** | Fixed random seeds (`SEED=42`), chronological ML splits (no data leakage from `gt_*` columns), versioned model artifacts in `/ml/models/`. |
| **NFR-4** | **Portability** | Docker Compose one-command startup with PostgreSQL 16; `USE_SQLITE=true` fallback for zero-dependency local dev. |
| **NFR-5** | **Maintainability & Testing** | Layered FastAPI architecture (`routers` / `services` / `repositories` / `schemas`); >=70% backend test coverage (`pytest` + `httpx`) and Vitest frontend tests. |
| **NFR-6** | **Usability & Accessibility** | Responsive Tailwind layout, clear ARIA roles/labels, keyboard accessibility, and persistent medical safety disclaimers. |

---

## 5. Key Use Cases

### UC-1: Pharmacy Owner Registration & Onboarding
1. User navigates to `/register`, selects **Pharmacy Owner**, and enters personal + pharmacy details including city, locality, and coordinates.
2. Backend validates inputs, hashes password with bcrypt, creates `User` (`pharmacy_owner`) and `Pharmacy` (`is_verified=False`), and returns JWT access/refresh tokens.
3. Admin later verifies the pharmacy via `PATCH /api/v1/admin/pharmacies/{id}/verify`.

### UC-2: Typo-Tolerant Medicine Search & Availability Check
1. Customer enters `"Paracetmol 500"` with optional location radius.
2. Search pipeline normalizes text, suggests `"Did you mean: Paracetamol?"` via RapidFuzz, and ranks catalogue matches using semantic embeddings.
3. Availability view displays nearby pharmacies grouped into **Confirmed Available**, **Stale/Unverified**, and **Out of Stock**, with a mandatory safety notice.

### UC-3: Two-Step Medicine Reservation
1. Customer submits reservation request (`status = requested`); UI clearly states *"Awaiting pharmacy confirmation"*.
2. Pharmacy owner reviews request and clicks **Accept** (`accepted`) or **Reject** (`rejected`).
3. Upon customer pickup, pharmacy marks **Completed** (`completed`), atomically decrementing inventory and writing a `stock_movements` record.
