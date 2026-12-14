# System Design Document (`/docs/design.md`) — MediFind

**Project:** MediFind — Intelligent Medicine Availability and Shortage Prediction Platform  
**Architecture Style:** Layered Monorepo (React SPA + FastAPI REST API + Offline/Online ML Pipeline)

---

## 1. High-Level System Architecture

```mermaid
flowchart TD
    subgraph Client["React + TypeScript + Tailwind SPA"]
        C1["Customer UI (Search, Leaflet Map, Reservations, Shortages)"]
        C2["Pharmacy UI (Dashboard, Inventory CRUD/CSV, Reservations, Anomalies)"]
        C3["Admin UI (Locality Analytics, Shortage Trends, User & Pharmacy Mgmt)"]
    end

    subgraph API["FastAPI Backend (Layered)"]
        MW["SlowAPI Rate Limiter + CORS + JWT RBAC Dependencies"]
        R["Routers (/auth, /medicines, /search, /pharmacies, /reservations, /ml, /admin)"]
        S["Services (Auth, Search, Availability, Inventory, Reservation, Dashboard, ML)"]
        Repo["Repositories (SQLAlchemy 2.x)"]
    end

    subgraph ML["ML & NLP Engine (/ml)"]
        NLP["Normalizer + RapidFuzz + sentence-transformers"]
        Models["Versioned Models (/ml/models/*.joblib)"]
    end

    subgraph DB["Persistence"]
        Store[("PostgreSQL 16 / SQLite Fallback")]
    end

    C1 --> MW
    C2 --> MW
    C3 --> MW
    MW --> R
    R --> S
    S --> Repo
    Repo --> Store
    S --> NLP
    S --> Models
```

---

## 2. Database Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ PHARMACIES : "owns"
    USERS ||--o{ RESERVATIONS : "requests"
    USERS ||--o{ SEARCH_LOGS : "performs"
    PHARMACIES ||--o{ INVENTORY_ITEMS : "stocks"
    MEDICINES ||--o{ INVENTORY_ITEMS : "listed_in"
    PHARMACIES ||--o{ STOCK_MOVEMENTS : "logs"
    MEDICINES ||--o{ STOCK_MOVEMENTS : "tracked_in"
    PHARMACIES ||--o{ RESERVATIONS : "receives"
    MEDICINES ||--o{ RESERVATIONS : "reserved_for"
    PHARMACIES ||--o{ ANOMALY_ALERTS : "flagged_for"
    MEDICINES ||--o{ ANOMALY_ALERTS : "involved_in"
    MEDICINES ||--o{ SEARCH_LOGS : "matched_to"

    USERS {
        int id PK
        string email UK
        string password_hash
        string role
        string city
        bool is_active
    }
    PHARMACIES {
        int id PK
        int owner_id FK
        string name
        string city
        string locality
        float latitude
        float longitude
        bool is_verified
    }
    MEDICINES {
        int id PK
        int source_product_id UK
        string brand_name
        string normalized_name
        string generic_name
        string category
        bool in_inventory_universe
    }
    INVENTORY_ITEMS {
        int id PK
        int pharmacy_id FK
        int medicine_id FK
        int quantity
        float selling_price_inr
        datetime last_updated
        string verification_status
    }
    STOCK_MOVEMENTS {
        int id PK
        int pharmacy_id FK
        int medicine_id FK
        string movement_type
        int quantity_delta
        int opening_stock
        int closing_stock
        datetime recorded_at
    }
    RESERVATIONS {
        int id PK
        int customer_id FK
        int pharmacy_id FK
        int medicine_id FK
        int quantity
        string status
        datetime requested_at
        datetime completed_at
    }
```

---

## 3. Sequence Diagram — Intelligent Search & Availability Checking

```mermaid
sequenceDiagram
    actor Customer
    participant UI as SearchPage / MedicineDetailPage
    participant API as FastAPI (/search & /medicines)
    participant NLP as SearchService (RapidFuzz + MiniLM)
    participant DB as SQLite / PostgreSQL

    Customer->>UI: Enter "Paracetmol" + city/radius
    UI->>API: GET /api/v1/search/medicines?q=Paracetmol&lat=...&radius_km=15
    API->>NLP: normalize("Paracetmol") -> detect typo
    NLP-->>API: did_you_mean="paracetamol", shortlist top-15 candidates
    NLP->>NLP: RapidFuzz WRatio + sentence-transformers cosine rerank
    API->>DB: Join live InventoryItem + Pharmacy within radius_km
    API->>DB: Insert SearchLog telemetry
    API-->>UI: Ranked candidates + confidence_score + Did-You-Mean + safety_notice
    Customer->>UI: Click "Check Availability & Map"
    UI->>API: GET /api/v1/medicines/{id}/availability?lat=...&lng=...
    API->>DB: Load InventoryItem + Pharmacy
    API-->>UI: confirmed_available (<=48h), stale_unverified (>48h), out_of_stock (qty=0)
```

---

## 4. Sequence Diagram — Two-Step Reservation Workflow

```mermaid
sequenceDiagram
    actor Customer
    actor Pharmacist
    participant API as FastAPI (/reservations)
    participant DB as SQLite / PostgreSQL

    Customer->>API: POST /api/v1/reservations (qty=2)
    API->>DB: Verify stock >= 2 (DO NOT deduct stock)
    API->>DB: Insert Reservation (status="requested", expires_at=+2h)
    API-->>Customer: 201 Created ("Awaiting pharmacy confirmation")

    Pharmacist->>API: GET /api/v1/reservations/pharmacy
    API->>DB: Auto-expire overdue requests (>2h)
    API-->>Pharmacist: Pending queue

    Pharmacist->>API: PATCH /api/v1/reservations/{id}/accept
    API->>DB: Verify stock >= 2, set status="accepted"
    API-->>Pharmacist: 200 OK ("Confirmed by pharmacy")

    Customer->>Pharmacist: Picks up medicine at store
    Pharmacist->>API: PATCH /api/v1/reservations/{id}/complete
    API->>DB: Decrement InventoryItem.quantity (-2)
    API->>DB: Insert StockMovement (type="reservation_complete", delta=-2)
    API->>DB: Set Reservation status="completed"
    API-->>Pharmacist: 200 OK
```

---

## 5. Security, Safety & Accessibility Architecture
- **RBAC:** `customer`, `pharmacy_owner`, and `admin` enforced via FastAPI `require_roles(...)` dependencies; public registration blocks `admin` creation.
- **Rate Limiting:** `slowapi` limits `/api/v1/auth/*` (`15/minute`) and `/api/v1/search/*` (`60/minute`).
- **Safety Invariants:** Persistent `SafetyBanner` + API `safety_notice` prohibit clinical advice or substitution; all ML forecast and shortage outputs carry explicit prediction/risk-indicator disclaimers.
- **Accessibility:** Skip-to-main link, semantic `<main id="main-content">` landmark, mobile drawer `aria-expanded`, `scope="col"` table headers, and color-independent text badges.
