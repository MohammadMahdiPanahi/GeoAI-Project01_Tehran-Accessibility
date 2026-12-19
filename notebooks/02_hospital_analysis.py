
import re
import math
import warnings
from pathlib import Path
from collections import defaultdict

import tkinter as tk
from tkinter import filedialog, messagebox

import geopandas as gpd
import pandas as pd
import networkx as nx

from shapely.geometry import LineString
from shapely.ops import unary_union, nearest_points

warnings.filterwarnings("ignore")

# ============================================================
# 1. PATHS
# ============================================================

PROJECT = Path(
    r"C:\Users\Hp\Desktop\project1"
)

TASK5 = PROJECT / "Task5_Python_Reproduction"
TASK4 = PROJECT / "task4_hospital"

OUTPUT = TASK5 / "outputs" / "hospital_accessibility"
OUTPUT.mkdir(parents=True, exist_ok=True)

CRS_METRIC = "EPSG:32639"
BUFFER_M = 500

SEARCH_ROOTS = [
    TASK5,
    TASK4,
    PROJECT,
]

# ============================================================
# 2. FILE SELECTION
# ============================================================

def find_file(names):
    for name in names:
        for root in SEARCH_ROOTS:
            if not root.exists():
                continue

            for path in root.rglob("*"):
                if (
                    path.is_file()
                    and path.name.casefold() == name.casefold()
                ):
                    return path

    return None


def choose_vector(title, initial_dir):
    path = filedialog.askopenfilename(
        title=title,
        initialdir=str(
            initial_dir if initial_dir.exists() else PROJECT
        ),
        filetypes=[
            ("GIS files", "*.geojson *.json *.gpkg *.shp"),
            ("All files", "*.*"),
        ],
    )

    return Path(path) if path else None


def read_vector(path):
    gdf = gpd.read_file(path)

    if gdf.empty:
        raise ValueError(f"فایل خالی است:\n{path}")

    if gdf.crs is None:
        raise ValueError(
            f"سیستم مختصات فایل مشخص نیست:\n{path}\n"
            "ابتدا CRS صحیح را در QGIS تعریف کن."
        )

    gdf = gdf.to_crs(CRS_METRIC)

    gdf = gdf[
        gdf.geometry.notna()
        & ~gdf.geometry.is_empty
    ].copy()

    return gdf.reset_index(drop=True)


# ============================================================
# 3. FIELD AND DISTRICT MATCHING
# ============================================================

def norm(value):
    return re.sub(
        r"[\W_]+",
        "",
        str(value).casefold(),
    )


def find_column(columns, candidates):
    lookup = {
        norm(column): column
        for column in columns
    }

    for candidate in candidates:
        key = norm(candidate)

        if key in lookup:
            return lookup[key]

    return None


def district_key(value):
    """
    District 1 / منطقه 1 / عدد 1 -> کلید '1'
    در غیر این صورت از متن نرمال‌شده استفاده می‌کند.
    """
    if pd.isna(value):
        return None

    match = re.search(r"\d+", str(value))

    if match:
        return str(int(match.group()))

    return norm(value)


def read_population_table(path):
    suffix = path.suffix.casefold()

    if suffix in (".xlsx", ".xls"):
        table = pd.read_excel(path)
    else:
        table = pd.read_csv(
            path,
            encoding="utf-8-sig",
            sep=None,
            engine="python",
        )

    if table.empty:
        raise ValueError("جدول جمعیت خالی است.")

    population_col = find_column(
        table.columns,
        [
            "population",
            "total_population",
            "population_total",
            "pop_total",
            "جمعیت",
            "جمعيت",
        ],
    )

    district_col = find_column(
        table.columns,
        [
            "name:en",
            "district_name",
            "district_name_en",
            "zone_name",
            "region_name",
            "district",
            "region",
            "zone",
            "district_id",
            "id",
        ],
    )

    if population_col is None:
        raise ValueError(
            "ستون جمعیت پیدا نشد.\n"
            f"ستون‌های فایل: {list(table.columns)}"
        )

    if district_col is None:
        raise ValueError(
            "ستون نام یا شناسه منطقه پیدا نشد.\n"
            f"ستون‌های فایل: {list(table.columns)}"
        )

    table["_district_key"] = table[district_col].map(
        district_key
    )

    table["_population_value"] = pd.to_numeric(
        table[population_col],
        errors="coerce",
    )

    table = table.dropna(
        subset=["_district_key"]
    ).copy()

    if table["_district_key"].duplicated().any():
        duplicates = table.loc[
            table["_district_key"].duplicated(keep=False),
            district_col,
        ].tolist()

        raise ValueError(
            "در جدول جمعیت، یک منطقه بیش از یک بار تکرار شده است:\n"
            + str(duplicates)
        )

    return table, district_col, population_col


def attach_population(districts, population_table):
    """
    جمعیت را براساس شماره/نام منطقه متصل می‌کند؛
    نه براساس ترتیب سطرهای دو فایل.
    """

    district_name_col = find_column(
        districts.columns,
        [
            "name:en",
            "district_name",
            "district_name_en",
            "zone_name",
            "region_name",
            "district",
            "name",
        ],
    )

    district_id_col = find_column(
        districts.columns,
        [
            "district_id",
            "zone_id",
            "region_id",
            "district_no",
            "id",
        ],
    )

    if district_name_col is not None:
        key_col = district_name_col
    elif district_id_col is not None:
        key_col = district_id_col
    else:
        raise ValueError(
            "در لایه مناطق، فیلد نام یا شناسه پیدا نشد.\n"
            f"فیلدهای موجود: {list(districts.columns)}"
        )

    districts = districts.copy()

    districts["_district_key"] = districts[
        key_col
    ].map(district_key)

    pop_lookup = dict(
        zip(
            population_table["_district_key"],
            population_table["_population_value"],
        )
    )

    districts["population"] = districts[
        "_district_key"
    ].map(pop_lookup)

    missing = districts.loc[
        districts["population"].isna(),
        key_col,
    ].tolist()

    if missing:
        raise ValueError(
            "برای بعضی مناطق جمعیت پیدا نشد.\n"
            f"فیلد تطبیق لایه مناطق: {key_col}\n"
            f"مناطق بدون جمعیت: {missing}\n"
            "نام یا شناسه مناطق را در دو فایل یکسان کن."
        )

    return districts, key_col, district_name_col


# ============================================================
# 4. hospital COUNT
# ============================================================

def count_hospitals(districts, hospitals):
    polygon_layer = districts[
        ["geometry"]
    ].copy()

    polygon_layer["_district_row"] = range(
        len(polygon_layer)
    )

    hospital_points = hospitals[
        ["geometry"]
    ].copy()

    non_points = ~hospital_points.geom_type.isin(
        ["Point", "MultiPoint"]
    )

    if non_points.any():
        hospital_points.loc[
            non_points, "geometry"
        ] = hospital_points.loc[
            non_points
        ].geometry.representative_point()

    joined = gpd.sjoin(
        hospital_points,
        polygon_layer[
            ["_district_row", "geometry"]
        ],
        how="left",
        predicate="within",
    )

    counts = joined.groupby(
        "_district_row"
    ).size()

    return [
        int(counts.get(i, 0))
        for i in range(len(districts))
    ]


# ============================================================
# 5. BUFFER COVERAGE
# ============================================================

def calculate_buffer_coverage(districts, hospitals):
    """
    covered_area_km2:
    مساحت اجتماع بافرهای 800 متری مدارس،
    پس از محدودکردن به مرز هر منطقه.

    بافرهای هم‌پوشان دوباره شمرده نمی‌شوند.
    """

    buffers = hospitals.geometry.buffer(BUFFER_M)

    buffer_union = unary_union(
        list(buffers)
    )

    district_areas = (
        districts.geometry.area / 1_000_000
    )

    covered_areas = []
    coverage_percentages = []

    for polygon, area_km2 in zip(
        districts.geometry,
        district_areas,
    ):
        covered_km2 = (
            polygon.intersection(buffer_union).area
            / 1_000_000
        )

        covered_areas.append(
            round(float(covered_km2), 6)
        )

        if area_km2 > 0:
            pct = covered_km2 / area_km2 * 100
        else:
            pct = None

        coverage_percentages.append(
            round(float(pct), 2)
            if pct is not None
            else None
        )

    return covered_areas, coverage_percentages


# ============================================================
# 6. STRAIGHT-LINE DISTANCE
# ============================================================

def calculate_direct_distance(districts, hospitals):
    centroids = districts.geometry.centroid

    values = []

    for centroid in centroids:
        distances = hospitals.geometry.distance(
            centroid
        )

        values.append(
            round(float(distances.min()), 1)
        )

    return values


# ============================================================
# 7. ROAD NETWORK
# ============================================================

def iter_lines(geom):
    if geom is None or geom.is_empty:
        return

    if geom.geom_type == "LineString":
        yield geom

    elif geom.geom_type in (
        "MultiLineString",
        "GeometryCollection",
    ):
        for part in geom.geoms:
            yield from iter_lines(part)


def node_key(x, y):
    return (
        round(float(x), 3),
        round(float(y), 3),
    )


def build_road_segments(roads):
    """
    تقاطع‌های هندسی خطوط را گره‌گذاری و
    خطوط را به قطعات راه تبدیل می‌کند.
    """

    line_parts = []

    for geom in roads.geometry:
        line_parts.extend(list(iter_lines(geom)))

    if not line_parts:
        raise ValueError(
            "در لایه راه هیچ خط معتبری وجود ندارد."
        )

    print(
        "\n[NETWORK] گره‌گذاری تقاطع‌های هندسی راه‌ها..."
    )

    noded = unary_union(line_parts)

    records = []
    edge_id = 0

    for line in iter_lines(noded):
        coords = [
            (float(c[0]), float(c[1]))
            for c in line.coords
        ]

        for p1, p2 in zip(
            coords[:-1],
            coords[1:],
        ):
            u = node_key(*p1)
            v = node_key(*p2)

            if u == v:
                continue

            segment = LineString([p1, p2])
            length_m = float(segment.length)

            if length_m <= 0.001:
                continue

            records.append({
                "edge_id": edge_id,
                "u": u,
                "v": v,
                "length_m": length_m,
                "geometry": segment,
            })

            edge_id += 1

    if not records:
        raise ValueError(
            "شبکه راه قابل استفاده ساخته نشد."
        )

    edges = gpd.GeoDataFrame(
        records,
        geometry="geometry",
        crs=CRS_METRIC,
    )

    print(
        f"[NETWORK] قطعات اولیه راه: {len(edges):,}"
    )

    return edges


def create_access_points(districts, hospitals):
    records = []
    district_pids = []
    hospital_pids = []
    pid = 0

    for i, centroid in enumerate(
        districts.geometry.centroid
    ):
        records.append({
            "_pid": pid,
            "_type": "district",
            "_index": i,
            "geometry": centroid,
        })

        district_pids.append(pid)
        pid += 1

    for i, geometry in enumerate(
        hospitals.geometry
    ):
        records.append({
            "_pid": pid,
            "_type": "hospital",
            "_index": i,
            "geometry": geometry,
        })

        hospital_pids.append(pid)
        pid += 1

    access = gpd.GeoDataFrame(
        records,
        geometry="geometry",
        crs=CRS_METRIC,
    )

    return access, district_pids, hospital_pids


def snap_points_to_roads(access, edges):
    """
    هر مرکز منطقه و مدرسه را به نزدیک‌ترین قطعه راه وصل می‌کند.
    """

    print(
        "[NETWORK] اتصال مراکز و مدارس به راه‌ها..."
    )

    joined = gpd.sjoin_nearest(
        access,
        edges[["edge_id", "geometry"]],
        how="left",
        distance_col="_snap_distance_m",
    )

    joined = (
        joined.sort_values(
            ["_pid", "_snap_distance_m"]
        )
        .drop_duplicates("_pid")
    )

    edge_lookup = dict(
        zip(
            edges["edge_id"],
            edges.geometry,
        )
    )

    info = {}

    for _, row in joined.iterrows():
        if pd.isna(row["edge_id"]):
            continue

        pid = int(row["_pid"])
        edge_id = int(row["edge_id"])

        geometry = row.geometry
        segment = edge_lookup[edge_id]

        feature_point, road_point = nearest_points(
            geometry,
            segment,
        )

        info[pid] = {
            "node": node_key(
                road_point.x,
                road_point.y,
            ),
            "edge_id": edge_id,
            "position_m": float(
                segment.project(road_point)
            ),
            "connector_m": float(
                geometry.distance(road_point)
            ),
            "feature_point": feature_point,
            "type": row["_type"],
            "index": int(row["_index"]),
        }

    if not info:
        raise ValueError(
            "هیچ نقطه‌ای به شبکه راه متصل نشد."
        )

    missing = len(access) - len(info)

    if missing:
        print(
            f"[WARNING] نقاط متصل‌نشده: {missing}"
        )

    snap_distances = [
        item["connector_m"]
        for item in info.values()
    ]

    print(
        "[NETWORK] میانه فاصله اتصال به راه:",
        f"{pd.Series(snap_distances).median():.2f} متر",
    )

    print(
        "[NETWORK] بیشترین فاصله اتصال:",
        f"{max(snap_distances):.2f} متر",
    )

    if max(snap_distances) > 500:
        print(
            "[WARNING] نقاطی بیش از 500 متر "
            "از نزدیک‌ترین راه فاصله دارند."
        )

    return info


def build_graph(edges, access_info):
    """
    نقاط اتصال روی یال‌ها درج می‌شوند.
    هر یال در محل دسترسی نقاط تقسیم می‌شود.
    """

    attachments = defaultdict(list)

    for item in access_info.values():
        attachments[item["edge_id"]].append(
            item
        )

    graph = nx.Graph()

    for edge in edges.itertuples(index=False):
        u = edge.u
        v = edge.v
        length = float(edge.length_m)

        positions = {
            u: 0.0,
            v: length,
        }

        for item in attachments.get(
            edge.edge_id, []
        ):
            node = item["node"]

            position = min(
                max(float(item["position_m"]), 0.0),
                length,
            )

            if node not in positions:
                positions[node] = position

        ordered = sorted(
            (position, node)
            for node, position in positions.items()
        )

        for (
            pos1, node1
        ), (
            pos2, node2
        ) in zip(
            ordered[:-1],
            ordered[1:],
        ):
            if node1 == node2:
                continue

            weight = float(pos2 - pos1)

            if weight <= 0.001:
                weight = math.dist(
                    node1,
                    node2,
                )

            if graph.has_edge(node1, node2):
                graph[node1][node2]["weight"] = min(
                    graph[node1][node2]["weight"],
                    weight,
                )
            else:
                graph.add_edge(
                    node1,
                    node2,
                    weight=weight,
                )

    if graph.number_of_edges() == 0:
        raise ValueError(
            "گراف شبکه راه خالی است."
        )

    print(
        f"[NETWORK] گره‌ها: {graph.number_of_nodes():,}"
    )
    print(
        f"[NETWORK] یال‌ها: {graph.number_of_edges():,}"
    )
    print(
        "[NETWORK] مؤلفه‌های متصل:",
        nx.number_connected_components(graph),
    )

    return graph


# ============================================================
# 8. SHORTEST NETWORK DISTANCE AND ROUTE GEOMETRY
# ============================================================

def calculate_network_distances(
    graph,
    access_info,
    district_pids,
    hospital_pids,
    district_ids,
    district_names,
):
    """
    فاصله نهایی شامل سه بخش است:
    مدرسه تا راه + کوتاه‌ترین مسیر روی راه‌ها
    + مرکز منطقه تا راه.

    در صورت نبود مسیر شبکه‌ای، فاصله خالی می‌ماند
    و با فاصله مستقیم جایگزین نمی‌شود.
    """

    print(
        "\n[NETWORK] اجرای Dijkstra از مدارس..."
    )

    best_hospital_at_node = {}

    for pid in hospital_pids:
        item = access_info.get(pid)

        if item is None:
            continue

        node = item["node"]

        previous = best_hospital_at_node.get(node)

        if (
            previous is None
            or item["connector_m"]
            < previous["connector_m"]
        ):
            best_hospital_at_node[node] = {
                "pid": pid,
                "connector_m": item["connector_m"],
                "feature_point": item["feature_point"],
                "hospital_index": item["index"],
            }

    if not best_hospital_at_node:
        raise ValueError(
            "هیچ مدرسه‌ای به شبکه راه متصل نشده است."
        )

    # گراف جهت‌دار؛ امکان خروج از مبدأ مجازی فقط به مدارس است.
    directed = graph.to_directed()

    source = ("__hospital_SOURCE__",)
    directed.add_node(source)

    for node, item in best_hospital_at_node.items():
        directed.add_edge(
            source,
            node,
            weight=float(item["connector_m"]),
        )

    distances, paths = nx.single_source_dijkstra(
        directed,
        source,
        weight="weight",
    )

    results = []
    route_rows = []

    for i, district_pid in enumerate(
        district_pids
    ):
        item = access_info.get(district_pid)

        if item is None:
            results.append(None)
            continue

        destination = item["node"]

        if destination not in distances:
            results.append(None)
            continue

        # شامل فاصله مدرسه تا شبکه و طول مسیر روی شبکه است.
        road_and_hospital_distance = float(
            distances[destination]
        )

        # اتصال مرکز منطقه به راه نیز اضافه می‌شود.
        total_distance = (
            road_and_hospital_distance
            + item["connector_m"]
        )

        results.append(
            round(total_distance, 1)
        )

        path = paths[destination]

        if len(path) < 2:
            continue

        first_road_node = path[1]

        hospital_item = best_hospital_at_node.get(
            first_road_node
        )

        if hospital_item is None:
            continue

        coordinates = []

        def add_xy(x, y):
            point = (
                float(x),
                float(y),
            )

            if not coordinates:
                coordinates.append(point)
            elif math.dist(
                coordinates[-1],
                point,
            ) > 0.001:
                coordinates.append(point)

        # نقطه واقعی مدرسه
        hospital_point = hospital_item["feature_point"]

        add_xy(
            hospital_point.x,
            hospital_point.y,
        )

        # مسیر شبکه
        for node in path[1:]:
            if (
                isinstance(node, tuple)
                and len(node) == 2
                and isinstance(node[0], (int, float))
                and isinstance(node[1], (int, float))
            ):
                add_xy(
                    node[0],
                    node[1],
                )

        # نقطه مرکز منطقه
        center = item["feature_point"]

        add_xy(
            center.x,
            center.y,
        )

        if len(coordinates) >= 2:
            route_rows.append({
                "district_id": district_ids[i],
                "district_name": district_names[i],
                "hospital_index": hospital_item["hospital_index"],
                "network_hospital_m": round(
                    total_distance, 1
                ),
                "hospital_snap_m": round(
                    hospital_item["connector_m"], 1
                ),
                "centroid_snap_m": round(
                    item["connector_m"], 1
                ),
                "geometry": LineString(coordinates),
            })

    return results, route_rows


# ============================================================
# 9. MAIN
# ============================================================

def main():
    root = tk.Tk()
    root.withdraw()

    try:
        # ----------------------------------------------------
        # مناطق
        # ----------------------------------------------------
        district_file = find_file([
            "Polygon-Districts (2).geojson",
            "Polygon-Districts.geojson",
        ])

        if district_file is None:
            district_file = choose_vector(
                "انتخاب پلیگون‌های 22 منطقه تهران",
                TASK5,
            )

        if district_file is None:
            return

        # ----------------------------------------------------
        # مدارس
        # ----------------------------------------------------
        hospital_file = find_file([
            "point-hospitals-f (1).geojson",
            "hospitals_point.gpkg",
            "hospitals_point.geojson",
        ])

        if hospital_file is None:
            hospital_file = choose_vector(
                "انتخاب لایه مدارس",
                TASK5,
            )

        if hospital_file is None:
            return

        # ----------------------------------------------------
        # راه‌ها
        # ----------------------------------------------------
        road_file = find_file([
            "Roads_Topologically_Fixed.geojson",
            "roads.gpkg",
            "roads.geojson",
        ])

        if road_file is None:
            road_file = choose_vector(
                "انتخاب لایه خطی راه‌ها",
                TASK4,
            )

        if road_file is None:
            return

        # ----------------------------------------------------
        # فایل جمعیت: CSV / Excel
        # ----------------------------------------------------
        population_file = find_file([
            "hospital_accessibility.csv",
            "population.xlsx",
            "population.csv",
            "district_population.xlsx",
            "district_population.csv",
        ])

        if population_file is None:
            filename = filedialog.askopenfilename(
                title=(
                    "انتخاب فایل جمعیت مناطق "
                    "(hospital_accessibility.csv یا Excel)"
                ),
                initialdir=str(
                    TASK5 if TASK5.exists() else PROJECT
                ),
                filetypes=[
                    (
                        "Population table",
                        "*.csv *.xlsx *.xls",
                    ),
                    ("All files", "*.*"),
                ],
            )

            if not filename:
                return

            population_file = Path(filename)

        print("=" * 70)
        print("hospital ACCESSIBILITY ANALYSIS")
        print("=" * 70)
        print("Districts:", district_file)
        print("hospitals:", hospital_file)
        print("Roads:", road_file)
        print("Population table:", population_file)
        print("Output:", OUTPUT)

        districts = read_vector(district_file)
        hospitals = read_vector(hospital_file)
        roads = read_vector(road_file)

        if len(districts) != 22:
            raise ValueError(
                f"تعداد پلیگون‌های مناطق {len(districts)} است، نه 22."
            )

        if not districts.geom_type.isin(
            ["Polygon", "MultiPolygon"]
        ).all():
            raise ValueError(
                "لایه مناطق باید پلیگونی باشد."
            )

        if not roads.geom_type.isin(
            ["LineString", "MultiLineString"]
        ).all():
            raise ValueError(
                "لایه راه باید خطی باشد."
            )

        if hospitals.empty:
            raise ValueError(
                "لایه مدارس هیچ عارضه معتبری ندارد."
            )

        # اتصال جمعیت با نام/شماره منطقه
        population_table, pop_district_col, pop_value_col = (
            read_population_table(population_file)
        )

        districts, district_key_col, district_name_col = (
            attach_population(
                districts,
                population_table,
            )
        )

        print(
            f"[POPULATION] ستون تطبیق: {district_key_col}"
        )
        print(
            f"[POPULATION] ستون جمعیت: {pop_value_col}"
        )

        # نام مناطق برای خروجی
        if district_name_col is not None:
            names = districts[district_name_col].astype(str).tolist()
        else:
            names = [
                f"District {district_key(value)}"
                for value in districts[district_key_col]
            ]

        ids = districts[district_key_col].tolist()

        # اگر فیلد انگلیسی موجود است، خروجی بر همان اساس خواهد بود.
        name_en_col = find_column(
            districts.columns,
            ["name:en"],
        )

        if name_en_col is not None:
            names_en = districts[name_en_col].astype(str).tolist()
        else:
            names_en = names

        type_col = find_column(
            districts.columns,
            ["type"],
        )

        if type_col is not None:
            types = districts[type_col].fillna("boundary").astype(str).tolist()
        else:
            types = ["boundary"] * len(districts)

        # ----------------------------------------------------
        # 1. تعداد مدارس
        # ----------------------------------------------------
        print("\n[1] hospital count")

        counts = count_hospitals(
            districts,
            hospitals,
        )

        # ----------------------------------------------------
        # 2. مساحت و تراکم
        # ----------------------------------------------------
        area_km2 = (
            districts.geometry.area / 1_000_000
        )

        density = [
            count / area if area > 0 else None
            for count, area in zip(
                counts,
                area_km2,
            )
        ]

        population = pd.to_numeric(
            districts["population"],
            errors="coerce",
        )

        per_10000 = [
            count * 10000 / pop
            if pd.notna(pop) and pop > 0
            else None
            for count, pop in zip(
                counts,
                population,
            )
        ]

        # ----------------------------------------------------
        # 3. مساحت و درصد پوشش بافر
        # ----------------------------------------------------
        print(
            f"[2] Buffer coverage: {BUFFER_M} m"
        )

        covered_km2, coverage_pct = (
            calculate_buffer_coverage(
                districts,
                hospitals,
            )
        )

        # ----------------------------------------------------
        # 4. فاصله مستقیم
        # ----------------------------------------------------
        print("[3] Straight-line distance")

        direct_distance = calculate_direct_distance(
            districts,
            hospitals,
        )

        # ----------------------------------------------------
        # 5. فاصله شبکه‌ای و مسیر
        # ----------------------------------------------------
        print("[4] Network shortest distance")

        edges = build_road_segments(roads)

        access, district_pids, hospital_pids = (
            create_access_points(
                districts,
                hospitals,
            )
        )

        access_info = snap_points_to_roads(
            access,
            edges,
        )

        graph = build_graph(
            edges,
            access_info,
        )

        network_distance, route_rows = (
            calculate_network_distances(
                graph,
                access_info,
                district_pids,
                hospital_pids,
                ids,
                names,
            )
        )

        # ----------------------------------------------------
        # 6. جدول نهایی با ستون‌های موردنیاز
        # ----------------------------------------------------
        result = pd.DataFrame({
            "name:en": names_en,
            "type": types,
            "district_area_km2": [
                round(float(v), 6)
                for v in area_km2
            ],
            "hospital_count": counts,
            "hospital_density": density,
            "population": population,
            "hospital_per_10000_pop": per_10000,
            "covered_area_km2": covered_km2,
            "hospital_buffer_coverage_pct": coverage_pct,
            "nearest_hospital(m)": direct_distance,
            "network_hospital(m)": network_distance,
        })

        # کنترل منطقی فاصله‌ها؛ اصلاح مصنوعی انجام نمی‌شود.
        for i, row in result.iterrows():
            direct = row["nearest_hospital(m)"]
            network = row["network_hospital(m)"]

            if (
                pd.notna(network)
                and pd.notna(direct)
                and network + 1 < direct
            ):
                print(
                    "[WARNING] فاصله شبکه‌ای از فاصله مستقیم کمتر شده:",
                    row["name:en"],
                    "| direct =", direct,
                    "| network =", network,
                )

        # ----------------------------------------------------
        # 7. ذخیره CSV
        # ----------------------------------------------------
        csv_path = OUTPUT / "hospital_accessibility.csv"

        result.to_csv(
            csv_path,
            index=False,
            encoding="utf-8-sig",
        )

        # ----------------------------------------------------
        # 8. ذخیره پلیگون مناطق با شاخص‌ها
        # ----------------------------------------------------
        result_gdf = districts.copy()

        for column in result.columns:
            if column not in result_gdf.columns:
                result_gdf[column] = result[column].values

        gpkg_path = OUTPUT / "hospital_accessibility.gpkg"

        if gpkg_path.exists():
            gpkg_path.unlink()

        result_gdf.to_file(
            gpkg_path,
            layer="hospital_accessibility",
            driver="GPKG",
            index=False,
        )

        # ----------------------------------------------------
        # 9. ذخیره مسیرهای کوتاه
        # ----------------------------------------------------
        routes_path = OUTPUT / "hospital_shortest_routes.gpkg"

        if routes_path.exists():
            routes_path.unlink()

        if route_rows:
            routes_gdf = gpd.GeoDataFrame(
                route_rows,
                geometry="geometry",
                crs=CRS_METRIC,
            )

            routes_gdf.to_file(
                routes_path,
                layer="shortest_routes",
                driver="GPKG",
                index=False,
            )

        # ----------------------------------------------------
        # 10. گزارش اجرا
        # ----------------------------------------------------
        report_path = OUTPUT / "hospital_analysis_report.txt"

        with open(
            report_path,
            "w",
            encoding="utf-8",
        ) as report:
            report.write("hospital ACCESSIBILITY REPORT\n\n")
            report.write(f"Districts: {len(districts)}\n")
            report.write(f"hospitals: {len(hospitals)}\n")
            report.write(f"Buffer radius: {BUFFER_M} m\n")
            report.write(
                f"Road graph nodes: {graph.number_of_nodes()}\n"
            )
            report.write(
                f"Road graph edges: {graph.number_of_edges()}\n"
            )
            report.write(
                "Network results: "
                f"{sum(pd.notna(x) for x in network_distance)}/"
                f"{len(districts)} districts\n"
            )
            report.write(
                f"Routes saved: {len(route_rows)}\n"
            )
            report.write(
                "\nPopulation was joined by district name/number.\n"
            )
            report.write(
                "Covered area is the union of hospital buffers "
                "intersected with each district polygon.\n"
            )
            report.write(
                "The road graph is undirected. One-way rules, "
                "bridges, tunnels and pedestrian restrictions "
                "are not modeled.\n"
            )

        print("\n" + "=" * 70)
        print("COMPLETED")
        print("=" * 70)
        print("CSV:", csv_path)
        print("GeoPackage:", gpkg_path)
        print("Routes:", routes_path)
        print("Report:", report_path)

        messagebox.showinfo(
            "پایان پردازش",
            f"CSV:\n{csv_path}\n\n"
            f"لایه مناطق:\n{gpkg_path}\n\n"
            f"مسیرهای شبکه:\n{routes_path}\n\n"
            f"گزارش اجرا:\n{report_path}",
        )

    except Exception as exc:
        print("\n[ERROR]", repr(exc))
        messagebox.showerror(
            "خطا در تحلیل",
            str(exc),
        )


if __name__ == "__main__":
    main()