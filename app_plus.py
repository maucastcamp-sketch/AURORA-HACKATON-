import gradio as gr
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

from ext_prob.services.probability import ensemble_fields, compute_probabilities, extract_point_stats, confidence_score
from ext_prob.services import db
from ext_prob.nasa.cmr import search_collections
from ext_prob.nasa.opendap_loader import open_dataset_stub
from ext_prob.nasa.giovanni import deep_link_giovanni
from ext_prob.nasa.hydro_timeseries import get_hydrology_timeseries

db.init_db()

GRID_SHAPE = (16,16)
LATS = np.linspace(-90, 90, GRID_SHAPE[0])
LONS = np.linspace(-180, 180, GRID_SHAPE[1])

def latlon_to_idx(lat, lon):
    lat_idx = int(np.clip(np.searchsorted(LATS, lat), 0, GRID_SHAPE[0]-1))
    lon_idx = int(np.clip(np.searchsorted(LONS, lon), 0, GRID_SHAPE[1]-1))
    return lat_idx, lon_idx

def run_prediction(lat:float, lon:float, lead:int, threshold:float, ensemble_n:int=20):
    ens = ensemble_fields(n=ensemble_n, grid_shape=GRID_SHAPE, lead=lead, seed=123)
    stats_map = compute_probabilities(ens, threshold=threshold)
    lat_idx, lon_idx = latlon_to_idx(lat, lon)
    point = extract_point_stats(ens, lat_idx, lon_idx, threshold=threshold)
    score = confidence_score(stats_map["std"])

    figs = []
    titles = ["Media (0–1, lead)", "Incertidumbre (std)", f"Prob(T > {threshold:.2f})"]
    data_list = [stats_map["mean"], stats_map["std"], stats_map["p_gt"]]
    for data, title in zip(data_list, titles):
        fig, ax = plt.subplots(figsize=(5,4))
        im = ax.imshow(data, origin='lower', aspect='equal')
        ax.scatter(lon_idx, lat_idx, marker='x', s=50, lw=2)
        ax.set_title(title)
        fig.colorbar(im, ax=ax)
        figs.append(fig)

    fig_hist, axh = plt.subplots(figsize=(5,3))
    axh.hist(point["series"], bins=12)
    axh.axvline(point["p10"], linestyle="--")
    axh.axvline(point["p90"], linestyle="--")
    axh.set_title("Distribución puntual (IC 90%)")
    figs.append(fig_hist)

    ts = datetime.utcnow().isoformat()
    db.log_prediction(ts, lat, lon, int(lead), float(threshold), int(ensemble_n),
                    float(point["mean"]), float(point["std"]), float(point["p_gt"]), float(score))

    text_out = f"Lat={lat:.4f}, Lon={lon:.4f}, lead={lead} → mean={point['mean']:.3f}, std={point['std']:.3f}, p(T>{threshold:.2f})={point['p_gt']:.2%}, score={score:.2f}"
    return text_out, figs[0], figs[1], figs[2], figs[3]

def list_cmr(keyword, west, south, east, north):
    bbox = [west, south, east, north]
    cols = search_collections(keyword, bbox=bbox)
    lines = [f"- **{c['short_name']}** — {c['title']} ({c['provider']})\n  OPeNDAP: {c['opendap_url']}" for c in cols]
    return "\n".join(lines)

def opendap_preview(url):
    ds = open_dataset_stub(url)
    return ds.to_dataframe().head().to_string()

def giovanni_link(west, south, east, north):
    return deep_link_giovanni([west, south, east, north])

def hydro_series(lat, lon):
    s = get_hydrology_timeseries(lat, lon)
    fig, ax = plt.subplots(figsize=(5,3))
    ax.plot(s["t"], s["values"])
    ax.set_title("Hydrology Time Series (demo)")
    return fig

def build_ui():
    with gr.Blocks() as demo:
        gr.Markdown("# Extensión de Probabilidad/Uncertidumbre — *no modifica tu app original*")

        with gr.Row():
            lat = gr.Number(label="Latitud", value=19.4326)
            lon = gr.Number(label="Longitud", value=-99.1332)
            lead = gr.Slider(0, 10, value=0, step=1, label="Lead (paso de tiempo)")
            thr = gr.Slider(0.0, 1.0, value=0.7, step=0.01, label="Umbral (0–1)")
            ensn = gr.Slider(5, 100, value=30, step=1, label="Tamaño de ensamble (N)")

        btn = gr.Button("Predecir (probabilístico)")
        text = gr.Textbox(label="Salida puntual", interactive=False)

        with gr.Row():
            mean_plot = gr.Plot(label="Mapa media")
            std_plot = gr.Plot(label="Mapa incertidumbre")
        with gr.Row():
            pgt_plot = gr.Plot(label="Mapa prob. excedencia")
            hist_plot = gr.Plot(label="Histograma puntual")

        btn.click(run_prediction, inputs=[lat, lon, lead, thr, ensn], outputs=[text, mean_plot, std_plot, pgt_plot, hist_plot])

        gr.Markdown("## Recursos NASA/INPE")
        with gr.Row():
            kw = gr.Textbox(label="Búsqueda CMR keyword", value="temperature")
            west = gr.Number(label="W", value=-110)
            south = gr.Number(label="S", value=10)
            east = gr.Number(label="E", value=-80)
            north = gr.Number(label="N", value=30)
        out_cmr = gr.Markdown()
        gr.Button("Buscar en CMR (demo)").click(list_cmr, inputs=[kw, west, south, east, north], outputs=out_cmr)

        with gr.Row():
            op_url = gr.Textbox(label="OPeNDAP URL (demo)", value="https://example-opendap/merra2")
            out_op = gr.Textbox(label="Preview dataset")
        gr.Button("Abrir OPeNDAP (demo)").click(opendap_preview, inputs=op_url, outputs=out_op)

        with gr.Row():
            out_gio = gr.Textbox(label="Link a Giovanni (demo)")
        gr.Button("Crear enlace Giovanni").click(giovanni_link, inputs=[west, south, east, north], outputs=out_gio)

        with gr.Row():
            lat_h = gr.Number(label="Lat (hydro)", value=19.4326)
            lon_h = gr.Number(label="Lon (hydro)", value=-99.1332)
            fig_h = gr.Plot(label="Serie hidrológica (demo)")
        gr.Button("Serie Hydrology (demo)").click(hydro_series, inputs=[lat_h, lon_h], outputs=fig_h)
    return demo

if __name__ == "__main__":
    build_ui().launch()
