#!/usr/bin/env python3
"""
Synthetic pharmacy availability / shortage-intelligence dataset generator.

Real data   : medicine catalogue (brand, manufacturer, MRP, composition) from the
              Indian pharmaceutical products CSV supplied by the project owner.
Synthetic   : everything else (pharmacies, users, stock, sales, searches,
              reservations, shortage events). No real people or pharmacies.

Usage: python generate_dataset.py <catalog.csv> <out_dir>
Fully reproducible (SEED below).
"""
import ast, math, os, re, sys
from datetime import date, timedelta
import numpy as np
import pandas as pd

SEED = 42
CATALOG_CSV = sys.argv[1] if len(sys.argv) > 1 else "indian_pharmaceutical_products_clean.csv"
OUT = sys.argv[2] if len(sys.argv) > 2 else "pharmacy_dataset"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(SEED)

START = date(2025, 12, 11)
D = 365
END = START + timedelta(days=D - 1)          # 2026-12-10
DATES = pd.date_range(START, periods=D)
DSTR = DATES.strftime("%Y-%m-%d").to_numpy()
N_PHARM_PER_CITY = 12
N_CUSTOMERS = 3000
N_SEARCHES = 45000

# ------------------------------------------------------------------ profiles
# m = monsoon amplitude, w = winter amplitude, s = summer amplitude
PROFILES = {
    "fever_pain":   dict(m=0.35, w=0.10, s=0.00, chronic=False, cat="Analgesic / Antipyretic"),
    "antibiotic":   dict(m=0.30, w=0.12, s=0.00, chronic=False, cat="Antibiotic / Anti-infective"),
    "allergy_resp": dict(m=0.08, w=0.45, s=0.00, chronic=False, cat="Allergy & Respiratory"),
    "gi":           dict(m=0.40, w=0.00, s=0.15, chronic=False, cat="Gastrointestinal"),
    "diabetes":     dict(m=0.00, w=0.00, s=0.00, chronic=True,  cat="Antidiabetic"),
    "cardio":       dict(m=0.00, w=0.00, s=0.00, chronic=True,  cat="Cardiovascular"),
    "endocrine":    dict(m=0.00, w=0.00, s=0.00, chronic=True,  cat="Thyroid / Endocrine"),
    "supplement":   dict(m=0.00, w=0.00, s=0.00, chronic=False, cat="Vitamins & Supplements"),
    "derm":         dict(m=0.40, w=0.00, s=0.20, chronic=False, cat="Dermatology / Topical"),
    "steroid":      dict(m=0.05, w=0.10, s=0.00, chronic=False, cat="Corticosteroid"),
    "neuro":        dict(m=0.00, w=0.00, s=0.00, chronic=True,  cat="Neuropathic / Pain (CNS)"),
    "urology":      dict(m=0.00, w=0.00, s=0.00, chronic=True,  cat="Urology"),
    "antiparasitic":dict(m=0.10, w=0.00, s=0.00, chronic=False, cat="Anthelmintic / Antiparasitic"),
}
PROF_NAMES = list(PROFILES)

# (primary_ingredient exactly as in catalogue, profile, popularity 1-10, target SKUs)
SPEC = [
 ("Paracetamol","fever_pain",10,10),("Ibuprofen","fever_pain",6,5),("Diclofenac","fever_pain",7,6),
 ("Aceclofenac","fever_pain",7,6),("Mefenamic Acid","fever_pain",5,4),("Etoricoxib","fever_pain",5,4),
 ("Azithromycin","antibiotic",8,8),("Amoxycillin","antibiotic",8,8),("Cefixime","antibiotic",7,6),
 ("Cefpodoxime Proxetil","antibiotic",6,4),("Ofloxacin","antibiotic",5,3),("Ciprofloxacin","antibiotic",5,4),
 ("Levofloxacin","antibiotic",5,4),("Doxycycline","antibiotic",5,4),("Metronidazole","antibiotic",6,4),
 ("Cefuroxime","antibiotic",5,3),("Nitrofurantoin","antibiotic",3,2),
 ("Cetirizine","allergy_resp",8,6),("Levocetirizine","allergy_resp",8,8),("Montelukast","allergy_resp",7,6),
 ("Ambroxol","allergy_resp",6,5),("Chlorpheniramine Maleate","allergy_resp",5,4),("Phenylephrine","allergy_resp",5,3),
 ("Dextromethorphan Hydrobromide","allergy_resp",4,2),("Levosalbutamol","allergy_resp",5,4),("Salbutamol","allergy_resp",5,4),
 ("Budesonide","allergy_resp",4,3),("Xylometazoline","allergy_resp",5,3),("Oxymetazoline","allergy_resp",3,2),
 ("Pantoprazole","gi",9,8),("Rabeprazole","gi",7,5),("Omeprazole","gi",6,4),("Esomeprazole","gi",6,4),
 ("Domperidone","gi",8,6),("Ondansetron","gi",7,5),("Racecadotril","gi",4,3),("Dicyclomine","gi",5,3),
 ("Drotaverine","gi",5,3),("Loperamide","gi",4,2),("Bisacodyl","gi",3,2),("Lactobacillus","gi",4,2),
 ("Albendazole","antiparasitic",5,3),("Ivermectin","antiparasitic",4,3),
 ("Metformin","diabetes",9,8),("Glimepiride","diabetes",8,6),("Gliclazide","diabetes",6,4),
 ("Sitagliptin","diabetes",5,3),("Vildagliptin","diabetes",5,3),("Teneligliptin","diabetes",5,3),
 ("Amlodipine","cardio",9,6),("Telmisartan","cardio",9,7),("Losartan","cardio",7,5),("Atorvastatin","cardio",9,7),
 ("Rosuvastatin","cardio",8,6),("Metoprolol Succinate","cardio",6,4),("Atenolol","cardio",5,3),
 ("Clopidogrel","cardio",5,3),("Aspirin","cardio",5,3),("Furosemide","cardio",4,2),
 ("Thyroxine","endocrine",9,5),
 ("Methylcobalamin","supplement",7,5),("Vitamin D3","supplement",6,4),("Calcium Carbonate","supplement",6,3),
 ("Ferrous Ascorbate","supplement",5,3),("Folic Acid","supplement",4,2),("Zinc Gluconate","supplement",4,2),
 ("Gabapentin","neuro",5,3),("Pregabalin","neuro",6,3),("Hydroxychloroquine","neuro",3,2),
 ("Tamsulosin","urology",6,3),("Finasteride","urology",4,2),
 ("Prednisolone","steroid",5,3),("Deflazacort","steroid",5,3),("Methylprednisolone","steroid",4,3),
 ("Clobetasol","derm",6,3),("Ketoconazole","derm",5,3),("Luliconazole","derm",5,3),("Terbinafine","derm",5,3),
 ("Mupirocin","derm",5,3),("Povidone Iodine","derm",5,3),("Fluconazole","derm",5,3),("Itraconazole","derm",4,3),
 ("Diclofenac diethylamine","derm",6,3),
]
SPEC_PROF = {s[0]: s[1] for s in SPEC}
FORMS = ["tablet","capsule","syrup","suspension","drops","cream","gel","ointment",
         "inhaler","respules","solution","spray","powder"]
BLACKLIST = re.compile(r"tramadol|alprazolam|clonazepam|codeine|nandrolone|zolpidem|morphine|diazepam", re.I)

# ------------------------------------------------------------------ 1. catalogue
print("loading catalogue ...")
raw = pd.read_csv(CATALOG_CSV)
raw["brand_name"] = raw.brand_name.astype(str).str.strip()
raw["manufacturer"] = raw.manufacturer.astype(str).str.strip()
raw["mf_rank"] = raw.manufacturer.map(raw.manufacturer.value_counts())

def comp_str(s):
    try:
        lst = ast.literal_eval(s)
    except Exception:
        return None
    parts = []
    for i in lst:
        nm = re.sub(r"\s+", " ", str(i.get("name", "")).strip())
        st = str(i.get("strength", "") or "").strip()
        parts.append((nm + " " + st).strip())
    return " + ".join(sorted(parts))

selected, missing = [], []
for ing, prof, pop, n in SPEC:
    c = raw[(raw.primary_ingredient == ing) & (~raw.is_discontinued) & raw.dosage_form.isin(FORMS)
            & raw.pack_size.notna() & raw.price_inr.between(3, 3000) & (raw.num_active_ingredients <= 2)].copy()
    if c.empty:
        missing.append(ing); continue
    c["composition"] = c.active_ingredients.map(comp_str)
    c = c.dropna(subset=["composition"])
    c = c[~c.composition.str.contains(BLACKLIST)]
    c["grp"] = c.composition + " | " + c.dosage_form
    med = c.groupby("grp").price_inr.transform("median")
    c = c[(c.price_inr >= 0.4 * med) & (c.price_inr <= 2.5 * med)].drop_duplicates("brand_name")
    gs = c.grp.value_counts()
    score = {g: cnt * (1.6 if " + " not in g.split(" | ")[0] else 1.0) for g, cnt in gs.items()}
    n = math.ceil(n * 1.3)
    groups = sorted(score, key=score.get, reverse=True)[: math.ceil(n / 2)]
    taken = 0
    for g in groups:
        sub = (c[c.grp == g].sort_values(["mf_rank", "price_inr"], ascending=[False, True])
               .drop_duplicates("manufacturer").head(2))
        for _, r in sub.iterrows():
            if taken >= n: break
            selected.append(dict(product_id=int(r.product_id), molecule=ing, profile=prof, mol_pop=pop,
                                 composition=r.composition, composition_key=r.grp))
            taken += 1
print("missing molecules:", missing)
sel = pd.DataFrame(selected)
U = raw.merge(sel, on="product_id", how="inner").reset_index(drop=True)
S = len(U)
print("SKUs in inventory universe:", S, "| molecules:", U.molecule.nunique())

U["sku_idx"] = np.arange(S)
U["category"] = U.profile.map(lambda p: PROFILES[p]["cat"])
pop_sku = np.clip(U.mol_pop.to_numpy() + rng.normal(0, 0.6, S), 0.5, 10.5)
rate0 = 0.1 * 1.5 ** (pop_sku - 1) * rng.lognormal(0, 0.35, S)      # packs/day for a "medium" pharmacy
prof_s = U.profile.map(PROF_NAMES.index).to_numpy()
chronic_s = U.profile.map(lambda p: PROFILES[p]["chronic"]).to_numpy()
mol_names = sorted(U.molecule.unique())
mol_s = U.molecule.map(mol_names.index).to_numpy()
mol_skus = {m: np.where(mol_s == m)[0] for m in range(len(mol_names))}

# lean catalogue (all products) -------------------------------------------------
cat_out = raw[["product_id", "brand_name", "manufacturer", "dosage_form", "pack_size", "pack_unit",
               "price_inr", "primary_ingredient", "primary_strength", "num_active_ingredients",
               "therapeutic_class", "is_discontinued"]].rename(
    columns={"price_inr": "mrp_inr", "primary_ingredient": "generic_name", "primary_strength": "strength"})
cat_out = cat_out.merge(U[["product_id", "composition", "category"]], on="product_id", how="left")
cat_out["in_inventory_universe"] = cat_out.product_id.isin(U.product_id)
cat_out.to_csv(f"{OUT}/medicine_catalog.csv", index=False)

# ------------------------------------------------------------------ 2. geography / pharmacies / users
CITIES = {
 "Bengaluru": [("Indiranagar", 12.9784, 77.6408), ("Jayanagar", 12.9299, 77.5838), ("Whitefield", 12.9698, 77.7500), ("Yelahanka", 13.1007, 77.5963)],
 "Chennai":   [("Adyar", 13.0012, 80.2565), ("T Nagar", 13.0418, 80.2341), ("Velachery", 12.9815, 80.2180), ("Anna Nagar", 13.0850, 80.2101)],
 "Hyderabad": [("Banjara Hills", 17.4126, 78.4482), ("Kukatpally", 17.4948, 78.3996), ("Secunderabad", 17.4399, 78.4983), ("Gachibowli", 17.4401, 78.3489)],
}
CITY_NAMES = list(CITIES)
PREF = ["Sri Lakshmi","Health Plus","MedCare","LifeLine","City","Sai Ram","Green Cross","Apex","Wellness Hub","Care & Cure",
        "Annapurna","New Era","Metro","Janani","Shanti","Prime","Royal","Trust","Nova","Kaveri","Vijaya","Surya","Ganga","Om Sai","Arogya"]
SUFF = ["Medicals","Pharmacy","Medical Store","Drug House","Chemists"]

ph_rows = []
for ci, (city, locs) in enumerate(CITIES.items()):
    for k in range(N_PHARM_PER_CITY):
        loc = locs[k % len(locs)]
        tier = rng.choice(["small", "medium", "large"], p=[0.4, 0.4, 0.2])
        ph_rows.append(dict(city=city, city_idx=ci, locality=loc[0],
                            latitude=round(loc[1] + rng.normal(0, 0.006), 6), longitude=round(loc[2] + rng.normal(0, 0.006), 6),
                            size_tier=tier))
PH = pd.DataFrame(ph_rows)
Ph = len(PH)
PH["pharmacy_id"] = np.arange(1, Ph + 1)
names = rng.permutation([f"{p} {s}" for p in PREF for s in SUFF])[:Ph]
PH["pharmacy_name"] = [f"{n} - {l}" for n, l in zip(names, PH.locality)]
size_f = PH.size_tier.map({"small": 0.6, "medium": 1.0, "large": 1.7}).to_numpy()
size_shift = PH.size_tier.map({"small": 0.8, "medium": 0.0, "large": -1.0}).to_numpy()
maturity = rng.uniform(0.62, 0.99, Ph)
cycle = np.where(PH.size_tier == "large", 1, np.where(PH.size_tier == "medium", rng.integers(1, 3, Ph), rng.integers(2, 4, Ph)))
lead_base = rng.choice([1, 2, 3], size=Ph, p=[0.4, 0.4, 0.2])
disc = rng.choice([0.0, 0.05, 0.10], size=Ph, p=[0.35, 0.4, 0.25])
PH["registered_date"] = [(START - timedelta(days=int(x))).isoformat() for x in rng.integers(30, 700, Ph)]
PH["is_verified"] = rng.random(Ph) < 0.9
PH["owner_user_id"] = N_CUSTOMERS + PH.pharmacy_id
city_p_ph = PH.city_idx.to_numpy()

# users (no PII) -----------------------------------------------------------------
cu_city = rng.integers(0, 3, N_CUSTOMERS)
cu_loc = [rng.integers(0, 4) for _ in range(N_CUSTOMERS)]
cu_lat = np.array([CITIES[CITY_NAMES[c]][l][1] for c, l in zip(cu_city, cu_loc)]) + rng.normal(0, 0.012, N_CUSTOMERS)
cu_lon = np.array([CITIES[CITY_NAMES[c]][l][2] for c, l in zip(cu_city, cu_loc)]) + rng.normal(0, 0.012, N_CUSTOMERS)
reg_day = np.where(rng.random(N_CUSTOMERS) < 0.35, -rng.integers(1, 300, N_CUSTOMERS), rng.integers(0, 330, N_CUSTOMERS))
users = pd.DataFrame(dict(user_id=np.arange(1, N_CUSTOMERS + 1), role="customer", city=[CITY_NAMES[c] for c in cu_city],
                          locality=[CITIES[CITY_NAMES[c]][l][0] for c, l in zip(cu_city, cu_loc)],
                          latitude=cu_lat.round(6), longitude=cu_lon.round(6),
                          created_at=[(START + timedelta(days=int(x))).isoformat() for x in reg_day]))
owners = pd.DataFrame(dict(user_id=PH.owner_user_id, role="pharmacy_owner", city=PH.city, locality=PH.locality,
                           latitude=PH.latitude, longitude=PH.longitude, created_at=PH.registered_date))
admins = pd.DataFrame(dict(user_id=[N_CUSTOMERS + Ph + 1, N_CUSTOMERS + Ph + 2], role="administrator", city="(all)",
                           locality="", latitude=np.nan, longitude=np.nan, created_at=(START - timedelta(days=800)).isoformat()))
pd.concat([users, owners, admins]).to_csv(f"{OUT}/users.csv", index=False)

# ------------------------------------------------------------------ 3. stocking (pharmacy x SKU pairs)
pairs_p, pairs_s = [], []
for p in range(Ph):
    prob = 0.03 + 0.95 / (1 + np.exp(-(pop_sku - (7 + size_shift[p])) / 1.2))
    take = np.where(rng.random(S) < prob)[0]
    pairs_p += [p] * len(take); pairs_s += list(take)
pharm_p = np.array(pairs_p); sku_p = np.array(pairs_s)
missing_sku = set(range(S)) - set(sku_p.tolist())
for s in missing_sku:                                    # make sure every SKU is stocked somewhere
    p = int(rng.integers(0, Ph)); pharm_p = np.append(pharm_p, p); sku_p = np.append(sku_p, s)
P = len(pharm_p)
city_p = city_p_ph[pharm_p]; prof_p = prof_s[sku_p]; chronic_p = chronic_s[sku_p]; mol_p = mol_s[sku_p]
print("pharmacy x SKU pairs:", P, "avg SKUs/pharmacy:", round(P / Ph, 1))

# ------------------------------------------------------------------ 4. seasonality + events
doy = np.array([(START + timedelta(days=i)).timetuple().tm_yday for i in range(D)])
def bump(center, sigma):
    d = np.abs(doy - center); d = np.minimum(d, 365 - d)
    return np.exp(-0.5 * (d / sigma) ** 2)
SEAS = np.ones((len(PROF_NAMES), 3, D), dtype=np.float32)
for pi, pn in enumerate(PROF_NAMES):
    pr = PROFILES[pn]
    for ci, city in enumerate(CITY_NAMES):
        mons = bump(320, 32) if city == "Chennai" else bump(215, 38)   # NE vs SW monsoon
        SEAS[pi, ci] = 1 + pr["m"] * mons + pr["w"] * bump(15, 38) + pr["s"] * bump(110, 30)
dow = np.array([(START + timedelta(days=i)).weekday() for i in range(D)])
WD = np.array([1.08, 1.0, 1.0, 1.0, 1.02, 1.05, 0.80])[dow]
dom = np.array([(START + timedelta(days=i)).day for i in range(D)])
MONTHFAC = np.where(dom <= 10, 1.2, 0.93)

EV = [  # id, city, type, cause, molecules, start, end, demand peak, fill rate, extra lead days
 ("EV01","Hyderabad","demand_surge","winter respiratory wave",["Levocetirizine","Montelukast","Ambroxol","Levosalbutamol"],date(2025,12,18),date(2026,1,25),2.0,0.80,1),
 ("EV02","Hyderabad","supply_disruption","distributor shortfall",["Pantoprazole"],date(2026,1,12),date(2026,2,14),1.15,0.30,4),
 ("EV03","Bengaluru","supply_disruption","manufacturer batch delay",["Azithromycin"],date(2026,3,2),date(2026,4,12),1.15,0.25,5),
 ("EV04","Chennai","supply_disruption","distributor shortfall",["Telmisartan"],date(2026,5,4),date(2026,6,7),1.20,0.20,6),
 ("EV05","Hyderabad","demand_surge","gastroenteritis outbreak",["Ondansetron","Domperidone","Racecadotril","Loperamide"],date(2026,7,8),date(2026,8,2),2.4,0.75,2),
 ("EV06","Bengaluru","demand_surge","viral / dengue fever wave",["Paracetamol"],date(2026,8,3),date(2026,9,6),2.6,0.75,2),
 ("EV07","Chennai","supply_disruption","manufacturer batch delay",["Amoxycillin"],date(2026,9,14),date(2026,10,18),1.15,0.30,5),
 ("EV08","Chennai","demand_surge","NE-monsoon fever wave",["Paracetamol"],date(2026,10,26),date(2026,12,1),2.4,0.75,2),
 ("EV09","Bengaluru","supply_disruption","distributor shortfall",["Metformin"],date(2026,11,2),date(2026,11,30),1.15,0.35,4),
 ("EV10","Bengaluru","demand_surge","winter allergy / cold wave",["Cetirizine","Levocetirizine"],date(2026,1,5),date(2026,2,6),2.2,0.75,2),
 ("EV11","Chennai","supply_disruption","distributor shortfall",["Pantoprazole"],date(2026,7,6),date(2026,8,9),1.15,0.25,5),
 ("EV12","Hyderabad","supply_disruption","manufacturer batch delay",["Amlodipine"],date(2026,9,7),date(2026,10,4),1.20,0.25,5),
 ("EV13","Bengaluru","supply_disruption","distributor shortfall",["Cefixime"],date(2026,6,1),date(2026,7,5),1.15,0.30,4),
 ("EV14","Hyderabad","supply_disruption","manufacturer batch delay",["Metformin"],date(2026,3,16),date(2026,4,19),1.15,0.30,4),
 ("EV15","Chennai","demand_surge","NE-monsoon cold / allergy wave",["Levocetirizine","Ambroxol"],date(2025,12,14),date(2026,1,20),2.2,0.75,2),
]
def ev_shape(e):
    s = (e[5] - START).days; t = (e[6] - START).days
    days = np.arange(max(s, 0), min(t, D - 1) + 1)
    up = np.clip((days - s + 1) / 7, 0, 1); down = np.clip((t - days + 1) / 10, 0, 1)
    dem = 1 + (e[7] - 1) * np.minimum(up, down)
    step = np.clip((days - s + 1) / 3, 0, 1)
    return days, dem, step

DEM = np.ones((P, D), dtype=np.float32)
FILL = np.ones((P, D), dtype=np.float32)
XLEAD = np.zeros((P, D), dtype=np.int16)
EVM = np.ones((3, S, D), dtype=np.float32)      # city x sku demand multipliers (for search weighting)
ev_rows = []
for e in EV:
    mi = [mol_names.index(m) for m in e[4] if m in mol_names]
    if not mi: continue
    ci = CITY_NAMES.index(e[1])
    idx = np.where((city_p == ci) & np.isin(mol_p, mi))[0]
    days, dem, step = ev_shape(e)
    DEM[np.ix_(idx, days)] *= dem[None, :].astype(np.float32)
    FILL[np.ix_(idx, days)] *= (1 - (1 - e[8]) * step)[None, :].astype(np.float32)
    XLEAD[np.ix_(idx, days)] += np.rint(e[9] * step).astype(np.int16)[None, :]
    sk = np.concatenate([mol_skus[m] for m in mi])
    EVM[np.ix_([ci], sk, days)] *= dem[None, None, :].astype(np.float32)
    ev_rows.append(dict(event_id=e[0], region=e[1], event_type=e[2], cause=e[3], molecules=";".join(e[4]),
                        start_date=e[5].isoformat(), end_date=e[6].isoformat(), demand_multiplier_peak=e[7],
                        supplier_fill_rate=e[8], extra_lead_days=e[9]))
pd.DataFrame(ev_rows).to_csv(f"{OUT}/shortage_events.csv", index=False)

# ------------------------------------------------------------------ 5. reporting behaviour (data gaps)
REP = np.ones((Ph, D), dtype=bool)
for p in range(Ph):
    m = maturity[p]; L = 4.0; ps = (1 - m) / (m * L); pe = 1 / L; st = False
    for d in range(D):
        st = (rng.random() >= pe) if st else (rng.random() < ps)
        REP[p, d] = not st
for p, g in zip(rng.choice(Ph, 4, replace=False), [4, 9, 16, 24]):        # pharmacies currently "silent"
    REP[p, D - g:] = False
for p in rng.choice(Ph, 3, replace=False):                                 # long mid-year outages
    s0 = int(rng.integers(60, 250)); REP[p, s0:s0 + int(rng.integers(14, 31))] = False

# ------------------------------------------------------------------ 6. simulation
base_p = rate0[sku_p] * size_f[pharm_p] * rng.lognormal(0, 0.3, P)
trend_p = rng.uniform(-0.10, 0.15, P)
LAM = (base_p[:, None] * SEAS[prof_p, city_p, :] * WD[None, :]
       * (1 + trend_p[:, None] * (np.arange(D) / D)[None, :])
       * np.where(chronic_p[:, None], MONTHFAC[None, :], 1.0) * DEM).astype(np.float32)

u = rng.random((P, D))
CODE = np.zeros((P, D), dtype=np.int8)       # 1 bulk purchase, 2 shrinkage, 3 entry zero, 4 entry x10
CODE[u < 0.0023] = 4; CODE[u < 0.0019] = 3; CODE[u < 0.0013] = 2; CODE[u < 0.0008] = 1
CODE = np.where(REP[pharm_p, :], CODE, 0).astype(np.int8)

cyc_p = cycle[pharm_p]; off_p = rng.integers(0, 3, P) % cyc_p
lead_p = lead_base[pharm_p]; Lm = lead_p + 0.5
ema = base_p.astype(float).copy()
need0 = cyc_p + Lm
S0 = np.maximum(4, np.ceil(ema * (need0 + 3) + 1.0 * np.sqrt(ema * (need0 + 3))))
stock = np.floor(S0 * rng.uniform(0.4, 1.0, P)).astype(np.int64)
on_order = np.zeros(P, dtype=np.int64)
incoming = np.zeros((P, D + 1), dtype=np.int64)
OPEN = np.zeros((P, D), np.int32); RECV = np.zeros((P, D), np.int32); SOLD = np.zeros((P, D), np.int32)
CLOSE_REC = np.zeros((P, D), np.int32); CLOSE_TRUE = np.zeros((P, D), np.int32); UNMET = np.zeros((P, D), np.int32)
allp = np.arange(P)
for d in range(D):
    rec = incoming[:, d]
    on_order -= rec
    OPEN[:, d] = stock
    avail = stock + rec
    lam = LAM[:, d] * rng.gamma(8.0, 1 / 8.0, P)
    dem = rng.poisson(lam)
    code = CODE[:, d].copy()
    bulk = code == 1
    dem = dem + np.where(bulk, np.ceil(lam * rng.uniform(6, 15, P)).astype(np.int64) + 5, 0)
    sold = np.minimum(dem, avail)
    after = avail - sold
    shr = (code == 2) & (after >= 5)
    after = after - np.where(shr, np.floor(after * rng.uniform(0.3, 0.9, P)).astype(np.int64), 0)
    code = np.where((code == 2) & ~shr, 0, code)
    close_rec = after.copy()
    z = (code == 3) & (after >= 3); close_rec[z] = 0
    code = np.where((code == 3) & ~z, 0, code)
    x = (code == 4) & (after >= 1); close_rec[x] = after[x] * 10
    code = np.where((code == 4) & ~x, 0, code)
    CODE[:, d] = code
    RECV[:, d] = rec; SOLD[:, d] = sold; UNMET[:, d] = dem - sold
    CLOSE_TRUE[:, d] = after; CLOSE_REC[:, d] = close_rec
    stock = after
    ema = 0.92 * ema + 0.08 * np.minimum(sold, 3 * ema + 3)
    # replenishment (s,S) policy with moving-average demand (lags during surges)
    need = cyc_p + Lm
    rop = np.maximum(1, np.ceil(ema * need + np.sqrt(ema * need)))
    sup = np.maximum(rop + 2, np.ceil(ema * (need + 3) + 1.0 * np.sqrt(ema * (need + 3))))
    pos = stock + on_order
    do = (((d + off_p) % cyc_p) == 0) & (pos <= rop)
    qty = np.where(do, sup - pos, 0)
    ship = np.where(qty > 0, np.rint(qty * FILL[:, d]), 0).astype(np.int64)
    lead = np.maximum(1, lead_p + rng.integers(0, 2, P) + XLEAD[:, d])
    arr = d + lead
    ok = (ship > 0) & (arr < D)
    np.add.at(incoming, (allp[ok], arr[ok]), ship[ok])
    on_order += ship

# ------------------------------------------------------------------ 7. daily table
rep_mask = REP[pharm_p, :]
p_idx, d_idx = np.nonzero(rep_mask)
order = np.lexsort((pharm_p[p_idx], d_idx))
p_idx, d_idx = p_idx[order], d_idx[order]
ANOM = np.array(["none", "bulk_purchase", "stock_shrinkage", "entry_error_zero", "entry_error_x10"])
daily = pd.DataFrame(dict(
    date=DSTR[d_idx], pharmacy_id=PH.pharmacy_id.to_numpy()[pharm_p[p_idx]], product_id=U.product_id.to_numpy()[sku_p[p_idx]],
    opening_stock=OPEN[p_idx, d_idx], units_received=RECV[p_idx, d_idx], units_sold=SOLD[p_idx, d_idx],
    closing_stock=CLOSE_REC[p_idx, d_idx], gt_unmet_demand=UNMET[p_idx, d_idx], gt_anomaly_type=ANOM[CODE[p_idx, d_idx]]))
daily.to_csv(f"{OUT}/daily_inventory_sales.csv", index=False)
print("daily rows:", len(daily), "| labelled anomalies:", int((CODE[p_idx, d_idx] > 0).sum()))

# ------------------------------------------------------------------ 8. inventory snapshot (as of END)
last_rep = np.array([np.where(REP[p])[0].max() if REP[p].any() else 0 for p in range(Ph)])
lr_p = last_rep[pharm_p]
age = (D - 1) - lr_p
status = np.where(age <= 2, "verified", np.where(age <= 7, "stale", "unverified"))
mrp = U.price_inr.to_numpy()[sku_p]
sell = np.round(mrp * (1 - disc[pharm_p]), 2)
exp_days = np.where(rng.random(P) < 0.10, rng.integers(5, 60, P), rng.integers(90, 720, P))
exp = np.array([(END + timedelta(days=int(x))).isoformat() for x in exp_days], dtype=object)
exp[rng.random(P) < 0.20] = ""
hrs = rng.integers(17, 23, P); mins = rng.integers(0, 60, P)
last_upd = [f"{DSTR[int(l)]} {h:02d}:{m:02d}:00" for l, h, m in zip(lr_p, hrs, mins)]
snap = pd.DataFrame(dict(pharmacy_id=PH.pharmacy_id.to_numpy()[pharm_p], product_id=U.product_id.to_numpy()[sku_p],
                         quantity=CLOSE_REC[allp, lr_p], mrp_inr=mrp, selling_price_inr=sell,
                         nearest_expiry_date=exp, last_updated=last_upd, verification_status=status))
snap.sort_values(["pharmacy_id", "product_id"]).to_csv(f"{OUT}/inventory_snapshot.csv", index=False)

# pharmacies table (+ simulation attributes prefixed gt_)
PH["gt_reporting_reliability"] = maturity.round(3)
PH[["pharmacy_id", "pharmacy_name", "owner_user_id", "city", "locality", "latitude", "longitude", "size_tier",
    "registered_date", "is_verified", "gt_reporting_reliability"]].to_csv(f"{OUT}/pharmacies.csv", index=False)

# ------------------------------------------------------------------ 9. searches
AV = np.zeros((3, S, D), dtype=np.int16)
for c in range(3):
    ix = np.where(city_p == c)[0]
    np.add.at(AV[c], sku_p[ix], (CLOSE_TRUE[ix] > 0).astype(np.int16))
pop_w = 1.5 ** (pop_sku - 1)
W = [(pop_w[:, None] * SEAS[prof_s][:, c, :] * EVM[c]).astype(np.float64) for c in range(3)]

day_w = (1 + 1.0 * np.arange(D) / D) * np.array([1.05, 1, 1, 1, 1, 1.1, 0.85])[dow]
day_w = day_w / day_w.sum()
s_day = rng.choice(D, N_SEARCHES, p=day_w)
s_city = rng.integers(0, 3, N_SEARCHES)
hour_p = np.array([1,1,1,1,1,2,3,5,8,10,10,8,6,6,7,8,9,11,12,11,8,5,3,2], float); hour_p /= hour_p.sum()
s_hour = rng.choice(24, N_SEARCHES, p=hour_p); s_min = rng.integers(0, 60, N_SEARCHES)

# eligible users per city sorted by registration day
city_users = {}
for c in range(3):
    ids = np.where(cu_city == c)[0]
    o = np.argsort(reg_day[ids]); city_users[c] = (ids[o], reg_day[ids][o])

FORMW = r"(tablet|tablets|capsule|capsules|syrup|suspension|drops|cream|gel|ointment|inhaler|respules|solution|spray|powder|lotion)"
PHON = [("ph","f"),("f","ph"),("ck","k"),("c","k"),("k","c"),("z","s"),("s","z"),("ee","i"),("oo","u"),("th","t"),("y","i"),("x","ks"),("ci","si"),("ou","o")]
VOW = "aeiou"
def make_typo(s):
    toks = s.split(" ")
    cand = [i for i, t in enumerate(toks) if t.isalpha() and len(t) >= 5]
    if not cand: return s, ""
    i = max(cand, key=lambda k: len(toks[k]) + rng.random()); w = toks[i].lower()
    kind = str(rng.choice(["deletion","transposition","duplication","vowel_swap","phonetic","insertion"], p=[.25,.2,.15,.15,.15,.10]))
    j = int(rng.integers(1, len(w) - 1)); nw = w
    if kind == "deletion": nw = w[:j] + w[j+1:]
    elif kind == "transposition": nw = w[:j] + w[j+1] + w[j] + w[j+2:]
    elif kind == "duplication": nw = w[:j] + w[j] + w[j:]
    elif kind == "vowel_swap":
        vs = [k for k, ch in enumerate(w) if ch in VOW]
        if vs:
            k = vs[int(rng.integers(0, len(vs)))]; nw = w[:k] + str(rng.choice([v for v in VOW if v != w[k]])) + w[k+1:]
    elif kind == "phonetic":
        for a, b in PHON:
            if a in w: nw = w.replace(a, b, 1); break
    elif kind == "insertion": nw = w[:j] + str(rng.choice(list("abcdefghijklmnopqrstuvwxyz"))) + w[j:]
    if nw == w: nw = w[:j] + w[j+1:]; kind = "deletion"
    toks[i] = nw
    return " ".join(toks), kind

def first_num_strength(comp):
    m = re.search(r"(\d+(?:\.\d+)?\s?(?:mg|mcg|g|ml|iu|%)(?:/\d*\s?ml)?)", comp, re.I)
    return m.group(1).replace(" ", "") if m else ""

U_brand = U.brand_name.to_numpy(); U_mol = U.molecule.to_numpy(); U_form = U.dosage_form.to_numpy(); U_comp = U.composition.to_numpy()
U_pid = U.product_id.to_numpy()
outside = raw[(~raw.is_discontinued) & (~raw.product_id.isin(U.product_id))].sample(4000, random_state=SEED)

srch = []
for n in range(N_SEARCHES):
    c, d = int(s_city[n]), int(s_day[n])
    ids, rd = city_users[c]; k = np.searchsorted(rd, d, side="right")
    uid = int(ids[rng.integers(0, max(k, 1))]) + 1
    if rng.random() < 0.06:                                      # catalogue product nobody stocks
        r = outside.iloc[int(rng.integers(0, len(outside)))]
        base_q = r.brand_name; kind = "brand_full"; pid = int(r.product_id); mol = r.primary_ingredient; avail_n = 0
    else:
        w = W[c][:, d]; s = int(np.searchsorted(np.cumsum(w), rng.random() * w.sum()))
        s = min(s, S - 1); b = U_brand[s]; mol = U_mol[s]; uq = rng.random()
        if uq < 0.20: kind, base_q = "brand_full", b
        elif uq < 0.38: kind, base_q = "brand_no_form", re.sub(r"\s+" + FORMW + r"$", "", b, flags=re.I)
        elif uq < 0.50: kind, base_q = "brand_first_word", b.split()[0]
        elif uq < 0.58: kind, base_q = "brand_compact", re.sub(r"\s+" + FORMW + r"$", "", b, flags=re.I).replace(" ", "")
        elif uq < 0.78: kind, base_q = "generic", mol
        elif uq < 0.92: kind, base_q = "generic_strength", (mol + " " + first_num_strength(U_comp[s])).strip()
        else: kind, base_q = "generic_form", mol + " " + U_form[s]
        if kind.startswith("brand"):
            pid = int(U_pid[s]); avail_n = int(AV[c, s, d])
        else:
            pid = -1; avail_n = int(AV[c][mol_skus[mol_names.index(mol)], d].sum())
    q, tk = (base_q, "")
    if kind != "brand_compact" and rng.random() < 0.35: q, tk = make_typo(base_q)
    cs = rng.random()
    q = q.lower() if cs < 0.7 else (q.title() if cs < 0.9 else q)
    ts = f"{DSTR[d]} {int(s_hour[n]):02d}:{int(s_min[n]):02d}:{int(rng.integers(0,60)):02d}"
    srch.append((n + 1, uid, ts, CITY_NAMES[c], q, kind, tk, pid if pid > 0 else "", mol, avail_n,
                 "available" if avail_n > 0 else "unavailable", d))
SR = pd.DataFrame(srch, columns=["search_id","user_id","search_timestamp","city","query_text","query_kind","gt_typo_type",
                                 "gt_intended_product_id","gt_intended_molecule","n_stock_listings_in_city","result_status","_d"])
SR.sort_values("search_timestamp").drop(columns="_d").to_csv(f"{OUT}/search_logs.csv", index=False)

# ------------------------------------------------------------------ 10. reservations
sku_of_pid = {int(p): i for i, p in enumerate(U_pid)}
pair_lookup = {}
for i in range(P): pair_lookup.setdefault((int(sku_p[i]), int(city_p[i])), []).append(i)
R = []
cand = SR[(SR.result_status == "available") & (SR.gt_intended_product_id != "")]
cand = cand[cand.gt_intended_product_id.map(lambda x: int(x) in sku_of_pid)]
cand = cand.sample(frac=0.20, random_state=SEED)
def hav(lat1, lon1, lat2, lon2):
    a = math.sin(math.radians(lat2 - lat1) / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))
for _, r in cand.iterrows():
    s = sku_of_pid[int(r.gt_intended_product_id)]; c = CITY_NAMES.index(r.city); d = int(r._d)
    prs = pair_lookup.get((s, c), [])
    if not prs: continue
    instock = [i for i in prs if CLOSE_TRUE[i, d] > 0]; nostock = [i for i in prs if CLOSE_TRUE[i, d] == 0]
    pick = instock if (instock and (rng.random() < 0.93 or not nostock)) else nostock
    i = pick[int(rng.integers(0, len(pick)))]
    qty = int(rng.choice([1, 2, 3, 4, 6], p=[.55, .25, .1, .07, .03])); ph = int(pharm_p[i]); have = int(CLOSE_TRUE[i, d])
    if have >= qty:
        pn = 0.25 * (1 - maturity[ph]) + 0.04
        st = rng.choice(["completed","accepted_not_collected","rejected_other","no_response_expired"],
                        p=[0.72 - pn + 0.04, 0.10, 0.04, pn + 0.14 - 0.04 + 0.0])
    else:
        st = rng.choice(["rejected_out_of_stock", "no_response_expired"], p=[0.82, 0.18])
    t0 = pd.Timestamp(r.search_timestamp) + pd.Timedelta(minutes=int(rng.integers(1, 11)))
    if st == "no_response_expired": resp = None; rm = ""
    else:
        rm = max(1, int(rng.lognormal(math.log(7 if size_f[ph] < 1.5 else 3), 0.7))); resp = t0 + pd.Timedelta(minutes=rm)
    comp = resp + pd.Timedelta(minutes=int(rng.integers(30, 360))) if st == "completed" else None
    uidx = int(r.user_id) - 1
    dist = round(hav(cu_lat[uidx], cu_lon[uidx], PH.latitude[ph], PH.longitude[ph]), 2)
    R.append((len(R) + 1, r.search_id, int(r.user_id), int(PH.pharmacy_id[ph]), int(U_pid[s]), qty, t0.strftime("%Y-%m-%d %H:%M:%S"), st,
              resp.strftime("%Y-%m-%d %H:%M:%S") if resp is not None else "", rm,
              comp.strftime("%Y-%m-%d %H:%M:%S") if comp is not None else "", dist))
RS = pd.DataFrame(R, columns=["reservation_id","search_id","user_id","pharmacy_id","product_id","quantity","requested_at","status",
                              "responded_at","response_minutes","completed_at","distance_km"])
RS.to_csv(f"{OUT}/reservations.csv", index=False)

# ------------------------------------------------------------------ 11. region x molecule x week table
dd = pd.DataFrame(dict(d=d_idx, p=p_idx, region=city_p[p_idx], pharm=pharm_p[p_idx], mol=mol_p[p_idx],
                       sold=SOLD[p_idx, d_idx], close=CLOSE_REC[p_idx, d_idx]))
dd["week"] = dd.d // 7; dd["so"] = (dd.close == 0).astype(int)
pp = dd.groupby(["region", "mol", "week", "p", "pharm"]).agg(days=("d", "count"), so_days=("so", "sum"), sold=("sold", "sum"), close=("close", "sum")).reset_index()
pp = pp[pp.days >= 3]; pp["short"] = (pp.so_days >= 2).astype(int)
rw = pp.groupby(["region", "mol", "week"]).agg(n_pharmacies_reporting=("pharm", "nunique"), n_skus_tracked=("p", "nunique"),
                                              units_sold=("sold", "sum"), sku_stockout_share=("short", "mean"),
                                              stock_sum=("close", "sum")).reset_index()
rw = rw[rw.n_pharmacies_reporting >= 3].copy()
rw["avg_days_of_cover"] = (rw.stock_sum / rw.units_sold.clip(lower=1)).round(2)
rw["sku_stockout_share"] = rw.sku_stockout_share.round(3)
rw = rw.sort_values(["region", "mol", "week"])
rw["sold_per_pharmacy"] = rw.units_sold / rw.n_pharmacies_reporting
prior = rw.groupby(["region", "mol"]).sold_per_pharmacy.transform(lambda x: x.shift(1).rolling(4, min_periods=3).mean())
rw["demand_ratio_vs_prior4w"] = (rw.sold_per_pharmacy / prior).round(3)
rw["shortage_observed"] = (rw.sku_stockout_share >= 0.20).astype(int)
SR["region"] = SR.city.map(CITY_NAMES.index); SR["mol"] = SR.gt_intended_molecule.map(lambda m: mol_names.index(m) if m in mol_names else -1)
SR["week"] = SR._d // 7; SR["unav"] = (SR.result_status == "unavailable").astype(int)
sa = SR[SR.mol >= 0].groupby(["region", "mol", "week"]).agg(searches=("search_id", "count"), unavailable_search_share=("unav", "mean")).reset_index()
rw = rw.merge(sa, on=["region", "mol", "week"], how="left")
rw["searches"] = rw.searches.fillna(0).astype(int); rw["unavailable_search_share"] = rw.unavailable_search_share.round(3)
act = set()
for e in EV:
    ci = CITY_NAMES.index(e[1])
    for m in e[4]:
        if m in mol_names:
            for w in range(((e[5] - START).days) // 7, ((e[6] - START).days) // 7 + 1): act.add((ci, mol_names.index(m), w))
rw["gt_event_active"] = [int((r, m, w) in act) for r, m, w in zip(rw.region, rw.mol, rw.week)]
lab = {(r, m, w): s for r, m, w, s in zip(rw.region, rw.mol, rw.week, rw.shortage_observed)}
nxt = []
for r, m, w in zip(rw.region, rw.mol, rw.week):
    v = [lab[(r, m, w + k)] for k in (1, 2) if (r, m, w + k) in lab]
    nxt.append(max(v) if v else np.nan)
rw["shortage_next_2w"] = nxt
rw["week_start"] = [DSTR[w * 7] for w in rw.week]
rw["region"] = rw.region.map(lambda i: CITY_NAMES[i]); rw["molecule"] = rw.mol.map(lambda i: mol_names[i])
rw["category"] = rw.molecule.map(lambda m: PROFILES[SPEC_PROF[m]]["cat"])
cols = ["week_start","region","molecule","category","n_pharmacies_reporting","n_skus_tracked","units_sold","demand_ratio_vs_prior4w","avg_days_of_cover",
        "sku_stockout_share","searches","unavailable_search_share","shortage_observed","shortage_next_2w","gt_event_active"]
rw[cols].to_csv(f"{OUT}/region_weekly_molecule.csv", index=False)

# ------------------------------------------------------------------ summary
print("\n===== SUMMARY =====")
print("catalogue rows:", len(cat_out), "| universe SKUs:", S)
print("pharmacies:", Ph, "| pairs:", P, "| daily rows:", len(daily))
print("anomaly rows:\n", daily.gt_anomaly_type.value_counts().to_string())
print("stockout row share (recorded close=0):", round((daily.closing_stock == 0).mean(), 4))
print("verification_status:\n", snap.verification_status.value_counts().to_string())
print("searches:", len(SR), "| unavailable share:", round((SR.result_status == "unavailable").mean(), 3),
      "| typo share:", round((SR.gt_typo_type != "").mean(), 3))
print("reservations:", len(RS), "\n", RS.status.value_counts().to_string())
print("region-week rows:", len(rw), "| shortage_observed prevalence:", round(rw.shortage_observed.mean(), 4),
      "| event_active prevalence:", round(rw.gt_event_active.mean(), 4))
print("observed shortage within event weeks:", round(rw[rw.gt_event_active == 1].shortage_observed.mean(), 3),
      "| outside:", round(rw[rw.gt_event_active == 0].shortage_observed.mean(), 4))
print("shortage_next_2w prevalence:", round(rw.shortage_next_2w.mean(), 4))
