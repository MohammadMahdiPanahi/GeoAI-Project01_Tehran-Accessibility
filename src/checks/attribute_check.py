def check_attributes(gdf):
    info = {}
    for col in gdf.columns:
        if col == "geometry":
            continue
        info[col] = {
            "dtype": str(gdf[col].dtype),
            "unique": int(gdf[col].nunique()),
            "nulls": int(gdf[col].isnull().sum()),
        }
    return info