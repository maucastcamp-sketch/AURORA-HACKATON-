import numpy as np
from typing import Dict

def _seed_from(lat:float, lon:float, dt_key:str, lead:int)->int:
    base = int((lat*1000)%100000) ^ int((lon*1000)%100000) ^ abs(hash(dt_key)) ^ (lead*97)
    return abs(base) % (2**31-1)

def simulate_field(grid_shape=(64,64), lat:float=0.0, lon:float=0.0, dt_key:str="2025-01-01T00", lead:int=0):
    seed = _seed_from(lat, lon, dt_key, lead)
    rng = np.random.default_rng(seed)
    base = rng.random(grid_shape)
    x = np.linspace(0, 2*np.pi, grid_shape[1])
    y = np.linspace(0, 2*np.pi, grid_shape[0])
    X, Y = np.meshgrid(x, y)
    wave = 0.25*np.sin(3*X + (lat/30)) + 0.25*np.cos(4*Y + (lon/30)) + 0.15*np.sin(lead + X*0.5)
    field = np.clip(base*0.5 + (wave+1)/4, 0, 1)
    return field

def ensemble_fields(n:int=20, grid_shape=(64,64), lat:float=0.0, lon:float=0.0, dt_key:str="2025-01-01T00", lead:int=0):
    fields = []
    for _ in range(n):
        f = simulate_field(grid_shape, lat, lon, dt_key, lead) + np.random.normal(0, 0.04, grid_shape)
        fields.append(f)
    return np.stack(fields, axis=0)

def compute_probabilities(ensemble:np.ndarray, threshold:float=0.7)->Dict[str, np.ndarray]:
    mean = np.nanmean(ensemble, axis=0)
    std = np.nanstd(ensemble, axis=0, ddof=1)
    p_gt = (ensemble > threshold).mean(axis=0)
    return {"mean": mean, "std": std, "p_gt": p_gt}

def extract_point_stats(ensemble:np.ndarray, lat_idx:int, lon_idx:int, threshold:float=0.7):
    series = ensemble[:, lat_idx, lon_idx]
    mean = float(np.nanmean(series))
    std = float(np.nanstd(series, ddof=1))
    p_gt = float((series > threshold).mean())
    p10, p90 = np.nanpercentile(series, [10, 90])
    return {"series": series, "mean": mean, "std": std, "p_gt": p_gt, "p10": float(p10), "p90": float(p90)}

def confidence_score(std_map:np.ndarray)->float:
    s = float(np.nanmean(std_map))
    smax = float(np.nanpercentile(std_map, 95) + 1e-6)
    score = max(0.0, min(1.0, 1 - s/smax))
    return score
