def check_missing(gdf):
    cols = [c for c in gdf.columns if c != "geometry"]
    missing = gdf[cols].isnull().sum()
    missing = missing[missing > 0]
    return missing.to_dict()