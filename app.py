import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go

# ==========================================
# 1. CONFIGURACIÓN Y ESTILOS
# ==========================================
st.set_page_config(page_title="Monitoreo Incendios Forestales", layout="wide")

# CSS personalizado para estética minimalista de alto contraste
st.markdown("""
    <style>
    .stApp { background-color: #121212; color: #FFFFFF; }
    .kpi-card {
        background-color: #1E1E1E; padding: 20px; border-radius: 8px; 
        border-left: 5px solid #FF4B4B; text-align: center;
    }
    .kpi-value { font-size: 2rem; font-weight: bold; color: #FFFFFF; }
    .kpi-label { font-size: 1rem; color: #B0B0B0; }
    </style>
""", unsafe_allow_html=True)

# Paleta de colores base
COLOR_ACCENT = "#FF4B4B"  # Rojo/Naranja Neón para incendios/focos
COLOR_SECONDARY = "#00D4FF" # Cyan/Azul claro para contraste

# ==========================================
# 2. CONEXIÓN A SQLITE Y EXTRACCIÓN
# ==========================================
@st.cache_data
def load_data():
    conn = sqlite3.connect('incendios.db')
    
    # Hechos Focos de Calor
    query_focos = """
        SELECT a.año, m.mes, m.mes_num, j.jurisdicción, f.focos_calor 
        FROM Hechos_focos_calor f
        JOIN dim_año a ON f.año = a.año
        JOIN dim_mes m ON f.ID_mes = m.ID_mes
        JOIN dim_jurisdiccion j ON f.ID_jurisdiccion = j.ID_jurisdiccion
    """
    df_focos = pd.read_sql(query_focos, conn)
    
    # Hechos Incendios y Superficie
    query_superficie = """
        SELECT a.año, j.jurisdicción, s.cantidad_incendios, s.hectáreas 
        FROM Hechos_incendios_superficie s
        JOIN dim_año a ON s.año = a.año
        JOIN dim_jurisdiccion j ON s.ID_jurisdiccion = j.ID_jurisdiccion
    """
    df_superficie = pd.read_sql(query_superficie, conn)
    
    # Hechos Incendios por Mes (País)
    query_mes = """
        SELECT a.año, m.mes, m.mes_num, i.cantidad_incendios 
        FROM Hechos_incendios_mes i
        JOIN dim_año a ON i.año = a.año
        JOIN dim_mes m ON i.ID_mes = m.ID_mes
    """
    df_mes = pd.read_sql(query_mes, conn)
    
    # Hechos Incendios por Región
    query_region = """
        SELECT a.año, r.región, i.cantidad_incendios 
        FROM Hechos_incendios_region i
        JOIN dim_año a ON i.año = a.año
        JOIN dim_region r ON i.ID_region = r.ID_region
    """
    df_region = pd.read_sql(query_region, conn)
    
    conn.close()
    return df_focos, df_superficie, df_mes, df_region

df_focos, df_superficie, df_mes, df_region = load_data()

# ==========================================
# 3. NAVEGACIÓN Y FILTROS GLOBALES
# ==========================================
st.title("🔥 Monitoreo: Focos de Calor e Incendios en Argentina (2015–2026)")
st.markdown("Panorama temporal, concentración territorial, severidad y auditoría de fuentes.")

# Pestañas principales
tab1, tab2, tab3 = st.tabs([
    "Panorama Temporal y Estacionalidad", 
    "Concentración Territorial y Severidad", 
    "Dinámica Regional y Auditoría"
])

# Filtro en el sidebar
with st.sidebar:
    st.header("Filtros")
    anios_disponibles = sorted(df_focos['año'].unique().tolist())
    anios_seleccionados = st.multiselect("Año", anios_disponibles, default=anios_disponibles)

# Aplicar filtro a los dataframes
df_focos_filtered = df_focos[df_focos['año'].isin(anios_seleccionados)]
df_superficie_filtered = df_superficie[df_superficie['año'].isin(anios_seleccionados)]
df_mes_filtered = df_mes[df_mes['año'].isin(anios_seleccionados)]
df_region_filtered = df_region[df_region['año'].isin(anios_seleccionados)]

# Funciones auxiliares para KPIs
def render_kpi(label, value, format_str="{:,.0f}"):
    val_str = format_str.format(value).replace(',', '.')
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{val_str}</div>
        </div>
    """, unsafe_allow_html=True)

# ==========================================
# PESTAÑA 1: PANORAMA TEMPORAL Y ESTACIONALIDAD
# ==========================================
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        render_kpi("Total Focos", df_focos_filtered['focos_calor'].sum())
    with col2:
        render_kpi("Total Incendios (Mes)", df_mes_filtered['cantidad_incendios'].sum())
    
    st.write("---")
    
    # P1: Evolución Anual de Focos (Columnas)
    df_p1 = df_focos_filtered.groupby('año', as_index=False)['focos_calor'].sum()
    # Resaltar picos 2020 y 2022
    df_p1['color'] = df_p1['año'].apply(lambda x: COLOR_ACCENT if x in [2020, 2022] else '#444444')
    
    fig_p1 = px.bar(df_p1, x='año', y='focos_calor', 
                    title="Total Focos por Año (2026 parcial)",
                    template="plotly_dark")
    fig_p1.update_traces(marker_color=df_p1['color'])
    fig_p1.update_layout(xaxis_type='category')
    
    # P2: Estacionalidad Mensual (Rango fijo 2017-2025)
    df_focos_est = df_focos[(df_focos['año'] >= 2017) & (df_focos['año'] <= 2025)]
    df_mes_est = df_mes[(df_mes['año'] >= 2017) & (df_mes['año'] <= 2025)]
    
    focos_mes = df_focos_est.groupby(['mes_num', 'mes'])['focos_calor'].sum().reset_index()
    focos_mes['% Focos'] = focos_mes['focos_calor'] / focos_mes['focos_calor'].sum() * 100
    
    incendios_mes = df_mes_est.groupby(['mes_num', 'mes'])['cantidad_incendios'].sum().reset_index()
    incendios_mes['% Incendios'] = incendios_mes['cantidad_incendios'] / incendios_mes['cantidad_incendios'].sum() * 100
    
    fig_p2 = go.Figure()
    fig_p2.add_trace(go.Scatter(x=focos_mes['mes'], y=focos_mes['% Focos'], mode='lines', name='% Focos sobre Total', line=dict(color=COLOR_SECONDARY, width=3)))
    fig_p2.add_trace(go.Scatter(x=incendios_mes['mes'], y=incendios_mes['% Incendios'], mode='lines', name='% Incendios Mes sobre Total', line=dict(color=COLOR_ACCENT, width=3)))
    fig_p2.update_layout(title="Estacionalidad Mensual (Comparación 2017-2025)", template="plotly_dark", yaxis_title="%")
    
    col_c1, col_c2 = st.columns(2)
    col_c1.plotly_chart(fig_p1, use_container_width=True)
    col_c2.plotly_chart(fig_p2, use_container_width=True)

# ==========================================
# PESTAÑA 2: CONCENTRACIÓN TERRITORIAL Y SEVERIDAD
# ==========================================
with tab2:
    col1, col2, col3 = st.columns(3)
    with col1:
        render_kpi("Total Focos", df_focos_filtered['focos_calor'].sum())
    with col2:
        render_kpi("Total Incendios (Superficie)", df_superficie_filtered['cantidad_incendios'].sum())
    with col3:
        render_kpi("Total Hectáreas", df_superficie_filtered['hectáreas'].sum())
        
    st.write("---")
    
    # P3: Ranking Territorial
    df_p3 = df_focos_filtered.groupby('jurisdicción', as_index=False)['focos_calor'].sum().sort_values('focos_calor', ascending=True)
    fig_p3 = px.bar(df_p3, y='jurisdicción', x='focos_calor', orientation='h', title="Total Focos por Jurisdicción", template="plotly_dark")
    fig_p3.update_traces(marker_color=COLOR_ACCENT)
    
    # P4: Severidad y Dispersión
    # Severidad: Hectáreas / Incendios, descartando nulos en hectáreas
    df_p4_valid = df_superficie_filtered.dropna(subset=['hectáreas', 'cantidad_incendios'])
    df_p4 = df_p4_valid.groupby('jurisdicción').agg({
        'cantidad_incendios': 'sum',
        'hectáreas': 'sum'
    }).reset_index()
    df_p4['Severidad'] = df_p4['hectáreas'] / df_p4['cantidad_incendios']
    
    fig_p4 = px.scatter(df_p4, x='cantidad_incendios', y='hectáreas', size='Severidad', color='jurisdicción', 
                        title="Dispersión de Incendios vs. Hectáreas (Burbuja = Severidad)", template="plotly_dark",
                        color_discrete_sequence=px.colors.qualitative.Plotly)
    
    col_c1, col_c2 = st.columns(2)
    col_c1.plotly_chart(fig_p3, use_container_width=True)
    col_c2.plotly_chart(fig_p4, use_container_width=True)
    
    # Tabla Detalle P4B
    st.subheader("Detalle por Jurisdicción (Severidad)")
    df_s_nulos = df_superficie_filtered[df_superficie_filtered['hectáreas'].isnull()].groupby('jurisdicción').size().reset_index(name='Años s/d Hectáreas')
    df_tabla_p4 = pd.merge(df_p4, df_s_nulos, on='jurisdicción', how='left').fillna({'Años s/d Hectáreas': 0})
    
    # Unir con Focos
    df_p3_desc = df_p3.sort_values('focos_calor', ascending=False)
    df_p3_desc['% Focos'] = (df_p3_desc['focos_calor'] / df_p3_desc['focos_calor'].sum() * 100).round(2).astype(str) + '%'
    df_tabla_final = pd.merge(df_tabla_p4, df_p3_desc[['jurisdicción', '% Focos']], on='jurisdicción', how='left')
    
    st.dataframe(df_tabla_final.style.format({
        'cantidad_incendios': "{:,.0f}", 'hectáreas': "{:,.2f}", 'Severidad': "{:,.2f}", 'Años s/d Hectáreas': "{:.0f}"
    }), use_container_width=True)

# ==========================================
# PESTAÑA 3: DINÁMICA REGIONAL Y AUDITORÍA
# ==========================================
with tab3:
    # La matriz y gráficos aquí no se filtran por año según la directiva para conservar la vista histórica
    col1, col2 = st.columns(2)
    with col1:
        render_kpi("Total Incendios (Región)", df_region['cantidad_incendios'].sum())
    with col2:
        render_kpi("% Incendios", 100) # KPI Fijo representativo del 100% total
    
    st.write("---")
    
    # P5: Dinámica Regional
    df_p5 = df_region.groupby('región', as_index=False)['cantidad_incendios'].sum().sort_values('cantidad_incendios', ascending=True)
    fig_p5 = px.bar(df_p5, y='región', x='cantidad_incendios', orientation='h', title="Total Incendios por Región", template="plotly_dark")
    fig_p5.update_traces(marker_color=COLOR_SECONDARY)
    st.plotly_chart(fig_p5, use_container_width=True)
    
    # P6: Matriz de Auditoría Anual
    st.subheader("Auditoría de Fuentes y Cobertura (Por Año)")
    
    df_audit_focos = df_focos.groupby('año').agg(Total_Focos=('focos_calor', 'sum'), Meses_Focos=('mes', 'nunique')).reset_index()
    df_audit_sup = df_superficie.groupby('año').agg(
        Total_Incendios_Sup=('cantidad_incendios', 'sum'),
        Total_Hectareas=('hectáreas', 'sum'),
        SD_Incendios=('cantidad_incendios', lambda x: x.isnull().sum()),
        SD_Hectareas=('hectáreas', lambda x: x.isnull().sum())
    ).reset_index()
    df_audit_mes = df_mes.groupby('año').agg(Total_Incendios_Mes=('cantidad_incendios', 'sum'), Meses_Incend=('mes', 'nunique')).reset_index()
    df_audit_reg = df_region.groupby('año').agg(Total_Incendios_Reg=('cantidad_incendios', 'sum')).reset_index()
    
    # Consolidar matriz
    df_matriz = df_audit_focos.merge(df_audit_sup, on='año', how='outer') \
                              .merge(df_audit_mes, on='año', how='outer') \
                              .merge(df_audit_reg, on='año', how='outer').fillna(0)
    
    df_matriz['Dif. Incendios (Mes vs Sup)'] = df_matriz['Total_Incendios_Mes'] - df_matriz['Total_Incendios_Sup']
    df_matriz.sort_values('año', inplace=True)
    
    # Formatear matriz y aplicar formato condicional
    st.dataframe(df_matriz.style.format(precision=0).background_gradient(
        subset=['Dif. Incendios (Mes vs Sup)', 'SD_Incendios', 'SD_Hectareas'], cmap='Reds'
    ), use_container_width=True)
    
    st.info('**Gobernanza de Datos:** "s/d" (NULL) no es cero: indica ausencia de dato. Las diferencias marcadas (como la de 2023 por 8 incendios) responden directamente a jurisdicciones con registros en nulo en la vista de superficie.')