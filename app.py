# =============================================================================
# app.py — Buscador & Comparador de Productos
# Migración de script de consola a app web con Streamlit.
# Autor: Generado con Claude (Anthropic) para Julian Paez
# =============================================================================

import streamlit as st
import pandas as pd

# ─── CONFIGURACIÓN DE PÁGINA ──────────────────────────────────────────────────
st.set_page_config(
    page_title="Buscador de Productos 🛒",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── CSS PERSONALIZADO ────────────────────────────────────────────────────────
# Tarjetas del comparador, colores de resultado y badge del ganador.
st.markdown("""
<style>
    /* Tarjeta genérica del comparador */
    .card {
        background: #f8f9fa;
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 20px 18px;
        height: 100%;
    }
    /* Tarjeta ganadora (precio total más bajo) */
    .card-winner {
        background: #edfcf2;
        border: 2px solid #28a745;
        border-radius: 12px;
        padding: 20px 18px;
        height: 100%;
    }
    /* Badge "Más económico" */
    .badge-winner {
        background: #28a745;
        color: white;
        font-size: 12px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 20px;
        display: inline-block;
        margin-bottom: 10px;
    }
    /* Badge "Mejor precio/unidad" */
    .badge-ppu {
        background: #007bff;
        color: white;
        font-size: 12px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 20px;
        display: inline-block;
        margin-bottom: 4px;
    }
    /* Precio grande en la tarjeta */
    .price-big {
        font-size: 26px;
        font-weight: 800;
        color: #1a1a1a;
        margin: 6px 0 2px 0;
    }
    .price-ppu {
        font-size: 13px;
        color: #555;
        margin-bottom: 12px;
    }
    /* Línea separadora de sección */
    .section-divider {
        border-top: 2px solid #e9ecef;
        margin: 24px 0 20px 0;
    }
    /* Oculta el menú hamburguesa de Streamlit para verse más limpio */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ─── CARGA Y LIMPIEZA DE DATOS ────────────────────────────────────────────────
@st.cache_data(show_spinner="Cargando base de datos de productos…")
def cargar_datos() -> tuple[pd.DataFrame | None, str | None]:
    """
    Lee el Excel desde la raíz del repositorio (ruta relativa).
    Devuelve (DataFrame, None) si todo va bien,
    o (None, mensaje_de_error) si algo explota.
    """
    try:
        df = pd.read_excel("productos.xlsx", engine="openpyxl")
    except FileNotFoundError:
        return None, (
            "No se encontró el archivo **productos.xlsx**. "
            "Asegúrate de que esté en la raíz del repositorio junto a **app.py**."
        )
    except Exception as exc:
        return None, f"Error al leer el archivo Excel: `{exc}`"

    # Limpieza general de columnas
    df.columns = df.columns.str.strip()

    # Columnas de texto: eliminar espacios sobrantes y normalizar a mayúsculas
    str_cols = [
        "CATEGORIA", "SUBCATEGORIA", "NOMBRE DE PRODUCTO",
        "MARCA", "PRESENTACIÓN (empaque)", "UNIDAD",
    ]
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Forzar tipos numéricos donde importa
    df["Precio Total"] = pd.to_numeric(df["Precio Total"], errors="coerce")
    df["CANTIDAD"]     = pd.to_numeric(df["CANTIDAD"],     errors="coerce")

    # Columna auxiliar: precio por unidad base ($/g, $/ml, $/unidad)
    # Útil para el comparador. Evitamos división por cero.
    df["_precio_x_unidad"] = df.apply(
        lambda r: r["Precio Total"] / r["CANTIDAD"]
        if pd.notna(r["CANTIDAD"]) and r["CANTIDAD"] > 0
        else None,
        axis=1,
    )

    return df, None


# ─── HELPERS ─────────────────────────────────────────────────────────────────
def fmt_precio(valor: float) -> str:
    """Formatea un float como precio colombiano: $36.167,67"""
    if pd.isna(valor):
        return "N/D"
    return f"${valor:,.2f}"


def fmt_ppu(valor: float, unidad: str) -> str:
    """Formatea el precio por unidad con su etiqueta."""
    if valor is None or pd.isna(valor):
        return "N/D"
    # Extraemos solo la abreviatura (g, ml, Unidad)
    abrev = unidad.split("(")[0].strip() if "(" in unidad else unidad
    return f"${valor:,.4f} / {abrev}"


def unique_sorted(series: pd.Series) -> list:
    """Valores únicos no nulos, ordenados y sin duplicados de espaciado."""
    return sorted(series.dropna().unique().tolist())


# ─── APP PRINCIPAL ────────────────────────────────────────────────────────────
def main():
    # Encabezado
    st.title("🛒 Buscador de Productos")
    st.caption("Base de datos de insumos del casino · Filtros en cascada + comparador de precios")

    # Carga de datos
    df, error = cargar_datos()

    if error:
        st.error(f"💥 {error}")
        st.stop()

    # ── TABS PRINCIPALES ──────────────────────────────────────────────────────
    tab_buscador, tab_comparador = st.tabs(["🔍 Buscador", "⚖️ Comparador"])

    # =========================================================================
    # TAB 1 — BUSCADOR (Embudo de filtros en cascada)
    # =========================================================================
    with tab_buscador:
        st.subheader("Encuentra el precio de un producto")
        st.markdown(
            "Selecciona cada filtro de arriba hacia abajo. "
            "Las opciones se van reduciendo automáticamente según tu elección anterior."
        )
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        df_f = df.copy()

        # ── FILA 1: Categoría + Subcategoría ─────────────────────────────────
        c1, c2 = st.columns(2)

        with c1:
            categorias = unique_sorted(df_f["CATEGORIA"])
            cat = st.selectbox("**1️⃣ Categoría**", categorias)
            df_f = df_f[df_f["CATEGORIA"] == cat]

        with c2:
            subcats = unique_sorted(df_f["SUBCATEGORIA"])
            subcat = st.selectbox("**2️⃣ Subcategoría**", subcats)
            df_f = df_f[df_f["SUBCATEGORIA"] == subcat]

        # ── FILA 2: Producto + Marca ──────────────────────────────────────────
        c3, c4 = st.columns(2)

        with c3:
            productos = unique_sorted(df_f["NOMBRE DE PRODUCTO"])
            prod = st.selectbox("**3️⃣ Producto**", productos)
            df_f = df_f[df_f["NOMBRE DE PRODUCTO"] == prod]

        with c4:
            marcas = unique_sorted(df_f["MARCA"])
            # Si solo hay una opción, la mostramos deshabilitada (sin hacer elegir al usuario)
            if len(marcas) == 1:
                marca = marcas[0]
                st.selectbox("**4️⃣ Marca**", marcas, disabled=True)
            else:
                marca = st.selectbox("**4️⃣ Marca**", marcas)
            df_f = df_f[df_f["MARCA"] == marca]

        # ── FILA 3: Presentación + Cantidad ──────────────────────────────────
        c5, c6 = st.columns(2)

        with c5:
            presentaciones = unique_sorted(df_f["PRESENTACIÓN (empaque)"])
            if len(presentaciones) == 1:
                pres = presentaciones[0]
                st.selectbox("**5️⃣ Presentación**", presentaciones, disabled=True)
            else:
                pres = st.selectbox("**5️⃣ Presentación**", presentaciones)
            df_f = df_f[df_f["PRESENTACIÓN (empaque)"] == pres]

        with c6:
            # Mostramos CANTIDAD + UNIDAD juntos para que sea legible
            df_f["_cant_label"] = (
                df_f["CANTIDAD"].astype(str) + " " + df_f["UNIDAD"]
            )
            cant_labels = unique_sorted(df_f["_cant_label"])
            if len(cant_labels) == 1:
                cant_label = cant_labels[0]
                st.selectbox("**6️⃣ Cantidad**", cant_labels, disabled=True)
            else:
                cant_label = st.selectbox("**6️⃣ Cantidad**", cant_labels)
            df_f = df_f[df_f["_cant_label"] == cant_label]

        # ── RESULTADO ─────────────────────────────────────────────────────────
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        cols_mostrar = [
            "CATEGORIA", "SUBCATEGORIA", "NOMBRE DE PRODUCTO",
            "MARCA", "PRESENTACIÓN (empaque)", "CANTIDAD", "UNIDAD",
            "PRECIO BASE", "IVA", "Precio Total",
        ]
        resultados = (
            df_f[[c for c in cols_mostrar if c in df_f.columns]]
            .drop_duplicates()
            .reset_index(drop=True)
        )

        if resultados.empty:
            st.warning("⚠️ Sin resultados para esa combinación. Revisa los filtros.")
        else:
            for _, row in resultados.iterrows():
                iva_pct = int(row["IVA"] * 100) if pd.notna(row.get("IVA")) else 0
                ppu = (
                    row["Precio Total"] / row["CANTIDAD"]
                    if pd.notna(row["CANTIDAD"]) and row["CANTIDAD"] > 0
                    else None
                )

                # Tarjeta de resultado con st.container y columns
                with st.container(border=True):
                    rc1, rc2 = st.columns([3, 1])
                    with rc1:
                        st.markdown(f"### 📦 {row['NOMBRE DE PRODUCTO']}")
                        st.markdown(
                            f"**Categoría:** {row['CATEGORIA']} › {row.get('SUBCATEGORIA', '')}  \n"
                            f"**Marca:** {row['MARCA']}  \n"
                            f"**Presentación:** {row['PRESENTACIÓN (empaque)']}  \n"
                            f"**Cantidad:** {int(row['CANTIDAD'])} {row['UNIDAD']}"
                        )
                    with rc2:
                        st.metric(
                            label="💵 Precio Total",
                            value=fmt_precio(row["Precio Total"]),
                        )
                        st.caption(
                            f"Base: {fmt_precio(row.get('PRECIO BASE'))} + IVA {iva_pct}%"
                        )
                        if ppu:
                            abrev = row["UNIDAD"].split("(")[0].strip()
                            st.caption(f"≈ {fmt_precio(ppu)} / {abrev}")

    # =========================================================================
    # TAB 2 — COMPARADOR DE PRODUCTOS
    # =========================================================================
    with tab_comparador:
        st.subheader("Compara productos lado a lado")
        st.markdown(
            "Selecciona **2 o más variantes** para ver sus precios en paralelo. "
            "Se destacará automáticamente la opción más económica."
        )
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        # Construimos una etiqueta legible para cada variante única del catálogo
        df_comp = df.copy()
        df_comp["_label"] = df_comp.apply(
            lambda r: (
                f"{r['NOMBRE DE PRODUCTO']}  ·  {r['MARCA']}  ·  "
                f"{r['PRESENTACIÓN (empaque)']}  ·  "
                f"{int(r['CANTIDAD']) if pd.notna(r['CANTIDAD']) else '?'} {r['UNIDAD']}"
            ),
            axis=1,
        )

        # Multiselect con todas las variantes disponibles
        todas_labels = sorted(df_comp["_label"].unique().tolist())
        seleccionados = st.multiselect(
            "Selecciona los productos a comparar:",
            options=todas_labels,
            placeholder="Busca y elige productos…",
            max_selections=6,
        )

        if len(seleccionados) < 2:
            st.info("💡 Selecciona al menos **2 productos** para activar el comparador.")
        else:
            # Filtramos el df a las variantes seleccionadas (una fila por label)
            df_sel = (
                df_comp[df_comp["_label"].isin(seleccionados)]
                .drop_duplicates(subset="_label")
                .reset_index(drop=True)
            )

            # ── Determinamos ganadores ────────────────────────────────────────
            idx_precio_min = df_sel["Precio Total"].idxmin()       # Menor precio total
            idx_ppu_min    = df_sel["_precio_x_unidad"].idxmin()   # Menor precio/unidad

            # ── Renderizamos tarjetas en columnas ─────────────────────────────
            cols = st.columns(len(df_sel))

            for col, (idx, row) in zip(cols, df_sel.iterrows()):
                es_mas_barato = idx == idx_precio_min
                es_mejor_ppu  = idx == idx_ppu_min
                css_clase     = "card-winner" if es_mas_barato else "card"

                with col:
                    # Badge de ganadores
                    badges_html = ""
                    if es_mas_barato:
                        badges_html += '<span class="badge-winner">🏆 Más económico</span><br>'
                    if es_mejor_ppu and idx != idx_precio_min:
                        # Solo mostramos el badge PPU si es diferente al ganador total
                        badges_html += '<span class="badge-ppu">📉 Mejor precio relativo</span><br>'
                    elif es_mejor_ppu and es_mas_barato:
                        badges_html += '<span class="badge-ppu">📉 Mejor precio/unidad</span><br>'

                    abrev = row["UNIDAD"].split("(")[0].strip()
                    ppu_val = row["_precio_x_unidad"]
                    ppu_str = fmt_ppu(ppu_val, row["UNIDAD"])

                    card_html = f"""
                    <div class="{css_clase}">
                        {badges_html}
                        <strong style="font-size:15px">{row['NOMBRE DE PRODUCTO']}</strong><br>
                        <span style="color:#555;font-size:13px">{row['CATEGORIA']} › {row.get('SUBCATEGORIA','')}</span>
                        <hr style="margin:10px 0;border-color:#ddd">
                        <table style="width:100%;font-size:13px;border-collapse:collapse">
                            <tr>
                                <td style="color:#888;padding:2px 0">Marca</td>
                                <td style="text-align:right;font-weight:600">{row['MARCA']}</td>
                            </tr>
                            <tr>
                                <td style="color:#888;padding:2px 0">Presentación</td>
                                <td style="text-align:right;font-weight:600">{row['PRESENTACIÓN (empaque)']}</td>
                            </tr>
                            <tr>
                                <td style="color:#888;padding:2px 0">Cantidad</td>
                                <td style="text-align:right;font-weight:600">{int(row['CANTIDAD']) if pd.notna(row['CANTIDAD']) else '?'} {row['UNIDAD']}</td>
                            </tr>
                        </table>
                        <div class="price-big">{fmt_precio(row['Precio Total'])}</div>
                        <div class="price-ppu">≈ {ppu_str}</div>
                    </div>
                    """
                    st.markdown(card_html, unsafe_allow_html=True)

            # ── Tabla resumen comparativa ─────────────────────────────────────
            st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
            st.markdown("#### Tabla resumen")

            tabla = df_sel[[
                "NOMBRE DE PRODUCTO", "MARCA",
                "PRESENTACIÓN (empaque)", "CANTIDAD", "UNIDAD",
                "Precio Total", "_precio_x_unidad",
            ]].copy()

            tabla.columns = [
                "Producto", "Marca",
                "Presentación", "Cantidad", "Unidad",
                "Precio Total ($)", "Precio / Unidad ($)",
            ]
            tabla["Precio Total ($)"]    = tabla["Precio Total ($)"].apply(fmt_precio)
            tabla["Precio / Unidad ($)"] = tabla["Precio / Unidad ($)"].apply(
                lambda v: f"${v:,.5f}" if pd.notna(v) else "N/D"
            )
            tabla["Cantidad"] = tabla["Cantidad"].apply(
                lambda v: int(v) if pd.notna(v) else v
            )

            st.dataframe(tabla, use_container_width=True, hide_index=True)


# ─── ENTRY POINT ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()
