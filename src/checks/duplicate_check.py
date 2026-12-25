def check_duplicates(gdf):
    info = {}
    info["geom_duplicates"] = int(gdf.geometry.duplicated(keep=False).sum())
    info["full_duplicates"] = int(gdf.duplicated(keep=False).sum())
    return info
