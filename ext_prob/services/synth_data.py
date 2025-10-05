import numpy as np

def seeded_rng(lat, lon, start_iso):
    s = f"{round(lat,4)}_{round(lon,4)}_{start_iso}"
    seed = abs(hash(s)) % (2**32 - 1)
    return np.random.default_rng(seed)

def make_grid(lat, lon, half_deg=2.0, n=64):
    y = np.linspace(lat - half_deg, lat + half_deg, n)
    x = np.linspace(lon - half_deg, lon + half_deg, n)
    xx, yy = np.meshgrid(x, y)
    return xx, yy

def synth_variable(var, lat, lon, start_iso, hours, half_deg=2.0, n=64):
    rng = seeded_rng(lat, lon, start_iso)
    xx, yy = make_grid(lat, lon, half_deg, n)
    base_pat = 0.4*np.sin(xx/2)+0.6*np.cos(yy/3)
    data = []
    if var == "t2m_c":
        units = "°C"
        for h in range(hours):
            diurnal = 6*np.sin(2*np.pi*(h%24)/24 - np.deg2rad(lat/3))
            frame = 24 + diurnal + 2*base_pat + rng.normal(0,0.5, base_pat.shape)
            data.append(frame)
    elif var == "precip_mmph":
        units = "mm/h"
        for h in range(hours):
            rain_cells = rng.random(base_pat.shape) < (0.15 + 0.1*np.sin(h/6))
            frame = (rain_cells * (5 + 20*rng.random(base_pat.shape))).astype(float)
            data.append(frame)
    elif var == "rh_pct":
        units = "%"
        for h in range(hours):
            diurnal = 10*np.cos(2*np.pi*(h%24)/24)
            frame = np.clip(55 + diurnal + 10*base_pat + rng.normal(0,3,base_pat.shape), 10, 100)
            data.append(frame)
    elif var == "wind_ms":
        units = "m/s"
        for h in range(hours):
            speed = np.clip(6 + 2*np.sin(h/5) + 1.5*base_pat + rng.normal(0,0.6,base_pat.shape), 0, None)
            data.append(speed)
    elif var == "cloud_frac":
        units = "1"
        for h in range(hours):
            frame = np.clip(0.4 + 0.3*np.sin(h/7) + 0.2*base_pat + rng.normal(0,0.05,base_pat.shape), 0, 1)
            data.append(frame)
    elif var == "insol_wm2":
        units = "W/m²"
        for h in range(hours):
            hour_angle = 2*np.pi*((h%24)/24.0)
            solar = np.clip(800*np.sin(hour_angle) * np.cos(np.deg2rad(lat/2)), 0, None)
            frame = solar + 50*base_pat + rng.normal(0,10,base_pat.shape)
            data.append(frame)
    else:
        raise ValueError("Unknown variable")
    arr = np.stack(data, axis=0)
    return arr, units
