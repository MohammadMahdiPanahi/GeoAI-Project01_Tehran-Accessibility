#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compare_layers_final.py
-----------------------
مقایسهٔ نظیر به نظیر (District به District) خروجی QGIS با خروجی پایتون برای ۸ لایه.

فقط کافی است فایل را اجرا کنید (Run Python File). مسیر ۸ لایه داخل LAYERS نوشته شده است.

شاخص‌هایی که برای هر متغیر حساب می‌شود
  MAE, RMSE, R2, Cosine_Similarity, Pearson_r, Lin_CCC, NRMSE_pct, MAPE_pct, WAPE_pct, Bias
شاخص‌های هر لایه (برای جدول مقاله)
  Accuracy (%) = 100 - MAPE ، Mean R2 ، Lin CCC ، NRMSE (%) ، MAPE (%)  (میانگین روی ۷ متغیر اصلی)
  و ردیف Overall Mean (میانگین روی لایه‌ها).

خروجی‌ها (کنار همین فایل ذخیره می‌شوند)
  comparison_results.xlsx  (شیت‌ها: Paper_Table, All_Metrics, و برای هر لایه metrics و pairs)
  paper_table.csv

نیازمندی‌ها: pandas, numpy, openpyxl   (pip install pandas numpy openpyxl)
"""
import argparse
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()

# ----------------------------------------------------------------------------
# لایه‌ها (QGIS = مرجع، Python = آزمون)
# ----------------------------------------------------------------------------
LAYERS = [
    dict(name="University",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\New folder\university_accessibility (1) (2).csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\University_accessibility\University_accessibility_with_python.csv"),
    dict(name="School",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\New folder\school_accessibility (1) (1).csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\school_accessibility\school_accessibility_with_python.csv"),
    dict(name="Fire station",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\New folder\Fire-Station\fire_accessibility.csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\Fire_station_accessibility\Fire_station_accessibility_with_python.csv"),
    dict(name="Hospital",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\hospital_accessibility.csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\hospital_accessibility\hospital_accessibility_with_python.csv"),
    dict(name="Pharmacy",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_pharmacy\pharmacy_accessibility.csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\pharmacy_accessibility\pharmacy_accessibility_with_python.csv"),
    dict(name="Metro",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\New folder\METRO\Metro_Analaysed.csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\Metro_accessibility\Metro_accessibility_with_python.csv"),
    dict(name="Police",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\New folder\POLICE\Police_Analaysed.csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\Police_accessibility\Police_accessibility_with_python.csv"),
    dict(name="Park",
         qgis=r"C:\Users\Hp\Desktop\project1\task4_hospital\New folder\Park\park_accessibility.csv",
         python=r"C:\Users\Hp\Desktop\project1\Task5_Python_Reproduction\outputs\Park_accessibility\Park_accessibility_with_python.csv",
         qgis_cols={"area": "Area_km2", "network": "network_park_min"}),
]

# متغیرهای اصلی که در Accuracy / Mean R2 / ... می‌آیند
CORE_VARS = ["area", "count", "density", "per10k", "buffer_cov", "nearest", "network"]
# متغیر تکمیلی (گزارش می‌شود ولی در میانگین‌ها نیست)
EXTRA_VARS = ["covered_km2"]

# اگر تشخیص خودکار نام ستون‌ها برای همهٔ لایه‌ها اشتباه بود، اینجا دستی بنویسید.
# برای یک لایهٔ خاص، داخل dict همان لایه qgis_cols={...} و python_cols={...} بگذارید.
OVERRIDE_QGIS = {}
OVERRIDE_PYTHON = {}


class LayerError(Exception):
    """خطای مربوط به یک لایه؛ بقیهٔ لایه‌ها اجرا می‌شوند."""


# ----------------------------------------------------------------------------
# ابزارهای کمکی
# ----------------------------------------------------------------------------
_FA = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _coerce_numeric(df):
    """ستون‌های متنی که در واقع عدد هستند (مثل 12,5) به عدد تبدیل می‌شوند."""
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            t = (df[c].astype(str).str.translate(_FA).str.strip()
                 .str.replace(" ", "", regex=False))
            t = t.where(~t.str.match(r"^-?\d+,\d+$"), t.str.replace(",", ".", regex=False))
            num = pd.to_numeric(t, errors="coerce")
            if num.notna().sum() == df[c].notna().sum() and num.notna().any():
                df[c] = num
    return df


def read_table(path):
    path = Path(path)
    if not path.exists():
        raise LayerError(f"File not found: {path}")
    if path.suffix.lower() in (".xlsx", ".xls", ".xlsm"):
        return _coerce_numeric(pd.read_excel(path))
    for enc in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            return _coerce_numeric(pd.read_csv(path, encoding=enc))
        except UnicodeDecodeError:
            continue
    raise LayerError(f"Cannot decode {path}")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def first_int(value):
    """اولین عدد داخل یک رشته (با پشتیبانی از ارقام فارسی/عربی)."""
    m = re.search(r"\d+", str(value).translate(_FA))
    return int(m.group()) if m else None


def find_col(df, include, exclude=(), must_numeric=True, prefer=None):
    cands = []
    for c in df.columns:
        n = norm(c)
        if any(x in n for x in include) and not any(x in n for x in exclude):
            if must_numeric and not pd.api.types.is_numeric_dtype(df[c]):
                continue
            cands.append(c)
    if not cands:
        return None
    if len(cands) > 1 and prefer:
        better = [c for c in cands if prefer(norm(c))]
        if better:
            cands = better
    return cands[-1] if len(cands) > 1 else cands[0]


def detect_columns(df, override=None, label=""):
    cols = {}
    cols["area"] = find_col(
        df, ["area"],
        exclude=["cover", "buffer", "pct", "percent", "ratio", "share"],
        prefer=lambda n: "km" in n)
    cols["count"] = find_col(df, ["count"])
    if cols["count"] is None:
        cols["count"] = find_col(
            df, ["num", "number", "station", "stop", "total"],
            exclude=["density", "per10000", "per10k", "nearest", "network", "cover",
                     "buffer", "area", "pop", "dist"])
    cols["density"] = find_col(df, ["density"])
    cols["population"] = find_col(df, ["population"])
    cols["per10k"] = find_col(df, ["per10000", "per10k"])
    cols["covered_km2"] = find_col(df, ["covered"], exclude=["buffer"])
    cols["buffer_cov"] = find_col(df, ["buffer", "coverage", "coverege"], exclude=["covered"])
    cols["nearest"] = find_col(df, ["nearest"])
    cols["network"] = find_col(df, ["network"], exclude=["raw", "snap"],
                               prefer=lambda n: n.endswith("m"))
    if cols["network"] is None:  # اگر فقط ستون raw وجود داشت
        cols["network"] = find_col(df, ["network"], exclude=["snap"])
    if override:
        cols.update(override)
    print(f"  [{label}] column mapping:")
    for k in CORE_VARS + EXTRA_VARS + ["population"]:
        print(f"      {k:12s} -> {cols.get(k)}")
    return cols


def candidate_keys(df):
    """ستون‌های متنی که در همهٔ سطرها عدد منطقه دارند و یکتا هستند."""
    out = {}
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]):
            continue
        ids = df[c].map(first_int)
        if ids.notna().all() and ids.is_unique:
            out[c] = ids.astype(int)
    return out


def pick_key(df_q, cols_q, df_p, cols_p):
    """
    بهترین کلید تطبیق (شمارهٔ منطقه) را برای هر جدول انتخاب می‌کند: جفت کلیدی که
    ستون‌های لنگر (مساحت، تعداد، جمعیت) را بهتر منطبق کند. مقایسه نسبت به میانه است،
    پس اگر مساحت یکی m² و دیگری km² باشد هم کار می‌کند.
    """
    kq, kp = candidate_keys(df_q), candidate_keys(df_p)
    if not kq or not kp:
        raise LayerError("No district-ID column found (need a text column containing "
                         "the district number, e.g. name:en).")
    anchors = [a for a in ("area", "count", "population")
               if cols_q.get(a) and cols_p.get(a)]
    if not anchors:
        raise LayerError("No common anchor column (area / count / population) found in both tables.")

    def rel(x):
        x = pd.Series(x, dtype=float)
        med = x.median()
        return x / med if med else x

    best = None
    for nq, sq in kq.items():
        for npy, sp in kp.items():
            errs, ok = [], True
            for a in anchors:
                x = pd.Series(rel(df_q[cols_q[a]].values).values, index=sq.values)
                y = pd.Series(rel(df_p[cols_p[a]].values).values, index=sp.values)
                common = x.index.intersection(y.index)
                if len(common) < max(3, 0.8 * min(len(x), len(y))):
                    ok = False
                    break
                den = x[common].abs().replace(0, np.nan)
                errs.append(float((abs(x[common] - y[common]) / den).mean()))
            if ok:
                err = float(np.nanmean(errs))
                if best is None or err < best[0]:
                    best = (err, nq, npy, sq, sp)
    if best is None:
        raise LayerError("Could not match districts between the two tables.")
    err, nq, npy, sq, sp = best
    print(f"  anchors used: {anchors}")
    print(f"  key columns: QGIS='{nq}'  Python='{npy}'  (mean relative diff = {err:.4%})")
    if err > 0.05:
        print("  !! WARNING: anchor columns do not agree; matching may be wrong.")
    if "name:en" in df_p.columns and npy != "name:en":
        print(f"  NOTE: Python 'name:en' does not match its rows; matched using '{npy}' instead.")
    if "name:en" in df_q.columns and nq != "name:en":
        print(f"  NOTE: QGIS 'name:en' does not match its rows; matched using '{nq}' instead.")
    return sq, sp


def metrics(ref, test):
    ref = np.asarray(ref, float)
    test = np.asarray(test, float)
    ok = ~(np.isnan(ref) | np.isnan(test))
    ref, test = ref[ok], test[ok]
    e = test - ref
    rmse = float(np.sqrt(np.mean(e ** 2)))
    mae = float(np.mean(np.abs(e)))
    sst = float(np.sum((ref - ref.mean()) ** 2))
    r2 = float(1 - np.sum(e ** 2) / sst) if sst > 0 else np.nan
    pearson = float(np.corrcoef(ref, test)[0, 1]) if ref.std() > 0 and test.std() > 0 else np.nan
    denom = np.linalg.norm(ref) * np.linalg.norm(test)
    cosine = float(ref @ test / denom) if denom > 0 else np.nan
    # Lin's concordance correlation coefficient
    d = ref.var() + test.var() + (ref.mean() - test.mean()) ** 2
    ccc = float(2 * np.mean((ref - ref.mean()) * (test - test.mean())) / d) if d > 0 else np.nan
    rng = ref.max() - ref.min()
    nrmse = float(rmse / rng * 100) if rng > 0 else np.nan
    pos = ref != 0  # MAPE فقط روی سطرهایی که مقدار مرجع صفر نیست
    mape = float(np.mean(np.abs(e[pos]) / np.abs(ref[pos])) * 100) if pos.any() else np.nan
    wape = float(np.sum(np.abs(e)) / np.sum(np.abs(ref)) * 100) if np.sum(np.abs(ref)) > 0 else np.nan
    return dict(n=int(len(ref)), MAE=mae, RMSE=rmse, R2=r2, Cosine_Similarity=cosine,
                Pearson_r=pearson, Lin_CCC=ccc, NRMSE_pct=nrmse, MAPE_pct=mape,
                Accuracy_pct=100 - mape, WAPE_pct=wape, Accuracy_WAPE_pct=100 - wape,
                Bias=float(e.mean()))


METRIC_ORDER = ["n", "MAE", "RMSE", "R2", "Cosine_Similarity", "Pearson_r", "Lin_CCC",
                "NRMSE_pct", "MAPE_pct", "Accuracy_pct", "WAPE_pct", "Accuracy_WAPE_pct",
                "Bias", "in_overall"]


# ----------------------------------------------------------------------------
# مقایسهٔ یک لایه
# ----------------------------------------------------------------------------
def compare_layer(name, qgis_path, python_path, exclude_districts=None,
                  qgis_cols=None, python_cols=None):
    print(f"\n=== {name} ===")
    dq, dp = read_table(qgis_path), read_table(python_path)
    cq = detect_columns(dq, {**OVERRIDE_QGIS, **(qgis_cols or {})}, "QGIS")
    cp = detect_columns(dp, {**OVERRIDE_PYTHON, **(python_cols or {})}, "Python")
    for label, d, c in (("QGIS", dq, cq), ("Python", dp, cp)):
        if c.get("area") is None and c.get("count") is None:
            raise LayerError(
                f"Neither area nor count column found in the {label} table.\n"
                f"  Columns: {list(d.columns)}\n"
                f"  Fix: add to this layer in LAYERS, e.g.  "
                f"{'qgis_cols' if label == 'QGIS' else 'python_cols'}={{\"area\": \"<column name>\"}}")

    sq, sp = pick_key(dq, cq, dp, cp)
    q = dq.copy(); q["district_id"] = sq.values; q = q.set_index("district_id")
    p = dp.copy(); p["district_id"] = sp.values; p = p.set_index("district_id")
    ids = sorted(q.index.intersection(p.index))
    miss_q = sorted(set(q.index) - set(ids)); miss_p = sorted(set(p.index) - set(ids))
    if miss_q or miss_p:
        print(f"  !! unmatched districts  QGIS-only: {miss_q}  Python-only: {miss_p}")
    q, p = q.loc[ids], p.loc[ids]
    print(f"  matched districts: {len(ids)}")

    pairs = {}
    for v in CORE_VARS + EXTRA_VARS:
        qc, pc = cq.get(v), cp.get(v)
        qv = q[qc] if qc else None
        pv = p[pc] if pc else None
        if qv is None and v == "density" and cq.get("count") and cq.get("area"):
            qv = q[cq["count"]] / q[cq["area"]]
        if qv is None and v == "per10k" and cq.get("count") and cq.get("population"):
            qv = q[cq["count"]] / q[cq["population"]] * 1e4
        if qv is None or pv is None:
            print(f"  skip '{v}' (column missing in one table)")
            continue
        qv, pv = qv.astype(float), pv.astype(float)
        if v in ("area", "covered_km2"):  # یکسان‌سازی واحد (m² در برابر km²)
            with np.errstate(divide="ignore", invalid="ignore"):
                ratio = float(np.nanmedian(pv.values / qv.values))
            if 5e5 < ratio < 2e6:
                print(f"  NOTE: '{v}' Python column looks like m² (ratio~{ratio:.3g}); converted to km².")
                pv = pv / 1e6
            elif 5e-7 < ratio < 2e-6:
                print(f"  NOTE: '{v}' QGIS column looks like m² (ratio~{ratio:.3g}); converted to km².")
                qv = qv / 1e6
        pairs[v] = (qv, pv)
    if not pairs:
        raise LayerError("No comparable variables found.")

    keep = pd.Index(ids)
    if exclude_districts:
        keep = keep.difference(exclude_districts)
        print(f"  excluding districts: {sorted(exclude_districts)}")

    rows = []
    detail = pd.DataFrame(index=pd.Index(ids, name="district_id"))
    for v, (qv, pv) in pairs.items():
        m = metrics(qv.loc[keep], pv.loc[keep])
        m["variable"] = v
        m["in_overall"] = v in CORE_VARS
        rows.append(m)
        detail[f"{v}_QGIS"] = qv
        detail[f"{v}_Python"] = pv
        detail[f"{v}_error"] = pv - qv
    res = pd.DataFrame(rows).set_index("variable")[METRIC_ORDER]
    core = res[res["in_overall"]]

    show = res[["MAE", "RMSE", "R2", "Cosine_Similarity", "Pearson_r", "Lin_CCC",
                "NRMSE_pct", "MAPE_pct"]]
    print(show.round(4).to_string())

    agg = dict(
        Layer=name,
        **{"Accuracy (%)": float(core["Accuracy_pct"].mean()),
           "Mean R²": float(core["R2"].mean()),
           "Lin CCC": float(core["Lin_CCC"].mean()),
           "NRMSE (%)": float(core["NRMSE_pct"].mean()),
           "MAPE (%)": float(core["MAPE_pct"].mean()),
           "Accuracy WAPE-based (%)": float(core["Accuracy_WAPE_pct"].mean()),
           "Matched districts": len(ids),
           "Variables used": len(core)})
    print(f"  >>> {name}: Accuracy={agg['Accuracy (%)']:.2f}%  MeanR2={agg['Mean R²']:.4f}  "
          f"LinCCC={agg['Lin CCC']:.4f}  NRMSE={agg['NRMSE (%)']:.3f}%  MAPE={agg['MAPE (%)']:.3f}%  "
          f"({len(core)} variables)")
    return dict(name=name, metrics=res, detail=detail, agg=agg)


# ----------------------------------------------------------------------------
# ذخیرهٔ خروجی
# ----------------------------------------------------------------------------
def save_outputs(results, paper, all_metrics, out_path):
    paper.to_csv(out_path.with_name("paper_table.csv"), index=False, encoding="utf-8-sig")
    all_metrics.to_csv(out_path.with_name("all_metrics.csv"), index=False, encoding="utf-8-sig")
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        print("openpyxl is not installed -> only CSV files were saved "
              "(pip install openpyxl to get the Excel file).")
        return
    target = out_path
    for attempt in range(2):
        try:
            with pd.ExcelWriter(target, engine="openpyxl") as xw:
                paper.round(4).to_excel(xw, sheet_name="Paper_Table", index=False)
                all_metrics.round(6).to_excel(xw, sheet_name="All_Metrics", index=False)
                for r in results:
                    sheet = re.sub(r"[^\w ]", "", r["name"])[:20]
                    r["metrics"].round(6).to_excel(xw, sheet_name=f"{sheet}_metrics")
                    r["detail"].round(6).to_excel(xw, sheet_name=f"{sheet}_pairs")
            print(f"Saved: {target}")
            return
        except PermissionError:
            stamp = datetime.now().strftime("%H%M%S")
            target = out_path.with_name(f"{out_path.stem}_{stamp}{out_path.suffix}")
            print(f"Excel file is open/locked; trying {target.name}")
    print("Could not write the Excel file; the CSV files were saved.")


# ----------------------------------------------------------------------------
# اجرا
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Compare QGIS vs Python accessibility tables district by district.")
    ap.add_argument("--name", default="Layer")
    ap.add_argument("--qgis")
    ap.add_argument("--python")
    ap.add_argument("--exclude", nargs="*", type=int, default=None,
                    help="district numbers to exclude from the metrics (outliers)")
    ap.add_argument("--out", default=str(HERE / "comparison_results.xlsx"))
    args, _ = ap.parse_known_args()

    if args.qgis and args.python:
        jobs = [dict(name=args.name, qgis=args.qgis, python=args.python, exclude=args.exclude)]
    else:
        layers = [LAYERS] if isinstance(LAYERS, dict) else list(LAYERS)
        for j in layers:
            if not (isinstance(j, dict) and {"name", "qgis", "python"} <= set(j)):
                sys.exit("Each LAYERS item must be a dict with name, qgis, python keys; got: " + repr(j))
        jobs = layers

    results, failed = [], []
    for j in jobs:
        try:
            results.append(compare_layer(j["name"], j["qgis"], j["python"], j.get("exclude"),
                                         j.get("qgis_cols"), j.get("python_cols")))
        except LayerError as err:
            print(f"\n!!! Layer '{j['name']}' FAILED: {err}")
            failed.append(j["name"])
        except Exception as err:  # هر خطای پیش‌بینی‌نشده فقط همان لایه را حذف می‌کند
            print(f"\n!!! Layer '{j['name']}' FAILED with an unexpected error: {err!r}")
            traceback.print_exc()
            failed.append(j["name"])
    if not results:
        sys.exit("No layer could be processed.")

    # ---- جدول مقاله ----
    paper = pd.DataFrame([r["agg"] for r in results])
    num_cols = [c for c in paper.columns if c not in ("Layer",)]
    overall = {"Layer": "Overall Mean"}
    for c in num_cols:
        overall[c] = float(paper[c].mean()) if c not in ("Matched districts", "Variables used") \
            else float(paper[c].sum()) if c == "Matched districts" else float(paper[c].mean())
    paper = pd.concat([paper, pd.DataFrame([overall])], ignore_index=True)

    # ---- همهٔ شاخص‌ها به تفکیک لایه و متغیر ----
    all_metrics = pd.concat(
        [r["metrics"].reset_index().assign(Layer=r["name"]) for r in results], ignore_index=True)
    all_metrics = all_metrics[["Layer", "variable"] + METRIC_ORDER]

    print("\n" + "=" * 78)
    print("PAPER TABLE (mean over the 7 core variables per layer; Overall Mean over layers)")
    print("=" * 78)
    show = paper[["Layer", "Accuracy (%)", "Mean R²", "Lin CCC", "NRMSE (%)", "MAPE (%)",
                  "Accuracy WAPE-based (%)"]]
    print(show.round(4).to_string(index=False))
    if failed:
        print(f"\n!!! Failed layers (NOT in the table): {failed}")
    print(f"\nLayers processed: {len(results)} / {len(jobs)}")

    save_outputs(results, paper, all_metrics, Path(args.out))


if __name__ == "__main__":
    main()
