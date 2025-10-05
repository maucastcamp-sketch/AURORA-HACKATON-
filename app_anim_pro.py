import os
from pathlib import Path
from datetime import datetime
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import gradio as gr

from ext_prob.services.anim_writer import frames_to_animation
from ext_prob.services.synth_data import synth_variable

OUT_PATH = "data/anim_out.gif"  # nombre de archivo; en la UI NO se menciona la palabra GIF

def heat_index_c_from_tc_rh(tc, rh):
    """Heat Index (Steadman) en °C a partir de T (°C) y RH (%)"""
    tf = tc*9/5 + 32.0
    hi = (-42.379 + 2.04901523*tf + 10.14333127*rh
          - 0.22475541*tf*rh - 6.83783e-3*tf**2 - 5.481717e-2*rh**2
          + 1.22874e-3*tf**2*rh + 8.5282e-4*tf*rh**2 - 1.99e-6*tf**2*rh**2)
    hi = np.where((tf<80) | (rh<40), tf, hi)
    return (hi - 32.0)*5/9

def get_data(var_key, lat, lon, start_iso, hours, half_deg):
    if var_key == "heat_index_c":
        t2m, _ = synth_variable("t2m_c", lat, lon, start_iso, hours, half_deg, n=64)
        rh, _  = synth_variable("rh_pct", lat, lon, start_iso, hours, half_deg, n=64)
        data = heat_index_c_from_tc_rh(t2m, rh)
        units = "°C"
        name  = "Sensación térmica (°C)"
    else:
        data, units = synth_variable(var_key, lat, lon, start_iso, hours, half_deg, n=64)
        name = {
            "t2m_c":"Temperatura (°C)",
            "precip_mmph":"Precipitación (mm/h)",
            "rh_pct":"Humedad relativa (%)",
            "wind_ms":"Viento (m/s)",
            "cloud_frac":"Nubes (fracción)",
            "insol_wm2":"Insolación (W/m²)",
        }[var_key]
    return data, units, name

def make_frames(var_key, lat, lon, start_iso, hours, half_deg, interval_ms):
    data, units, name = get_data(var_key, lat, lon, start_iso, hours, half_deg)
    frames = []
    vmin, vmax = np.nanpercentile(data, [5,95])
    for t in range(data.shape[0]):
        fig, ax = plt.subplots(figsize=(4.8,4.8), dpi=110)
        im = ax.imshow(data[t], origin="lower", vmin=vmin, vmax=vmax, cmap="viridis")
        cb = fig.colorbar(im, ax=ax, shrink=0.8); cb.set_label(units)
        ax.set_title(f"{name} — {start_iso}  +{t}h")
        ax.set_xticks([]); ax.set_yticks([])
        frames.append(fig)
    return frames

def generate_animation(place, lat, lon, start_iso, hours, variable, half_deg, override, interval_ms):
    try:
        var_map = {
            "Temperatura (°C)": "t2m_c",
            "Precipitación (mm/h)": "precip_mmph",
            "Humedad relativa (%)": "rh_pct",
            "Viento (m/s)": "wind_ms",
            "Nubes (fracción)": "cloud_frac",
            "Insolación (W/m²)": "insol_wm2",
            "Sensación térmica (°C)": "heat_index_c",
        }
        var_key = var_map[variable]
        frames = make_frames(var_key, lat, lon, start_iso, int(hours), float(half_deg), int(interval_ms))
        Path("data").mkdir(parents=True, exist_ok=True)
        frames_to_animation(frames, OUT_PATH, interval_ms=int(interval_ms))
        for f in frames: plt.close(f)
        return "Animación lista.", OUT_PATH
    except Exception as e:
        return f"ERROR: {e}", None

def build_ui():
    with gr.Blocks(title="Animación temporal — Clima", css="footer{visibility:hidden}") as demo:
        gr.Markdown("# Animación temporal — Clima")
        with gr.Row():
            place = gr.Textbox(label="¿Dónde? (opcional)", placeholder="Ej. Nairobi, CDMX…")
            lat = gr.Number(label="Latitud", value=19.4326)
            lon = gr.Number(label="Longitud", value=-99.1332)
            half_deg = gr.Slider(0.5, 5.0, value=2.0, step=0.5, label="Tamaño del recorte (± grados)")
        with gr.Row():
            start_iso = gr.Textbox(value=datetime.utcnow().strftime("%Y-%m-%d"), label="Inicio (YYYY-MM-DD)")
            hours = gr.Slider(4, 48, value=12, step=1, label="Nº pasos (horas)")
            variable = gr.Dropdown(
                choices=[
                    "Temperatura (°C)",
                    "Precipitación (mm/h)",
                    "Humedad relativa (%)",
                    "Viento (m/s)",
                    "Nubes (fracción)",
                    "Insolación (W/m²)",
                    "Sensación térmica (°C)",
                ],
                value="Temperatura (°C)", label="Variable"
            )
            override = gr.Textbox(label="Fuente OPeNDAP (opcional)", placeholder="URL OPeNDAP si deseas forzar un archivo")
            interval_ms = gr.Number(value=300, label="Intervalo por fotograma (ms)")
        btn = gr.Button("Generar animación", variant="primary")
        status = gr.Textbox(label="Estado")
        anim_file = gr.File(label="Animación generada")
        btn.click(
            fn=generate_animation,
            inputs=[place, lat, lon, start_iso, hours, variable, half_deg, override, interval_ms],
            outputs=[status, anim_file]
        )
    return demo

if __name__ == "__main__":
    build_ui().launch()
