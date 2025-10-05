
# -*- coding: utf-8 -*-
"""
Aurora — Barra de variables (ADD-ON)
------------------------------------
Este módulo SOLO AGREGA una interfaz auxiliar con una barra de variables
sin modificar ningún archivo existente del proyecto original.

Cómo ejecutarlo:
    python app_variables_extension.py

Requisitos: gradio
    pip install gradio
"""

import gradio as gr

# Mapeo de categorías → variables → unidades posibles
VARIABLES_MAP = {
    "ATMOSFERA": {
        "Espesor óptico de aerosol (AOD)": ["adimensional"],
        "Lluvia": ["mm/h", "mm/día"],
        "Vapor de agua (precipitable)": ["mm", "kg/m²"],
    },
    "ENERGIA": {
        "Anomalía de la temperatura global": ["°C"],
        "Insolación solar": ["W/m²", "kWh/m²/día"],
        "Radiación neta": ["W/m²"],
    },
    "TIERRA": {
        "Temperatura media de la superficie": ["°C"],
        "Albedo": ["%"],
        "Incendios activos": ["conteo", "conteo/km²"],
    },
    "VIDA": {
        "Índice de vegetación (NDVI)": ["adimensional"],
        "Productividad primaria neta (NPP)": ["gC/m²/día", "gC/m²/mes"],
        "Población": ["personas/km²"],
    },
    "OCEANO": {
        "Concentración de clorofila": ["mg/m³"],
        "Temperatura de la superficie del mar — MODIS": ["°C"],
        "Temperatura media de la superficie del mar — AVHRR": ["°C"],
    },
}

def variables_por_categoria(cat):
    if not cat:
        return gr.update(choices=[], value=None, interactive=False)
    choices = list(VARIABLES_MAP.get(cat, {}).keys())
    return gr.update(choices=choices, value=(choices[0] if choices else None), interactive=True)

def unidades_por_variable(cat, var):
    if not cat or not var:
        return gr.update(choices=[], value=None, interactive=False)
    units = VARIABLES_MAP.get(cat, {}).get(var, [])
    return gr.update(choices=units, value=(units[0] if units else None), interactive=True)

def resumen(cat, var, unit):
    if not cat:
        return "Selecciona una categoría."
    if not var:
        return f"Categoría: {cat}. Selecciona una variable."
    if not unit:
        return f"Categoría: {cat} | Variable: {var}. Selecciona unidades."
    return f"Categoría: {cat} | Variable: {var} | Unidades: {unit}"

with gr.Blocks(title="Aurora — Barra de variables (add-on)") as demo:
    gr.Markdown(
        """
        # Barra de variables (add-on)
        **Nota:** Esto *solo* añade una barra de selección de variables/unidades.  
        No elimina ni modifica ningún archivo del proyecto original.
        """
    )
    with gr.Row():
        categoria = gr.Dropdown(
            label="Categoría",
            choices=list(VARIABLES_MAP.keys()),
            value=None,
            interactive=True,
        )
        variable = gr.Dropdown(
            label="Variable",
            choices=[],
            value=None,
            interactive=False,
        )
        unidades = gr.Dropdown(
            label="Unidades",
            choices=[],
            value=None,
            interactive=False,
        )

    salida = gr.Textbox(label="Resumen", interactive=False)

    # Encadenar dependencias
    categoria.change(variables_por_categoria, inputs=[categoria], outputs=[variable])
    variable.change(unidades_por_variable, inputs=[categoria, variable], outputs=[unidades])

    # Mostrar resumen automático cuando cambian los 3
    categoria.change(resumen, inputs=[categoria, variable, unidades], outputs=[salida])
    variable.change(resumen, inputs=[categoria, variable, unidades], outputs=[salida])
    unidades.change(resumen, inputs=[categoria, variable, unidades], outputs=[salida])

    gr.Markdown(
        """
        ## Instrucciones rápidas
        1. Instala dependencias si hace falta: `pip install gradio`  
        2. Ejecuta: `python app_variables_extension.py`  
        3. Abre el enlace local que te muestre la terminal.
        """
    )

if __name__ == "__main__":
    demo.launch()
