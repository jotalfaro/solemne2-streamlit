"""
Solemne II - Taller de Programación (USS)
Aplicación Web Interactiva: Análisis de Cooperativas de Producción y Trabajo en Chile
Fuente de datos: API REST pública de datos.gob.cl (CKAN DataStore)
"""

import json
import requests
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE LA PÁGINA
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Cooperativas de Trabajo en Chile | Datos Abiertos",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "https://datos.gob.cl/api/3/action/datastore_search"
RESOURCE_ID = "43a46043-4c6a-4d8a-a14d-8c3721d81f1e"


# -----------------------------------------------------------------------------
# 2. EXTRACCIÓN Y LIMPIEZA DE DATOS (API REST -> JSON -> PANDAS)
# -----------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def cargar_datos_api() -> tuple[pd.DataFrame, dict]:
    """
    Realiza una petición GET a la API pública de datos.gob.cl,
    procesa la respuesta JSON y devuelve un DataFrame limpio junto con metadatos.
    """
    parametros = {
        "resource_id": RESOURCE_ID,
        "limit": 1000  # Suficiente para traer los 280 registros en una sola consulta
    }

    respuesta = requests.get(API_URL, params=parametros, timeout=15)
    respuesta.raise_for_status()

    # Uso explícito de la librería json para parsear el texto de la respuesta
    datos_json = json.loads(respuesta.text)

    if not datos_json.get("success"):
        raise ValueError("La API de datos.gob.cl indicó una respuesta fallida.")

    registros = datos_json["result"]["records"]
    total_api = datos_json["result"]["total"]

    df = pd.DataFrame(registros)

    # Limpieza básica de texto (quitar espacios extra y estandarizar nulos)
    columnas_texto = ["Razon Social", "Rubro", "Imp. Economica", "Region", "Situacion", "Estado"]
    for col in columnas_texto:
        if col in df.columns:
            df[col] = df[col].fillna("Sin información").astype(str).str.strip()

    # Eliminar columna técnica interna _id si no aporta al análisis visual
    if "_id" in df.columns:
        df = df.drop(columns=["_id"])

    metadatos = {
        "total_api": total_api,
        "status_code": respuesta.status_code,
        "url_consulta": respuesta.url
    }

    return df, metadatos


# -----------------------------------------------------------------------------
# 3. FUNCIONES DE VISUALIZACIÓN (MATPLOTLIB)
# -----------------------------------------------------------------------------
def grafico_barras_regiones(df_filtrado: pd.DataFrame):
    """Genera un gráfico de barras horizontales con la cantidad de cooperativas por región."""
    conteo = df_filtrado["Region"].value_counts().sort_values(ascending=True)

    fig, ax = plt.subplots(figsize=(8, max(4, len(conteo) * 0.4)))
    barras = ax.barh(conteo.index, conteo.values, color="#1f77b4", edgecolor="#0f4c81")

    ax.set_title("Distribución de Cooperativas por Región", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Cantidad de Cooperativas")
    ax.set_ylabel("Región")
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Etiquetas de valor al final de cada barra
    for barra in barras:
        ancho = barra.get_width()
        ax.text(ancho + 0.5, barra.get_y() + barra.get_height() / 2, f"{int(ancho)}",
                va="center", fontsize=9, fontweight="bold")

    plt.tight_layout()
    return fig


def grafico_torta_categoria(df_filtrado: pd.DataFrame, columna: str, titulo: str):
    """Genera un gráfico de dona con el total al centro y leyenda inferior sin superposiciones."""
    conteo = df_filtrado[columna].value_counts()
    total = conteo.sum()

    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    colores = ["#2ca02c", "#ff7f0e", "#d62728", "#9467bd", "#8c564b"]

    wedges, _ = ax.pie(
        conteo.values,
        startangle=90,
        colors=colores[:len(conteo)],
        wedgeprops={"width": 0.45, "edgecolor": "white"}
    )

    # Total en el centro de la dona
    ax.text(
        0, 0, f"{total}\ntotal",
        ha="center", va="center",
        fontsize=11, fontweight="bold", color="#333333"
    )

    # Leyenda inferior con categoría, cantidad y porcentaje
    etiquetas_leyenda = [
        f"{cat}: {val} ({val / total * 100:.1f}%)"
        for cat, val in zip(conteo.index, conteo.values)
    ]

    ax.legend(
        wedges,
        etiquetas_leyenda,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=1,
        frameon=False,
        fontsize=9.5
    )

    ax.set_title(titulo, fontsize=11, fontweight="bold", pad=10)
    plt.tight_layout()
    return fig


def grafico_cruce_region_imp(df_filtrado: pd.DataFrame):
    """Genera un gráfico de barras apiladas cruzando Región vs Importancia Económica (Top 10)."""
    top_regiones = df_filtrado["Region"].value_counts().head(10).index
    df_top = df_filtrado[df_filtrado["Region"].isin(top_regiones)]

    tabla_cruzada = pd.crosstab(df_top["Region"], df_top["Imp. Economica"])
    tabla_cruzada = tabla_cruzada.loc[tabla_cruzada.sum(axis=1).sort_values(ascending=True).index]

    fig, ax = plt.subplots(figsize=(8.5, 5))
    tabla_cruzada.plot(kind="barh", stacked=True, ax=ax, color=["#6baed6", "#08519c", "#bdd7e7"])

    ax.set_title("Top 10 Regiones según Importancia Económica", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Cantidad de Cooperativas")
    ax.set_ylabel("Región")
    ax.legend(title="Imp. Económica", loc="lower right")
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig


# -----------------------------------------------------------------------------
# 4. INTERFAZ PRINCIPAL DE STREAMLIT
# -----------------------------------------------------------------------------
def main():
    st.title("📊 Cooperativas de Producción y Trabajo en Chile")
    st.markdown(
        "Panel interactivo conectado en tiempo real a la **API REST de datos.gob.cl** "
        "(Departamento de Cooperativas, Ministerio de Economía)."
    )

    # Carga de datos con manejo de errores
    try:
        with st.spinner("Consultando API de datos.gob.cl..."):
            df, meta = cargar_datos_api()
    except Exception as e:
        st.error(f"No se pudieron obtener los datos desde la API: {e}")
        st.stop()

    # -------------------------------------------------------------------------
    # BARRA LATERAL: FILTROS INTERACTIVOS
    # -------------------------------------------------------------------------
    st.sidebar.header("🔎 Filtros de Exploración")

    busqueda = st.sidebar.text_input(
        "Buscar por Razón Social o Rol:",
        placeholder="Ej: FORESTAL, CAMIONES, 300..."
    )

    regiones_disponibles = sorted(df["Region"].unique())
    regiones_sel = st.sidebar.multiselect(
        "Región:",
        options=regiones_disponibles,
        default=regiones_disponibles
    )

    situaciones_disponibles = sorted(df["Situacion"].unique())
    situaciones_sel = st.sidebar.multiselect(
        "Situación:",
        options=situaciones_disponibles,
        default=situaciones_disponibles
    )

    estados_disponibles = sorted(df["Estado"].unique())
    estados_sel = st.sidebar.multiselect(
        "Estado:",
        options=estados_disponibles,
        default=estados_disponibles
    )

    imp_opciones = ["Todas"] + sorted(df["Imp. Economica"].unique())
    imp_sel = st.sidebar.selectbox("Importancia Económica:", options=imp_opciones)

    st.sidebar.markdown("---")
    st.sidebar.caption(f"📡 Estado API: HTTP {meta['status_code']}")
    st.sidebar.caption(f"📦 Total registros en origen: {meta['total_api']}")

    # Aplicar filtros al DataFrame
    df_filtrado = df[
        (df["Region"].isin(regiones_sel)) &
        (df["Situacion"].isin(situaciones_sel)) &
        (df["Estado"].isin(estados_sel))
    ]

    if imp_sel != "Todas":
        df_filtrado = df_filtrado[df_filtrado["Imp. Economica"] == imp_sel]

    if busqueda.strip():
        termino = busqueda.strip()
        df_filtrado = df_filtrado[
            df_filtrado["Razon Social"].str.contains(termino, case=False, na=False) |
            df_filtrado["Rol"].str.contains(termino, case=False, na=False)
        ]

    # Validar que queden datos tras filtrar
    if df_filtrado.empty:
        st.warning("No se encontraron cooperativas con los filtros seleccionados. Ajusta las opciones en la barra lateral.")
        st.stop()

    # -------------------------------------------------------------------------
    # INDICADORES CLAVE (KPIs)
    # -------------------------------------------------------------------------
    total_filtrado = len(df_filtrado)
    porcentaje_del_total = (total_filtrado / len(df)) * 100
    cant_imp_si = (df_filtrado["Imp. Economica"].str.upper() == "SI").sum()
    pct_imp_si = (cant_imp_si / total_filtrado) * 100
    region_top = df_filtrado["Region"].value_counts().idxmax()
    cant_region_top = df_filtrado["Region"].value_counts().max()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Cooperativas Filtradas", f"{total_filtrado}", f"{porcentaje_del_total:.1f}% del total")
    col2.metric("Con Imp. Económica (SI)", f"{cant_imp_si}", f"{pct_imp_si:.1f}% de la selección")
    col3.metric("Regiones Representadas", f"{df_filtrado['Region'].nunique()}")
    col4.metric("Región con Mayor Presencia", region_top, f"{cant_region_top} cooperativas")

    st.markdown("---")

    # -------------------------------------------------------------------------
    # PESTAÑAS DE VISUALIZACIÓN Y ANÁLISIS
    # -------------------------------------------------------------------------
    tab1, tab2, tab3 = st.tabs([
        "📈 Distribución General",
        "🔀 Análisis Cruzado",
        "📋 Explorador de Datos"
    ])

    with tab1:
        st.subheader("Distribución Territorial y Composición")
        c1, c2 = st.columns([1.4, 1])

        with c1:
            fig_reg = grafico_barras_regiones(df_filtrado)
            st.pyplot(fig_reg)

        with c2:
            fig_imp = grafico_torta_categoria(
                df_filtrado, "Imp. Economica", "Proporción según Importancia Económica"
            )
            st.pyplot(fig_imp)

            fig_sit = grafico_torta_categoria(
                df_filtrado, "Situacion", "Proporción según Situación Actual"
            )
            st.pyplot(fig_sit)

    with tab2:
        st.subheader("Cruce de Variables: Región vs. Importancia Económica y Estado")
        fig_cruce = grafico_cruce_region_imp(df_filtrado)
        st.pyplot(fig_cruce)

        st.markdown("#### Tabla de Frecuencias (Región vs. Estado)")
        tabla_estado = pd.crosstab(df_filtrado["Region"], df_filtrado["Estado"], margins=True, margins_name="Total")
        st.dataframe(tabla_estado, use_container_width=True)

    with tab3:
        st.subheader("Listado Detallado de Cooperativas")
        st.dataframe(df_filtrado, use_container_width=True, hide_index=True)

        # Botón para descargar los datos filtrados en CSV
        csv_descarga = df_filtrado.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="⬇️ Descargar selección en CSV",
            data=csv_descarga,
            file_name="cooperativas_trabajo_filtradas.csv",
            mime="text/csv"
        )


if __name__ == "__main__":
    main()
