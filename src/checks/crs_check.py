def check_crs(gdf):
    info = {}
    if gdf.crs is None:
        info["crs"] = None
        info["epsg"] = None
        info["is_geographic"] = None
        info["is_projected"] = None
    else:
        info["crs"] = str(gdf.crs)
        info["epsg"] = gdf.crs.to_epsg()
        info["is_geographic"] = gdf.crs.is_geographic
        info["is_projected"] = gdf.crs.is_projected
    return info