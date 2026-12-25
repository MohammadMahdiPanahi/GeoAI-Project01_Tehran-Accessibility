def check_geometry(gdf):
    info = {}
    info["total"] = len(gdf)
    info["empty"] = int(gdf.geometry.is_empty.sum())
    info["null"] = int(gdf.geometry.isna().sum())
    info["invalid"] = int((~gdf.geometry.is_valid & gdf.geometry.notna()).sum())
    info["geom_types"] = gdf.geom_type.value_counts().to_dict()
    return info