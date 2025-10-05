import gradio as gr
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from geopy.geocoders import Nominatim

from ext_prob.services.probability import ensemble_fields, compute_probabilities, extract_point_stats, confidence_score
from ext_prob.services import db
from ext_prob.nasa.merra2 import load_merra2_t2m
from ext_prob.nasa.imerg import load_imerg_precip

db.init_db()

def geocode_place(place:str):
    try:
        geolocator = Nominatim(user_agent="aurora_pro_demo")
        loc = geolocator.geocode(place, timeout=10)
        if loc:
            return float(loc.latitude), float(loc.longitude), ""
        return None, None, "Lugar no encontrado."
    except Exception as e:
        return None, None, f"No se pudo geocodificar: {e}"

def slice_bbox(ds, varname, lat, lon, half_size_deg=2.0):
    lat_name = "lat" if "lat" in ds.coords else ("latitude" if "latitude" in ds.coords else list(ds.coords)[0])
    lon_name = "lon" if "lon" in ds.coords else ("longitude" if "longitude" in ds.coords else list(ds.coords)[1])
    latv = ds[lat_name]; lonv = ds[lon_name]
    lon_val = lon
    try:
        if float(lonv.max()) > 180 and lon < 0:
            lon_val = (lon + 360.0)
    except Exception:
        pass
    lat_min, lat_max = lat-half_size_deg, lat+half_size_deg
    lon_min, lon_max = lon_val-half_size_deg, lon_val+half_size_deg
    sub = ds.sel({lat_name: slice(lat_min, lat_max), lon_name: slice(lon_min, lon_max)})
    data = sub[varname]
    if "time" in data.dims:
        data = data.isel(time=0)
    arr = np.array(data)
    return arr, (sub[lat_name].values, sub[lon_name].values)

def run(lat, lon, place, date_str, lead_days, dataset, threshold, ens_n, bbox_deg, opendap_override):
    base_dt = datetime.fromisoformat(str(date_str)) if date_str else datetime.utcnow()
    target_dt = base_dt + timedelta(days=int(lead_days))
    dt_key = target_dt.strftime("%Y-%m-%dT%H")

    if place and (lat is None or lon is None):
        glat, glon, msg = geocode_place(place)
        if glat is not None:
            lat, lon = glat, glon
        else:
            return f"Error geocodificando: {msg}", None, None, None, None

    if lat is None or lon is None:
        return "Proporciona lat/lon o un lugar válido.", None, None, None, None

    units = ""
    if dataset == "Synthetic (demo)":
        ens = ensemble_fields(n=int(ens_n), grid_shape=(64,64), lat=lat, lon=lon, dt_key=dt_key, lead=int(lead_days))
        ens = 15 + 20*ens  # °C sintética
        units = "°C"
    elif dataset == "MERRA-2 (T2M, °C)":
        try:
            ds, var = load_merra2_t2m(target_dt.strftime("%Y-%m-%d"), override_url=opendap_override or None)
            arr, _ = slice_bbox(ds, var, lat, lon, half_size_deg=float(bbox_deg))
            field = arr - 273.15
            import numpy as np
            rng = np.random.default_rng(123)
            ens = np.stack([field + rng.normal(0, 0.3, field.shape) for _ in range(int(ens_n))], axis=0)
            units = "°C"
        except Exception as e:
            return f"No se pudo cargar MERRA-2: {e}", None, None, None, None
    elif dataset == "IMERG (precip, mm/h)":
        try:
            ds, var = load_imerg_precip(target_dt.strftime("%Y-%m-%d"), override_url=opendap_override or None)
            arr, _ = slice_bbox(ds, var, lat, lon, half_size_deg=float(bbox_deg))
            field = arr  # mm/h
            import numpy as np
            rng = np.random.default_rng(456)
            ens = np.stack([field * rng.lognormal(mean=0, sigma=0.2, size=field.shape) for _ in range(int(ens_n))], axis=0)
            units = "mm/h"
        except Exception as e:
            return f"No se pudo cargar IMERG: {e}", None, None, None, None
    else:
        return "Dataset no reconocido.", None, None, None, None

    stats = compute_probabilities(ens, threshold=float(threshold))
    lat_idx = ens.shape[1]//2; lon_idx = ens.shape[2]//2
    point = extract_point_stats(ens, lat_idx, lon_idx, threshold=float(threshold))
    score = confidence_score(stats["std"])

    figs = []
    titles = [f"Media ({units})", "Incertidumbre (std)", f"Prob(> umbral {threshold} {units})"]
    for data, title in zip([stats["mean"], stats["std"], stats["p_gt"]], titles):
        fig, ax = plt.subplots(figsize=(5,4))
        im = ax.imshow(data, origin='lower', aspect='auto')
        ax.scatter(lon_idx, lat_idx, marker='x', s=50, lw=2)
        ax.set_title(title)
        fig.colorbar(im, ax=ax)
        figs.append(fig)

    fig_h, axh = plt.subplots(figsize=(5,3))
    axh.hist(point["series"], bins=14)
    axh.axvline(point["p10"], linestyle="--")
    axh.axvline(point["p90"], linestyle="--")
    axh.set_title(f"Distribución puntual (IC 90%) — {units}")
    figs.append(fig_h)

    db.log_prediction(
        ts=datetime.utcnow().isoformat(),
        lat=float(lat), lon=float(lon),
        lead=int(lead_days),
        dataset=dataset, variable="T2M" if dataset.startswith("MERRA") else ("precip" if dataset.startswith("IMERG") else "demo"),
        threshold=float(threshold), threshold_units=units,
        ensemble_n=int(ens_n),
        mean=float(point["mean"]), std=float(point["std"]), p_gt=float(point["p_gt"]), score=float(score)
    )
    db.supabase_log("predictions", {
        "ts": datetime.utcnow().isoformat(),
        "lat": lat, "lon": lon, "lead": int(lead_days),
        "dataset": dataset, "threshold": float(threshold),
        "p_gt": float(point["p_gt"]), "score": float(score)
    })

    text = f"{dataset} | {target_dt.isoformat()} | Lat={lat:.4f}, Lon={lon:.4f} → mean={point['mean']:.2f} {units}, std={point['std']:.2f}, p(>{threshold})={point['p_gt']:.1%}, score={score:.2f}"
    return text, figs[0], figs[1], figs[2], figs[3]

def on_map_click(evt: dict):
    if not evt or "data" not in evt or not evt["data"]:
        return None, None
    lat, lon = evt["data"][-1]
    return float(lat), float(lon)

def build_ui():
    with gr.Blocks() as demo:
        gr.Markdown("# Aurora NASA Pro — Probabilidad/Exactitud (MERRA-2 / IMERG) — *adición*")

        with gr.Row():
            place = gr.Textbox(label="¿Dónde? (lugar opcional)", placeholder="CDMX, Nairobi, etc.")
            date = gr.Textbox(label="¿Cuándo? (YYYY-MM-DD)", value=datetime.utcnow().strftime("%Y-%m-%d"))
            lead = gr.Slider(0, 7, value=0, step=1, label="Lead (días)")

        with gr.Row():
            lat = gr.Number(label="Latitud", value=19.4326)
            lon = gr.Number(label="Longitud", value=-99.1332)
            bbox = gr.Slider(0.5, 5.0, value=2.0, step=0.5, label="Tamaño recorte (± grados)")

        with gr.Row():
            dataset = gr.Dropdown(choices=["Synthetic (demo)", "MERRA-2 (T2M, °C)", "IMERG (precip, mm/h)"], value="Synthetic (demo)", label="Fuente de datos")
            thr = gr.Number(label="Umbral (°C o mm/h)", value=30.0)
            ensn = gr.Slider(5, 120, value=40, step=1, label="Tamaño ensamble N")
            op_url = gr.Textbox(label="OPeNDAP override (opcional)", placeholder="Pega aquí la URL exacta si la conoces")

        btn = gr.Button("Calcular probabilidad / exactitud")
        out_txt = gr.Textbox(label="Resumen")
        with gr.Row():
            mean_plot = gr.Plot(label="Mapa media")
            std_plot = gr.Plot(label="Mapa incertidumbre")
        with gr.Row():
            pgt_plot = gr.Plot(label="Mapa prob. excedencia")
            hist_plot = gr.Plot(label="Histograma puntual")

        btn.click(run, inputs=[lat, lon, place, date, lead, dataset, thr, ensn, bbox, op_url],
                  outputs=[out_txt, mean_plot, std_plot, pgt_plot, hist_plot])
    return demo

if __name__ == "__main__":
    build_ui().launch()
