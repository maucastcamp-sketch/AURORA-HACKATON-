
# --- Monkeypatch para bug de gradio-client 1.3.0 con schemas booleanos ---
try:
    import gradio_client.utils as _gu
    _orig_get_type = _gu.get_type
    def _safe_get_type(schema):
        if isinstance(schema, bool):
            return "boolean"
        return _orig_get_type(schema)
    _gu.get_type = _safe_get_type

    _orig_json = _gu._json_schema_to_python_type
    def _safe_json_schema_to_python_type(schema, defs):
        if isinstance(schema, bool):
            return "Any"
        if isinstance(schema, dict) and "additionalProperties" in schema and isinstance(schema["additionalProperties"], bool):
            schema = dict(schema)
            schema["additionalProperties"] = {}
        return _orig_json(schema, defs)
    _gu._json_schema_to_python_type = _safe_json_schema_to_python_type
except Exception as _e:
    pass
# --- fin monkeypatch ---
import gradio as gr
import numpy as np
from datetime import datetime, timedelta
from geopy.geocoders import Nominatim

from ext_prob.nasa.merra2 import load_merra2_t2m
from ext_prob.nasa.imerg import load_imerg_precip
from ext_prob.nasa.common import open_opendap
from ext_prob.services.anim_gif import save_frames_as_gif

def geocode_place(place:str):
    try:
        geolocator = Nominatim(user_agent="aurora_anim_demo")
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
    return sub, lat_name, lon_name

def synthetic_frames(lat, lon, start_dt:datetime, hours:int=12):
    frames = []
    for i in range(hours):
        t = start_dt + timedelta(hours=i)
        rng = np.random.default_rng(abs(hash((round(lat,3), round(lon,3), t.strftime('%Y-%m-%dT%H')))) % (2**31-1))
        base = rng.random((64,64))
        x = np.linspace(0, 2*np.pi, 64); y = np.linspace(0, 2*np.pi, 64)
        X, Y = np.meshgrid(x, y)
        wave = 0.3*np.sin(3*X + lat/20) + 0.3*np.cos(4*Y + lon/20) + 0.2*np.sin(i/2 + X*0.4)
        arr = 18 + 10*np.clip(base*0.5 + (wave+1)/4, 0, 1)  # °C
        frames.append((arr, f"T2M (°C) — {t.strftime('%Y-%m-%d %H:%M')}", "viridis", None, None))
    return frames

def make_anim(place, lat, lon, date_str, hours, dataset, bbox_deg, override_url, interval_ms):
    if place:
        glat, glon, msg = geocode_place(place)
        if glat is None:
            return f"Error geocodificando: {msg}", None
        lat, lon = glat, glon

    start_dt = datetime.fromisoformat(date_str) if date_str else datetime.utcnow()
    hours = int(hours)
    frames = []

    if dataset == "Synthetic T2M (°C)":
        frames = synthetic_frames(lat, lon, start_dt, hours=hours)

    elif dataset == "MERRA-2 T2M (°C)":
        try:
            ds, var = load_merra2_t2m(start_dt.strftime("%Y-%m-%d"), override_url=override_url or None)
            sub, lat_name, lon_name = slice_bbox(ds, var, lat, lon, half_size_deg=float(bbox_deg))
            da = sub[var]
            if "time" in da.dims:
                n = min(hours, int(da.sizes["time"]))
                for i in range(n):
                    arr = np.array(da.isel(time=i)) - 273.15
                    tstr = str(np.array(da["time"].isel(time=i)).astype("datetime64[m]")) if "time" in da.coords else f"t={i}"
                    frames.append((arr, f"T2M (°C) — {tstr}", "coolwarm", None, None))
            else:
                arr = np.array(da) - 273.15
                frames.append((arr, f"T2M (°C)", "coolwarm", None, None))
        except Exception as e:
            return f"No se pudo cargar MERRA-2: {e}", None

    elif dataset == "IMERG precip (mm/h)":
        try:
            ds, var = load_imerg_precip(start_dt.strftime("%Y-%m-%d"), override_url=override_url or None)
            sub, lat_name, lon_name = slice_bbox(ds, var, lat, lon, half_size_deg=float(bbox_deg))
            da = sub[var]
            if "time" in da.dims:
                n = min(hours, int(da.sizes["time"]))
                for i in range(n):
                    arr = np.array(da.isel(time=i))
                    tstr = str(np.array(da["time"].isel(time=i)).astype("datetime64[m]")) if "time" in da.coords else f"t={i}"
                    frames.append((arr, f"Precip (mm/h) — {tstr}", "Blues", 0, None))
            else:
                arr = np.array(da)
                frames.append((arr, f"Precip (mm/h)", "Blues", 0, None))
        except Exception as e:
            return f"No se pudo cargar IMERG: {e}", None
    else:
        return "Dataset no reconocido.", None

    out_path = "data/anim.gif"
    try:
        save_frames_as_gif(frames, out_path, interval_ms=int(interval_ms))
    except Exception as e:
        return f"ERROR al escribir GIF: {e}", None
    return f"GIF listo: {out_path}", out_path

def build_ui():
    with gr.Blocks() as demo:
        gr.Markdown("# Animación (GIF) — Temperatura/Precipitación")
        with gr.Row():
            place = gr.Textbox(label="¿Dónde? (lugar)", placeholder="CDMX, Nairobi, etc.")
            lat = gr.Number(label="Latitud", value=19.4326)
            lon = gr.Number(label="Longitud", value=-99.1332)
            bbox = gr.Slider(0.5, 5.0, value=2.0, step=0.5, label="Tamaño recorte (± grados)")
        with gr.Row():
            date = gr.Textbox(label="Inicio (YYYY-MM-DD)", value=datetime.utcnow().strftime("%Y-%m-%d"))
            hours = gr.Slider(1, 48, value=12, step=1, label="Nº frames (horas)")
            dataset = gr.Dropdown(choices=[
                "Synthetic T2M (°C)",
                "MERRA-2 T2M (°C)",
                "IMERG precip (mm/h)"], value="Synthetic T2M (°C)", label="Dataset")
            override = gr.Textbox(label="OPeNDAP override (opcional)")
            interval = gr.Slider(100, 1500, value=300, step=50, label="Intervalo por frame (ms)")
        btn = gr.Button("Generar GIF")
        out_text = gr.Textbox(label="Estado")
        gif_out = gr.File(label="GIF generado")

        btn.click(make_anim, inputs=[place, lat, lon, date, hours, dataset, bbox, override, interval],
                  outputs=[out_text, gif_out])
    return demo

if __name__ == "__main__":
    build_ui().launch()
