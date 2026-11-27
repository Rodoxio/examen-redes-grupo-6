# =====================================================================
# Dashboard · Examen Aprendizaje no supervisado · Grupo 6
# Red de co-inversion del capital de riesgo (Crunchbase 2015)
# Lee los CSV precalculados en data/ (los genera la seccion 10 del notebook)
# =====================================================================
import numpy as np
import pandas as pd
import networkx as nx
import plotly.express as px
import plotly.graph_objects as go
import json
import streamlit as st

st.set_page_config(page_title="Red de co-inversión VC · Grupo 6", page_icon="🕸️", layout="wide")

# ---------- Paleta inspirada en plataformas de datos de startups (azul electrico + azul marino) ----------
# El naranjo queda reservado SIEMPRE para "puente / cruza comunidades", igual que en el notebook
AZUL = "#146AFF"
MARINO = "#0B1F3A"
NARANJO = "#F29400"
GRIS = "#5B6B7F"
NIEBLA = "#C7D2E2"
FONDO = "#F4F7FB"
PALETA_COM = ["#146AFF", "#00A3A1", "#7B61FF", "#2BB673", "#E0B000", "#E0557A", "#36B5E5", "#8A8F45"]
COLOR_ROL = {"Hub": MARINO, "Conector (puente local)": NARANJO, "Integrado de comunidad": AZUL, "Periferia": "#B8C4D6"}
COLOR_REGION = {"EE.UU.": MARINO, "Resto del mundo": AZUL, "Latinoamerica": NARANJO, "Sin pais": NIEBLA}
REGION_ES = {"EE.UU.": "EE. UU.", "Latinoamerica": "Latinoamérica", "Resto del mundo": "Resto del mundo", "Sin pais": "Sin país"}

METODO_ES = {"adamic_adar": "Adamic–Adar", "vecinos_comunes": "Vecinos comunes", "jaccard": "Jaccard",
             "pagerank_personalizado": "PageRank personalizado", "populares": "Populares (línea base)",
             "adamic_adar_dentro": "Adamic–Adar · dentro de la comunidad", "adamic_adar_puente": "Adamic–Adar · puente a otras comunidades"}
EVAL_ES = {"Adamic-Adar": "Adamic–Adar", "Vecinos comunes": "Vecinos comunes", "Jaccard": "Jaccard",
           "PageRank personalizado": "PageRank personalizado", "Populares": "Populares (línea base)",
           "Adamic-Adar dentro de comunidad": "Adamic–Adar · dentro", "Adamic-Adar puente": "Adamic–Adar · puente"}
ESTRATEGIA_ES = {"Degree": "Degree", "Betweenness": "Betweenness", "PageRank": "PageRank",
                 "Rol (outliers DBSCAN + hubs)": "Rol (outliers DBSCAN + hubs)", "Aleatoria": "Aleatoria (20 rep.)"}
MEDIDAS = ["Degree", "Closeness", "Betweenness", "Eigenvector", "PageRank", "Clustering", "Excentricidad"]

# ---------- Estilo: tipografia, tarjetas, malla de fondo e iconos ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800&family=Inter:wght@400;500;600&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,0,0');
html, body, p, li, label, .stMarkdown, [data-testid="stWidgetLabel"] { font-family: 'Inter', sans-serif; }
h1, h2, h3, h4 { font-family: 'Plus Jakarta Sans', sans-serif !important; color: #0B1F3A; letter-spacing: -0.015em; }
h3 { font-size: 1.35rem !important; margin-top: 0.6rem; }
.block-container { padding-top: 3rem; max-width: 1380px; }
[data-testid="stAppViewContainer"] { background:
    radial-gradient(circle at 1px 1px, rgba(20,106,255,0.07) 1px, transparent 0) 0 0 / 22px 22px, #FFFFFF; }
[data-testid="stSidebar"] { background: #0B1F3A; }
[data-testid="stSidebar"] * { color: #DCE6F5 !important; }
[data-testid="stSidebar"] a { color: #7FB0FF !important; }
.ms { font-family: 'Material Symbols Rounded'; font-size: 1.25rem; vertical-align: -0.28em; line-height: 1; }

/* Portada con malla de red */
.hero { position: relative; overflow: hidden; border-radius: 14px; padding: 2.1rem 2.4rem 1.8rem 2.4rem; margin-bottom: 1.2rem;
        background:
          linear-gradient(rgba(255,255,255,0.05) 1px, transparent 1px) 0 0 / 28px 28px,
          linear-gradient(90deg, rgba(255,255,255,0.05) 1px, transparent 1px) 0 0 / 28px 28px,
          radial-gradient(ellipse at 85% 30%, rgba(20,106,255,0.55), transparent 55%),
          linear-gradient(135deg, #0B1F3A 0%, #0F2D5C 100%); }
.hero h1 { color: #FFFFFF !important; font-size: 1.85rem !important; line-height: 1.2 !important; max-width: 30ch; margin: 0.4rem 0 0.7rem 0; }
.hero p { color: #C9D7EE; font-size: 1.04rem; max-width: 70ch; line-height: 1.55; margin: 0; }
.hero .chip { display: inline-block; background: rgba(20,106,255,0.25); border: 1px solid rgba(127,176,255,0.45); color: #BFD6FF;
              border-radius: 999px; padding: 0.18rem 0.75rem; font-size: 0.82rem; margin-right: 0.4rem; }
.hero .naranjo { color: #FFB547; font-weight: 600; }
.hero svg { position: absolute; right: 1.2rem; top: 0.6rem; opacity: 0.9; }
.hero .stats { display: flex; gap: 2.2rem; margin-top: 1.3rem; flex-wrap: wrap; }
.hero .stats div { color: #FFFFFF; font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.55rem; font-weight: 700; }
.hero .stats span { display: block; color: #9FB4D6; font-family: 'Inter', sans-serif; font-size: 0.82rem; font-weight: 500; }

/* Tarjetas tipo perfil */
.tarjeta { background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 10px; padding: 0.95rem 1.1rem; margin-bottom: 0.7rem;
           box-shadow: 0 1px 2px rgba(11,31,58,0.04); }
.tarjeta.azul { border-left: 4px solid #146AFF; }
.tarjeta.naranjo { border-left: 4px solid #F29400; }
.tarjeta.marino { border-left: 4px solid #0B1F3A; }
.tarjeta b { color: #0B1F3A; }
.tarjeta .rotulo { color: #5B6B7F; font-size: 0.83rem; }
.tarjeta .grande { font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700; font-size: 1.2rem; color: #0B1F3A; }
.avatar { display: inline-flex; align-items: center; justify-content: center; width: 42px; height: 42px; border-radius: 9px;
          color: #FFF; font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800; font-size: 1rem; margin-right: 0.7rem; vertical-align: middle; }
.perfil { display: flex; align-items: center; }
.etiqueta { display: inline-block; background: #EAF1FF; color: #0F4FCC; border-radius: 6px; padding: 0.1rem 0.5rem; font-size: 0.78rem; margin: 0.15rem 0.2rem 0 0; }
.etiqueta.naranjo { background: #FFF2DE; color: #A35F00; }

/* Indicadores */
[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E1E8F2; border-radius: 10px; padding: 0.7rem 0.9rem; }
[data-testid="stMetricValue"] { font-family: 'Plus Jakarta Sans', sans-serif; color: #0B1F3A; font-weight: 700; font-size: 1.65rem; }
[data-testid="stMetricLabel"] p { color: #5B6B7F; font-size: 0.85rem; }
.stTabs [data-baseweb="tab"] { font-weight: 600; font-family: 'Plus Jakarta Sans', sans-serif; }
.stTabs [aria-selected="true"] { color: #146AFF !important; }
.nota { color: #5B6B7F; font-size: 0.86rem; }
</style>
""", unsafe_allow_html=True)


def miles(x):
    """Numero entero con punto de miles (formato chileno)."""
    return f"{int(x):,}".replace(",", ".")


def dec(x, d=2):
    """Numero decimal con coma (formato chileno)."""
    return f"{x:.{d}f}".replace(".", ",")


def icono(nombre):
    """Icono de Material Symbols para usar dentro de HTML."""
    return f"<span class='ms'>{nombre}</span>"


# =====================================================================
# Carga de datos (cacheada: se lee una sola vez)
# =====================================================================
@st.cache_data
def cargar():
    nodos = pd.read_csv("data/nodos.csv", index_col="id")
    nodos["Region_es"] = nodos["Region"].map(REGION_ES).fillna("Sin país")
    nodos["Pais"] = nodos["Pais"].fillna("Sin país")
    nodos["Sector"] = nodos["Sector"].fillna("Sin sector")
    aristas = pd.read_csv("data/aristas.csv")
    return nodos, aristas


@st.cache_data
def cargar_tablas():
    return {
        "resumen": pd.read_csv("data/resumen_red.csv"),
        "hitrate": pd.read_csv("data/hitrate.csv"),
        "metricas": pd.read_csv("data/metricas_recomendador.csv"),
        "liang": pd.read_csv("data/vecinos_comunes_vs_coinversion.csv"),
        "whatif": pd.read_csv("data/whatif.csv"),
        "centroides_z": pd.read_csv("data/centroides_roles_z.csv", index_col=0),
        "centroides": pd.read_csv("data/centroides_roles.csv", index_col=0),
    }


@st.cache_data
def cargar_recomendaciones():
    return pd.read_csv("data/recomendaciones.csv")


@st.cache_resource
def grafo(aristas):
    return nx.from_pandas_edgelist(aristas, "origen", "destino", edge_attr="peso")


nodos, aristas = cargar()
tablas = cargar_tablas()
G = grafo(aristas)
N = len(nodos)
rank = nodos[["Grado", "Betweenness", "Eigenvector", "PageRank", "Closeness"]].rank(ascending=False, method="min").astype(int)
nombre_de = nodos["Inversionista"].to_dict()


@st.cache_data
def etiquetas_comunidad(nodos):
    # Etiqueta de cada comunidad: su inversionista con mas socios y su pais dominante
    etq = {}
    for c, g in nodos.groupby("Comunidad"):
        p = g["Pais"].value_counts(normalize=True)
        etq[c] = f"C{c}: {g.nlargest(1, 'Grado')['Inversionista'].iloc[0]} ({p.index[0]} {p.iloc[0]:.0%})"
    return etq


ETQ_COM = etiquetas_comunidad(nodos)

# Las tres formas de poder (mismas reglas que el notebook)
coordinador = nodos["Degree"].idxmax()
status = nodos["Eigenvector"].idxmax()
_r = nodos[["Degree", "Betweenness"]].rank(ascending=False)
_cand = nodos.nlargest(50, "Betweenness").index
puente = (_r.loc[_cand, "Degree"] - _r.loc[_cand, "Betweenness"]).idxmax()


def ficha(n):
    """Ficha HTML con todos los KPIs de un inversionista (hover de los graficos)."""
    r = nodos.loc[n]
    return (f"<b>{r.Inversionista}</b><br>{r.Pais} · {r.Region_es} · {r.Tipo}<br>"
            f"Sector principal: {r.Sector}<br>Comunidad {r.Comunidad} · Rol: {r.Rol}<br>"
            f"Coinversores: {r.Grado} (#{rank.loc[n, 'Grado']} de {N:,})<br>"
            f"Betweenness: {r.Betweenness:.4f} (#{rank.loc[n, 'Betweenness']})<br>"
            f"Closeness: {r.Closeness:.4f} · Eigenvector: {r.Eigenvector:.4f} (#{rank.loc[n, 'Eigenvector']})<br>"
            f"PageRank: {r.PageRank:.5f} · Clustering: {r.Clustering:.3f} · Excentricidad: {r.Excentricidad}")


def avatar(nombre, color=AZUL):
    """Cuadrado con iniciales, como el logo de una empresa en un perfil."""
    palabras = [p for p in str(nombre).replace("(", " ").split() if p[:1].isalnum()]
    ini = "".join(p[0] for p in palabras[:2]).upper() or "?"
    return f"<span class='avatar' style='background:{color}'>{ini}</span>"


def opciones_inversionistas():
    # Lista para los buscadores: "Nombre (Pais)" ordenada por numero de socios
    orden = nodos.sort_values("Grado", ascending=False)
    return {f"{r.Inversionista} ({r.Pais})": n for n, r in orden.iterrows()}


OPC = opciones_inversionistas()
IDX_SUC = list(OPC).index("Start-Up Chile (CHL)") if "Start-Up Chile (CHL)" in OPC else 0


def estilo_fig(fig, alto=420, titulo=None):
    """Formato comun para todos los graficos de Plotly."""
    fig.update_layout(height=alto, plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color=MARINO, size=12),
                      margin=dict(t=50 if titulo else 15, b=40, l=40, r=15),
                      title=dict(text=titulo, font=dict(family="Plus Jakarta Sans, sans-serif", size=15)) if titulo else None)
    fig.update_xaxes(gridcolor="#EDF1F7", zerolinecolor="#EDF1F7")
    fig.update_yaxes(gridcolor="#EDF1F7", zerolinecolor="#EDF1F7")
    return fig


@st.cache_data
def svg_red():
    """Pequeño dibujo de red para la portada (generado con semilla fija)."""
    rng = np.random.default_rng(7)
    pts = rng.uniform([20, 20], [300, 170], size=(18, 2))
    lineas = []
    for i in range(18):
        d = np.linalg.norm(pts - pts[i], axis=1)
        for j in np.argsort(d)[1:3]:
            color = "#FFB547" if (i + j) % 7 == 0 else "rgba(160,196,255,0.55)"
            lineas.append(f"<line x1='{pts[i,0]:.0f}' y1='{pts[i,1]:.0f}' x2='{pts[j,0]:.0f}' y2='{pts[j,1]:.0f}' stroke='{color}' stroke-width='1.4'/>")
    circulos = [f"<circle cx='{x:.0f}' cy='{y:.0f}' r='{3 + (k % 4) * 1.6:.1f}' fill='{'#FFB547' if k % 7 == 0 else '#7FB0FF'}'/>"
                for k, (x, y) in enumerate(pts)]
    return f"<svg width='320' height='190' viewBox='0 0 320 190'>{''.join(lineas)}{''.join(circulos)}</svg>"


# =====================================================================
# Portada
# =====================================================================
res = tablas["resumen"].set_index("Medida")
real, er = res["Red de co-inversion"], res["Erdos-Renyi"]
st.markdown(f"""
<div class="hero">
  {svg_red()}
  <span class="chip">{icono('database')} Crunchbase 1977–2015</span><span class="chip">{icono('hub')} Análisis de redes</span>
  <h1>¿A qué inversionistas debería acercarse una startup fuera de EE.&nbsp;UU.?</h1>
  <p>Red de co-inversión construida con 168.647 inversiones de Crunchbase: dos inversionistas quedan unidos si invirtieron
  juntos en al menos dos rondas. En todo el dashboard, <span class="naranjo">el naranjo marca los puentes</span>:
  inversionistas y vínculos que conectan comunidades distintas.</p>
  <div class="stats">
    <div>{miles(real['Nodos'])}<span>inversionistas</span></div>
    <div>{miles(real['Aristas'])}<span>vínculos de co-inversión</span></div>
    <div>{dec(real['Distancia media'], 1)}<span>saltos en promedio</span></div>
    <div>{int(real['Comunidades (Louvain)'])}<span>comunidades</span></div>
  </div>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### Grupo 6")
    st.markdown("Ariel Linero · Lucas Hermosilla · Rodolfo Hidalgo  \nAprendizaje no supervisado · UDD · 2026")
    st.markdown("**Datos:** exportación oficial de Crunchbase, 4 de diciembre de 2015 "
                "([CSV](https://github.com/notpeter/crunchbase-data), CC-BY-NC).")
    st.markdown("**Cómo leerlo**")
    st.markdown("- **Nodo** = inversionista (fondo, aceleradora, corporativo o ángel)\n"
                "- **Vínculo** = coinvirtieron en 2 o más rondas\n"
                "- **Comunidad** = partición Louvain (con quién invierte)\n"
                "- **Rol** = k-means sobre el perfil de centralidad (cómo se conecta)\n"
                "- **Naranjo** = puente entre comunidades")
    st.caption("Todos los números vienen del notebook Examen_Grupo_6.ipynb (semilla 2026).")

# =====================================================================
# Analista IA (Gemini): explica las recomendaciones de la red, no recomienda
# =====================================================================
from analista import Analista, verificar_honestidad


def llave_gemini():
    try:
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


@st.cache_resource
def crear_analista(llave):
    return Analista(llave)


@st.cache_data
def puentes_red():
    r = nodos[["Degree", "Betweenness"]].rank(ascending=False)
    cand = nodos.nlargest(50, "Betweenness").index
    sube = (r.loc[cand, "Degree"] - r.loc[cand, "Betweenness"]).sort_values(ascending=False).head(10)
    return [{"inversionista": nombre_de[n], "pais": nodos.at[n, "Pais"], "coinversores": int(nodos.at[n, "Grado"]),
             "ranking_betweenness": int(rank.loc[n, "Betweenness"])} for n in sube.index]


def contexto_analista(S, tabla, metodo_txt, estrategia_txt, frio):
    recomendados = [{"posicion": int(i), "inversionista": f["Inversionista"], "pais": f["País"], "rol": f["Rol"],
                     "comunidad_destino": f["Comunidad de destino"], "tipo_vinculo": f["Tipo de vínculo"],
                     "puntaje": None if pd.isna(f["Puntaje"]) else round(float(f["Puntaje"]), 4),
                     "motivo": f["Motivo"], "fuente": f["Fuente"]} for i, f in tabla.iterrows()]
    caminos = []
    for destino in ["500 Startups", "SV Angel"]:
        dest = next((n for n in nodos.index if nombre_de[n] == destino), None)
        if dest is None:
            continue
        mejor = min((nx.shortest_path(G, s, dest) for s in S if s in G and nx.has_path(G, s, dest)), key=len, default=None)
        if mejor:
            caminos.append({"destino": destino, "saltos": len(mejor) - 1,
                            "camino": [{"inversionista": nombre_de[n], "rol": nodos.at[n, "Rol"]} for n in mejor]})
    actuales = [{"inversionista": nombre_de[s], "pais": nodos.at[s, "Pais"], "rol": nodos.at[s, "Rol"],
                 "comunidad": ETQ_COM[nodos.at[s, "Comunidad"]], "coinversores": int(nodos.at[s, "Grado"])} for s in S]
    ctx = {
        "inversionistas_actuales_de_la_startup": actuales,
        "metodo_de_recomendacion": metodo_txt, "estrategia": estrategia_txt,
        "recomendados": recomendados,
        "caminos_mas_cortos_a_hubs": caminos,
        "principales_puentes_de_la_red": puentes_red(),
        "evidencia": {
            "hitrate_top10": {"adamic_adar": "28,0%", "dentro_de_la_comunidad": "24,9%", "puente": "10,8%", "populares": "7,8%"},
            "socios_en_comun": "Con 6 a 10 socios en común, el 4,6% de los pares terminó coinvirtiendo, 35 veces más que con 1 socio (0,13%).",
            "what_if": "Si sale el 10% de inversionistas con más betweenness, solo el 44% de los no estadounidenses sigue conectado al núcleo (70% si salen los de mayor degree).",
        },
        "notas": {"arranque_en_frio": bool(frio), "uso_respaldo_populares": bool((tabla["Fuente"].astype(str).str.contains("respaldo")).any()),
                  "datos": "Crunchbase 2015; describe la red de ese momento."},
    }
    ctx["nombres_permitidos"] = sorted({a["inversionista"] for a in actuales} | {r["inversionista"] for r in recomendados}
                                       | {p["inversionista"] for c in caminos for p in c["camino"]}
                                       | {p["inversionista"] for p in ctx["principales_puentes_de_la_red"]})
    return json.loads(json.dumps(ctx, default=str))


def mostrar_respuesta(res, ctx):
    st.markdown(res["texto"])
    hon = verificar_honestidad(res["texto"], ctx, list(nombre_de.values()))
    if hon["ok"]:
        st.caption(f":material/verified: Verificación de honestidad: solo nombra inversionistas del contexto y las posiciones calzan · "
                   f"{res['modelo']} · {res['latencia_s']} s · {res['tokens_entrada']} + {res['tokens_salida']} tokens")
    else:
        detalle = ", ".join(hon["fuera_de_contexto"] + hon["mal_numerados"])
        st.warning(f"Verificación de honestidad: revisar menciones ({detalle}). La lista válida es la tabla de arriba.", icon=":material/report:")


def analista_ui(S, tabla, metodo_txt, estrategia_txt, frio, clave):
    st.markdown(f"<div class='tarjeta azul'>{icono('psychology')} <b>Analista IA</b> · Gemini traduce la tabla en un plan de acercamiento. "
                "La red recomienda; el analista solo explica, con los datos de arriba.</div>", unsafe_allow_html=True)
    llave = llave_gemini()
    if not llave:
        st.info("El analista IA se activa al configurar GEMINI_API_KEY en los Secrets de Streamlit. El resto del dashboard funciona igual.",
                icon=":material/key:")
        return
    ctx = contexto_analista(S, tabla, metodo_txt, estrategia_txt, frio)
    firma = clave + "|" + "|".join(sorted(S)) + "|" + metodo_txt + "|" + estrategia_txt
    estado = st.session_state.setdefault("analista", {})
    if st.button(":material/auto_awesome: Pedir plan de acercamiento", key="btn_" + clave):
        with st.spinner("El analista está leyendo la red..."):
            try:
                estado[firma] = {"plan": crear_analista(llave).plan(ctx), "preguntas": []}
            except Exception as e:
                st.error(f"El analista no pudo responder ahora ({str(e)[:120]}). Las recomendaciones de la tabla siguen siendo válidas.")
    if firma in estado:
        mostrar_respuesta(estado[firma]["plan"], ctx)
        for p, r in estado[firma]["preguntas"]:
            st.markdown(f"**Tú:** {p}")
            mostrar_respuesta(r, ctx)
        q1, q2 = st.columns([4, 1])
        pregunta = q1.text_input("Pregúntale al analista sobre esta recomendación", key="q_" + clave,
                                 placeholder="Ej.: ¿por qué conviene Wayra antes que 500 Startups?")
        if q2.button("Preguntar", key="bq_" + clave) and pregunta.strip():
            with st.spinner("Pensando..."):
                try:
                    estado[firma]["preguntas"].append((pregunta, crear_analista(llave).responder(pregunta, ctx)))
                    st.rerun()
                except Exception as e:
                    st.error(f"El analista no pudo responder ahora ({str(e)[:120]}).")


tabs = st.tabs([":material/monitoring: Resumen de la red", ":material/travel_explore: Explorador de actores",
                ":material/category: Roles y comunidades", ":material/handshake: Recomendador",
                ":material/fact_check: Evaluación", ":material/science: Simulador what-if"])


# =====================================================================
# 1. Resumen de la red
# =====================================================================
with tabs[0]:
    c = st.columns(6)
    c[0].metric("Inversionistas", f"{int(real['Nodos']):,}".replace(",", "."))
    c[1].metric("Vínculos", f"{int(real['Aristas']):,}".replace(",", "."))
    c[2].metric("Densidad", f"{real['Densidad']:.4f}".replace(".", ","))
    c[3].metric("Diámetro", f"{int(real['Diametro'])}", help="Mayor distancia (en saltos) entre dos inversionistas de la componente gigante")
    c[4].metric("Distancia media", f"{real['Distancia media']:.2f}".replace(".", ","))
    c[5].metric("Modularidad", f"{real['Modularidad (Louvain)']:.3f}".replace(".", ","),
                help=f"Louvain: {int(real['Comunidades (Louvain)'])} comunidades")

    st.markdown("### Un mundo pequeño organizado en torno a hubs")
    izq, der = st.columns([1, 1.25])
    with izq:
        comp = pd.DataFrame({
            "Medida": ["Densidad", "Diámetro", "Distancia media", "Clustering medio", "Máximo de coinversores"],
            "Red real": [real["Densidad"], real["Diametro"], real["Distancia media"], real["Clustering medio"], real["Grado maximo"]],
            "Aleatoria (Erdős–Rényi)": [er["Densidad"], er["Diametro"], er["Distancia media"], er["Clustering medio"], er["Grado maximo"]],
        })
        comp["Real / aleatoria"] = (comp["Red real"] / comp["Aleatoria (Erdős–Rényi)"]).map(lambda x: f"{x:.1f}×".replace(".", ","))
        fmt = lambda x: f"{x:,.0f}".replace(",", ".") if x >= 5 else f"{x:.3f}".replace(".", ",")
        comp["Red real"] = comp["Red real"].map(fmt)
        comp["Aleatoria (Erdős–Rényi)"] = comp["Aleatoria (Erdős–Rényi)"].map(fmt)
        st.dataframe(comp, hide_index=True, width="stretch")
        st.markdown(
            f"<div class='tarjeta azul'>{icono('insights')} Con los mismos nodos y vínculos, la red real tiene "
            f"<b>{real['Clustering medio'] / er['Clustering medio']:.0f} veces más clustering</b> y hubs de hasta "
            f"<b>{int(real['Grado maximo'])} coinversores</b> (en la aleatoria, máximo {int(er['Grado maximo'])}), "
            f"con distancias igual de cortas. Clustering alto + caminos cortos = <b>mundo pequeño</b>.</div>", unsafe_allow_html=True)
    with der:
        @st.cache_data
        def grados_er(n, m):
            return pd.Series([d for _, d in nx.gnm_random_graph(n, m, seed=2026).degree()]).value_counts().sort_index()
        frec_real = nodos["Grado"].value_counts().sort_index()
        frec_er = grados_er(int(real["Nodos"]), int(real["Aristas"]))
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=frec_real.index, y=frec_real.values, mode="markers", name="Red real", marker=dict(color=AZUL, size=6)))
        fig.add_trace(go.Scatter(x=frec_er.index, y=frec_er.values, mode="markers", name="Aleatoria (mismos n y m)", marker=dict(color=NARANJO, size=6)))
        fig.update_layout(xaxis_type="log", yaxis_type="log", xaxis_title="coinversores (grado)", yaxis_title="número de inversionistas",
                          legend=dict(x=0.6, y=0.95))
        st.plotly_chart(estilo_fig(fig, 390, "Distribución de grado (log-log): cola larga vs. campana"), width="stretch")

    st.markdown("### Las tres formas de poder")
    p = st.columns(3)
    for col, (n, titulo, clase, ic, txt, color) in zip(p, [
            (coordinador, "Coordinador · mayor degree", "marino", "groups", "arma más sindicatos que nadie", MARINO),
            (status, "Status · mayor eigenvector", "azul", "workspace_premium", "coinvierte con la élite", AZUL),
            (puente, "Puente · mucho betweenness para su degree", "naranjo", "alt_route", "controla muchos caminos con pocos vínculos", NARANJO)]):
        r = nodos.loc[n]
        col.markdown(f"<div class='tarjeta {clase}'><div class='rotulo'>{icono(ic)} {titulo}</div>"
                     f"<div class='perfil' style='margin-top:0.5rem'>{avatar(r.Inversionista, color)}<div><span class='grande'>{r.Inversionista}</span><br>"
                     f"<span class='rotulo'>{r.Pais} · {r.Tipo}</span></div></div>"
                     f"<div style='margin-top:0.55rem'><span class='etiqueta'>{r.Grado} coinversores</span>"
                     f"<span class='etiqueta'>betweenness #{rank.loc[n, 'Betweenness']}</span>"
                     f"<span class='etiqueta'>eigenvector #{rank.loc[n, 'Eigenvector']}</span></div>"
                     f"<div class='rotulo' style='margin-top:0.5rem'>Es el que {txt}.</div></div>", unsafe_allow_html=True)

    st.markdown("### Comunidades")
    tam = nodos["Comunidad"].value_counts().head(12)
    df_com = pd.DataFrame({"Comunidad": [ETQ_COM[c] for c in tam.index], "Inversionistas": tam.values,
                           "color": [PALETA_COM[c] if c < 8 else NIEBLA for c in tam.index]})
    fig = go.Figure(go.Bar(x=df_com["Inversionistas"], y=df_com["Comunidad"], orientation="h", marker_color=df_com["color"]))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    st.plotly_chart(estilo_fig(fig, 380), width="stretch")
    st.caption("Etiqueta = número de comunidad, su inversionista con más coinversores y su país dominante. Fuera de EE. UU. las comunidades "
               "siguen la geografía (Europa, Reino Unido, Canadá, Japón); dentro de EE. UU. siguen la etapa y el sector.")


# =====================================================================
# 2. Explorador de actores
# =====================================================================
with tabs[1]:
    st.markdown("### Mapa de la red")
    c1, c2, c3 = st.columns(3)
    top_n = c1.select_slider("Inversionistas mostrados (los más conectados)", options=[300, 600, 1000], value=600)
    color_por = c2.selectbox("Color según", ["Comunidad", "Rol estructural", "Región", "Sector principal"])
    tam_por = c3.selectbox("Tamaño según", ["Coinversores (degree)", "Betweenness", "Eigenvector", "PageRank", "Closeness"])

    @st.cache_data
    def layout(top_n):
        sub = nodos.nlargest(top_n, "Grado").index
        H = G.subgraph(sub)
        return nx.spring_layout(H, seed=42, k=0.15 if top_n > 500 else 0.25), list(H.edges())

    pos, edges_h = layout(top_n)
    sub = nodos.loc[list(pos)].copy()

    ex_in, ey_in, ex_out, ey_out = [], [], [], []
    for u, v in edges_h:
        (x0, y0), (x1, y1) = pos[u], pos[v]
        if nodos.at[u, "Comunidad"] == nodos.at[v, "Comunidad"]:
            ex_in += [x0, x1, None]; ey_in += [y0, y1, None]
        else:
            ex_out += [x0, x1, None]; ey_out += [y0, y1, None]

    col_tam = {"Coinversores (degree)": "Grado", "Betweenness": "Betweenness", "Eigenvector": "Eigenvector",
               "PageRank": "PageRank", "Closeness": "Closeness"}[tam_por]
    sub["size"] = 4 + 22 * sub[col_tam].rank(pct=True) ** 2

    if color_por == "Comunidad":
        sub["grupo"] = np.where(sub["Comunidad"] < 8, sub["Comunidad"].map(lambda c: ETQ_COM[c]), "Otras comunidades")
        orden = [ETQ_COM[c] for c in range(8)] + ["Otras comunidades"]
        cmap = {ETQ_COM[c]: PALETA_COM[c] for c in range(8)} | {"Otras comunidades": "#BBBBBB"}
    elif color_por == "Rol estructural":
        sub["grupo"] = sub["Rol"]; orden = list(COLOR_ROL); cmap = COLOR_ROL
    elif color_por == "Región":
        sub["grupo"] = sub["Region"]; orden = list(COLOR_REGION); cmap = COLOR_REGION
    else:
        top_sec = nodos["Sector"].value_counts().head(7).index
        sub["grupo"] = np.where(sub["Sector"].isin(top_sec), sub["Sector"], "Otros sectores")
        orden = list(top_sec) + ["Otros sectores"]
        cmap = dict(zip(orden, PALETA_COM[:7] + ["#BBBBBB"]))

    fig = go.Figure()
    fig.add_trace(go.Scattergl(x=ex_in, y=ey_in, mode="lines", line=dict(width=0.4, color="rgba(120,140,170,0.25)"),
                               hoverinfo="none", name="Vínculo dentro de una comunidad"))
    fig.add_trace(go.Scattergl(x=ex_out, y=ey_out, mode="lines", line=dict(width=0.4, color="rgba(242,148,0,0.20)"),
                               hoverinfo="none", name="Vínculo entre comunidades"))
    for g in orden:
        d = sub[sub["grupo"] == g]
        if d.empty:
            continue
        nombre_g = REGION_ES.get(g, g)
        fig.add_trace(go.Scattergl(x=[pos[n][0] for n in d.index], y=[pos[n][1] for n in d.index], mode="markers",
                                   name=f"{nombre_g} ({len(d)})", marker=dict(size=d["size"], color=cmap.get(g, "#BBBBBB"),
                                                                              line=dict(width=0.5, color="white")),
                                   hovertext=[ficha(n) for n in d.index], hoverinfo="text"))
    fig.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False), dragmode="pan", hovermode="closest",
                      legend=dict(font=dict(size=10), itemsizing="constant"))
    st.plotly_chart(estilo_fig(fig, 720), width="stretch", config={"scrollZoom": True, "displaylogo": False})
    st.caption("Rueda del mouse = zoom · arrastrar = moverse · pasar el mouse = todos los KPIs · clic en la leyenda = ocultar o aislar grupos. "
               "Líneas grises: misma comunidad; líneas naranjas: cruzan comunidades.")

    st.markdown("### Tabla de centralidades")
    f1, f2, f3 = st.columns([1.2, 1, 1])
    buscar = f1.text_input("Buscar por nombre", "")
    roles_f = f2.multiselect("Rol", list(COLOR_ROL), default=list(COLOR_ROL))
    regiones_f = f3.multiselect("Región", list(COLOR_REGION), default=list(COLOR_REGION), format_func=REGION_ES.get)
    tabla = nodos[nodos["Rol"].isin(roles_f) & nodos["Region"].isin(regiones_f)]
    if buscar:
        tabla = tabla[tabla["Inversionista"].str.contains(buscar, case=False, na=False)]
    vista = tabla[["Inversionista", "Pais", "Region_es", "Tipo", "Sector", "Comunidad", "Rol", "Grado"] + MEDIDAS].rename(
        columns={"Pais": "País", "Region_es": "Región", "Sector": "Sector principal", "Grado": "Coinversores"})
    st.dataframe(vista.sort_values("Coinversores", ascending=False), width="stretch", height=360, hide_index=True,
                 column_config={m: st.column_config.NumberColumn(format="%.5f") for m in ["Degree", "Closeness", "Betweenness", "Eigenvector", "PageRank"]}
                 | {"Clustering": st.column_config.NumberColumn(format="%.3f")})
    st.download_button(":material/download: Descargar tabla en CSV", vista.to_csv(index=False).encode("utf-8"), "centralidades.csv", "text/csv")

    st.markdown("### Red del ego")
    e1, e2 = st.columns([1.3, 1])
    ego_label = e1.selectbox("Inversionista", list(OPC), index=IDX_SUC, key="ego")
    max_vec = e2.slider("Máximo de coinversores mostrados (vínculos más fuertes primero)", 10, 80, 40)
    ego = OPC[ego_label]
    vecinos = sorted(G[ego], key=lambda v: -G[ego][v]["peso"])[:max_vec]
    E = G.subgraph([ego] + vecinos)
    pos_e = nx.spring_layout(E, seed=42)
    izq, der = st.columns([1.6, 1])
    with izq:
        fig = go.Figure()
        for u, v_, d in E.edges(data=True):
            es_ego = ego in (u, v_)
            cruza = nodos.at[u, "Comunidad"] != nodos.at[v_, "Comunidad"]
            fig.add_trace(go.Scatter(x=[pos_e[u][0], pos_e[v_][0]], y=[pos_e[u][1], pos_e[v_][1]], mode="lines",
                                     line=dict(width=1 + min(d["peso"], 12) * 0.4 if es_ego else 0.6,
                                               color=(NARANJO if cruza else AZUL) if es_ego else "rgba(160,170,190,0.35)"),
                                     hoverinfo="none", showlegend=False))
        ids = list(E.nodes())
        fig.add_trace(go.Scatter(
            x=[pos_e[n][0] for n in ids], y=[pos_e[n][1] for n in ids], mode="markers+text",
            text=[nodos.at[n, "Inversionista"] if (n == ego or len(ids) <= 30) else "" for n in ids], textposition="top center",
            textfont=dict(size=10), hovertext=[ficha(n) for n in ids], hoverinfo="text", showlegend=False,
            marker=dict(size=[30 if n == ego else 8 + 16 * nodos.at[n, "Grado"] ** 0.5 / 24 for n in ids],
                        color=[COLOR_ROL[nodos.at[n, "Rol"]] for n in ids], line=dict(width=1, color="white"))))
        fig.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False))
        st.plotly_chart(estilo_fig(fig, 520), width="stretch")
        st.caption("Color = rol estructural. Vínculos del ego: azul = misma comunidad, naranjo = cruza a otra comunidad; grosor = rondas compartidas.")
    with der:
        r = nodos.loc[ego]
        st.markdown(f"<div class='tarjeta azul'><div class='perfil'>{avatar(r.Inversionista, COLOR_ROL[r.Rol])}<div>"
                    f"<span class='grande'>{r.Inversionista}</span><br><span class='rotulo'>{r.Pais} · {r.Tipo} · {r.Sector}</span></div></div>"
                    f"<div style='margin-top:0.5rem'><span class='etiqueta'>Comunidad {r.Comunidad}</span>"
                    f"<span class='etiqueta {'naranjo' if r.Rol.startswith('Conector') else ''}'>{r.Rol}</span></div></div>",
                    unsafe_allow_html=True)
        k = st.columns(2)
        k[0].metric("Coinversores", f"{r.Grado}", f"#{rank.loc[ego, 'Grado']} de {N:,}".replace(",", "."), delta_color="off")
        k[1].metric("Betweenness", f"{r.Betweenness:.4f}", f"#{rank.loc[ego, 'Betweenness']}", delta_color="off")
        k[0].metric("Eigenvector", f"{r.Eigenvector:.4f}", f"#{rank.loc[ego, 'Eigenvector']}", delta_color="off")
        k[1].metric("Clustering", f"{r.Clustering:.3f}")
        tv = pd.DataFrame({"Coinversor": [nodos.at[v_, "Inversionista"] for v_ in vecinos],
                           "País": [nodos.at[v_, "Pais"] for v_ in vecinos],
                           "Rondas juntos": [G[ego][v_]["peso"] for v_ in vecinos],
                           "Misma comunidad": [nodos.at[v_, "Comunidad"] == r.Comunidad for v_ in vecinos]})
        st.dataframe(tv, hide_index=True, width="stretch", height=250)


# =====================================================================
# 3. Roles y comunidades
# =====================================================================
with tabs[2]:
    st.markdown("### Roles estructurales: cómo se conecta cada inversionista")
    st.markdown(f"<div class='tarjeta azul'>{icono('scatter_plot')} k-means (k = 4) sobre el perfil de centralidad estandarizado. "
                "El eje 1 del ACP es la <b>popularidad</b> (todas las centralidades cargan positivo); el eje 2 es <b>cierre vs. intermediación</b> "
                "(clustering positivo; betweenness y excentricidad negativos).</div>", unsafe_allow_html=True)
    izq, der = st.columns([1.5, 1])
    with izq:
        fig = px.scatter(nodos, x="PC1", y="PC2", color="Rol", render_mode="webgl", opacity=0.55,
                         color_discrete_map=COLOR_ROL, category_orders={"Rol": list(COLOR_ROL)}, hover_name="Inversionista",
                         hover_data={"Pais": True, "Grado": True, "PC1": False, "PC2": False, "Rol": False})
        for rol, g in nodos.groupby("Rol"):
            fig.add_annotation(x=g["PC1"].median(), y=g["PC2"].median(), text=f"<b>{rol}</b>", showarrow=False,
                               bgcolor="white", bordercolor=MARINO, font=dict(size=11))
        fig.update_layout(xaxis_title="PC1 · popularidad", yaxis_title="PC2 · cierre vs. intermediación", legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(estilo_fig(fig, 520), width="stretch")
    with der:
        cz = tablas["centroides_z"].rename(columns={"Excentricidad": "Excentr."})
        fig = px.imshow(cz, text_auto=".2f", color_continuous_scale=[[0, NARANJO], [0.5, "#FFFFFF"], [1, AZUL]], zmin=-2.5, zmax=2.5, aspect="auto")
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(estilo_fig(fig, 300, "Centroides (desviaciones estándar)"), width="stretch")
        cen = tablas["centroides"]
        st.dataframe(pd.DataFrame({"Inversionistas": cen["Nodos"], "Coinversores (mediana)": cen["Grado"],
                                   "Clustering (mediana)": cen["Clustering"].round(2), "Excentricidad (mediana)": cen["Excentricidad"]}),
                     width="stretch")

    st.markdown("### Roles × comunidades")
    top_c = nodos["Comunidad"].value_counts().head(10).index
    ct = pd.crosstab(nodos["Rol"], nodos["Comunidad"].where(nodos["Comunidad"].isin(top_c), -1))
    ct.columns = [f"C{c}" if c >= 0 else "Otras" for c in ct.columns]
    ct = ct.loc[list(COLOR_ROL)]
    fig = px.imshow(ct, text_auto=True, color_continuous_scale=[[0, "#F4F7FB"], [1, AZUL]], aspect="auto")
    fig.update_layout(coloraxis_showscale=False, xaxis_title="comunidad Louvain", yaxis_title=None)
    st.plotly_chart(estilo_fig(fig, 280), width="stretch")
    st.markdown(f"<div class='tarjeta marino'>{icono('device_hub')} Roles y comunidades son casi independientes (ARI ≈ 0): cada comunidad "
                "tiene sus propios hubs y conectores. La comunidad dice <b>con quién</b> inviertes; el rol, <b>cómo</b> estás conectado.</div>",
                unsafe_allow_html=True)

    st.markdown("### Outliers estructurales (DBSCAN)")
    out = nodos[nodos["Outlier DBSCAN"]].sort_values("Betweenness", ascending=False)
    st.markdown(f"<div class='tarjeta naranjo'>{icono('radar')} DBSCAN aísla <b>{len(out)} inversionistas</b> con un perfil distinto a todos; "
                f"el <b>{(out['Region'] != 'EE.UU.').mean():.0%} está fuera de EE. UU.</b>, frente al "
                f"{(nodos['Region'] != 'EE.UU.').mean():.0%} en toda la red. Los puentes entre ecosistemas son perfiles atípicos.</div>",
                unsafe_allow_html=True)
    st.dataframe(out[["Inversionista", "Pais", "Rol", "Grado", "Betweenness"]].rename(
        columns={"Pais": "País", "Rol": "Rol k-means", "Grado": "Coinversores"}).head(15), hide_index=True, width="stretch")


# =====================================================================
# 4. Recomendador
# =====================================================================
with tabs[3]:
    st.markdown("### ¿A quién acercarse ahora?")
    modo = st.radio("Recomendar para", ["Un inversionista de la red", "Mi startup (elige sus inversionistas actuales)"], horizontal=True)

    if modo == "Un inversionista de la red":
        r1, r2 = st.columns([1.3, 1])
        quien = r1.selectbox("Inversionista", list(OPC), index=IDX_SUC, key="rec")
        metodo = r2.selectbox("Método", list(METODO_ES), format_func=METODO_ES.get)
        recs = cargar_recomendaciones()
        n0 = OPC[quien]
        res_r = recs[(recs["id_origen"] == n0) & (recs["metodo"] == metodo)].sort_values("rank")
        frio = G.degree(n0) <= 1
        tabla_r = pd.DataFrame({
            "#": res_r["rank"].values,
            "Inversionista": [nombre_de[d] for d in res_r["id_destino"]],
            "País": [nodos.at[d, "Pais"] for d in res_r["id_destino"]],
            "Rol": [nodos.at[d, "Rol"] for d in res_r["id_destino"]],
            "Comunidad de destino": [ETQ_COM[nodos.at[d, "Comunidad"]] for d in res_r["id_destino"]],
            "Tipo de vínculo": np.where(res_r["cruza_comunidad"], "puente a otra comunidad", "dentro de su comunidad"),
            "Puntaje": res_r["puntaje"].values,
            "Motivo": [f"{c} coinversores en común" if f == "estructura" and c > 0 else
                       ("alcanzable por la red" if f == "estructura" else "arranque en frío: inversionista muy central")
                       for c, f in zip(res_r["coinversores_en_comun"], res_r["fuente"])],
            "Fuente": np.where(res_r["fuente"].str.startswith("populares ("), "respaldo de populares",
                               np.where(res_r["fuente"] == "populares", "popularidad", "estructura de la red")),
        })
        r = nodos.loc[n0]
        st.markdown(f"<div class='tarjeta azul'><div class='perfil'>{avatar(r.Inversionista, COLOR_ROL[r.Rol])}<div>"
                    f"<span class='grande'>{r.Inversionista}</span><br><span class='rotulo'>{r.Pais} · {r.Grado} coinversores · "
                    f"comunidad {r.Comunidad} · {r.Rol}</span></div></div></div>", unsafe_allow_html=True)
        if frio:
            st.warning("Arranque en frío: este inversionista tiene un solo coinversor frecuente, así que parte de la lista viene de los "
                       "inversionistas más centrales (respaldo de populares).", icon=":material/ac_unit:")
        elif (tabla_r["Fuente"] == "respaldo de populares").any():
            st.info("No hay suficientes candidatos estructurales con este método: la lista se completa con los inversionistas más centrales.")
        st.dataframe(tabla_r.style.format({"Puntaje": "{:.4f}"}, na_rep="—"), hide_index=True, width="stretch")
        st.caption("Top 5 precalculado en el notebook (data/recomendaciones.csv), excluyendo a quienes ya coinvierten con él.")
        analista_ui([n0], tabla_r.set_index("#"), METODO_ES[metodo], "lista del inversionista", frio, "inv")

    else:
        st.markdown("Elige los inversionistas que tu startup ya tiene (o con los que está conversando). El recomendador los trata como "
                    "tus coinversores actuales y sugiere quién es más probable que se sume.")
        r1, r2, r3 = st.columns([2, 1, 0.7])
        defecto = [k for k in ["Start-Up Chile (CHL)", "NXTP Labs (ARG)"] if k in OPC]
        elegidos = r1.multiselect("Inversionistas actuales", list(OPC), default=defecto)
        metodo2 = r2.selectbox("Método", ["adamic_adar", "vecinos_comunes", "jaccard", "pagerank_personalizado", "populares"],
                               format_func=METODO_ES.get, key="m2")
        top_k = r3.number_input("Cuántos", 3, 20, 10)
        variante = st.radio("Estrategia", ["Todos", "Dentro de mi comunidad (confianza, primera ronda)", "Puentes a otras comunidades (escalar)"],
                            horizontal=True)

        if not elegidos:
            st.info("Agrega al menos un inversionista para ver recomendaciones.")
        else:
            S = [OPC[e] for e in elegidos]
            S_set = set(S)
            com_s = pd.Series([nodos.at[s, "Comunidad"] for s in S]).mode().iloc[0]

            @st.cache_data
            def ppr(S_tuple):
                return nx.pagerank(G, alpha=0.85, personalization={s: 1 / len(S_tuple) for s in S_tuple})

            if metodo2 == "pagerank_personalizado":
                puntaje = {v: s for v, s in ppr(tuple(sorted(S))).items() if v not in S_set}
            elif metodo2 == "populares":
                puntaje = {v: G.degree(v) for v in G if v not in S_set}
            else:
                cn, aa = {}, {}
                for w in S:
                    lw = 1 / np.log(G.degree(w)) if G.degree(w) > 1 else 0
                    for v_ in G[w]:
                        if v_ not in S_set:
                            cn[v_] = cn.get(v_, 0) + 1
                            aa[v_] = aa.get(v_, 0) + lw
                if metodo2 == "vecinos_comunes":
                    puntaje = cn
                elif metodo2 == "adamic_adar":
                    puntaje = aa
                else:
                    puntaje = {v_: cn[v_] / len(S_set | set(G[v_])) for v_ in cn}
            puntaje = {v_: p for v_, p in puntaje.items() if p > 0}
            if variante.startswith("Dentro"):
                puntaje = {v_: p for v_, p in puntaje.items() if nodos.at[v_, "Comunidad"] == com_s}
            elif variante.startswith("Puentes"):
                puntaje = {v_: p for v_, p in puntaje.items() if nodos.at[v_, "Comunidad"] != com_s}
            lista = sorted(puntaje, key=lambda v_: (-puntaje[v_], v_))[:top_k]
            fuente = {v_: "estructura de la red" if metodo2 != "populares" else "popularidad" for v_ in lista}
            frio = len(S) <= 1
            if frio or len(lista) < top_k:
                lista = lista[:top_k // 2] if frio else lista
                for v_ in nodos.sort_values("PageRank", ascending=False).index:
                    if len(lista) >= top_k:
                        break
                    if v_ not in S_set and v_ not in lista:
                        lista.append(v_); fuente[v_] = "respaldo de populares"
            filas = []
            for v_ in lista:
                comunes = [s for s in S if G.has_edge(s, v_)]
                filas.append({
                    "Inversionista": nombre_de[v_], "País": nodos.at[v_, "Pais"], "Rol": nodos.at[v_, "Rol"],
                    "Comunidad de destino": ETQ_COM[nodos.at[v_, "Comunidad"]],
                    "Tipo de vínculo": "dentro de tu comunidad" if nodos.at[v_, "Comunidad"] == com_s else "puente a otra comunidad",
                    "Puntaje": puntaje.get(v_, np.nan),
                    "Motivo": (f"coinvierte con {', '.join(nombre_de[s] for s in comunes[:3])}" if comunes else
                               ("alcanzable por la red" if fuente[v_] != "respaldo de populares" else "arranque en frío: inversionista muy central")),
                    "Fuente": fuente[v_]})
            if frio:
                st.warning("Arranque en frío: con un solo inversionista actual, la mitad de la lista viene de los inversionistas más centrales "
                           "(respaldo de populares).", icon=":material/ac_unit:")
            out_r = pd.DataFrame(filas, index=range(1, len(filas) + 1))
            st.dataframe(out_r.style.format({"Puntaje": "{:.4f}"}, na_rep="—"), width="stretch")
            st.caption(f"Tu startup queda en la comunidad {com_s} (la más común entre tus inversionistas). Las sugerencias dentro de la comunidad "
                       "cierran triángulos; los puentes abren otros ecosistemas. En la prueba offline, las listas dentro de la comunidad acertaron "
                       "el 24,9% de las co-inversiones reales, frente a 10,8% de los puentes y 7,8% de los populares.")
            analista_ui(S, out_r, METODO_ES[metodo2], variante, frio, "startup")


# =====================================================================
# 5. Evaluacion
# =====================================================================
with tabs[4]:
    st.markdown("### Evaluación offline: 20% de los vínculos ocultos, puntajes calculados solo con la red de entrenamiento")
    hr = tablas["hitrate"].copy()
    hr["Método"] = hr["Metodo"].map(EVAL_ES)
    met = tablas["metricas"].copy()
    met["Método"] = met["Metodo"].map(EVAL_ES)
    izq, der = st.columns([1.2, 1])
    with izq:
        estilo = {"Populares (línea base)": dict(dash="dash", color=GRIS), "Adamic–Adar · puente": dict(dash="dot", color=NARANJO),
                  "Adamic–Adar · dentro": dict(dash="dot", color="#00A3A1")}
        fig = go.Figure()
        base_colores = [AZUL, MARINO, "#7B61FF", "#36B5E5"]
        i = 0
        for m in met.sort_values("HitRate@10", ascending=False)["Método"]:
            d = hr[hr["Método"] == m]
            linea = estilo.get(m)
            if linea is None:
                linea = dict(color=base_colores[i % 4]); i += 1
            fig.add_trace(go.Scatter(x=d["N"], y=d["HitRate"], mode="lines+markers", name=m, line=linea))
        fig.update_layout(xaxis=dict(tickvals=[1, 3, 5, 10], title="N (largo de la lista)"), yaxis=dict(title="HitRate", tickformat=".0%"))
        st.plotly_chart(estilo_fig(fig, 430, "HitRate@N: ¿el vínculo oculto aparece en el top N?"), width="stretch")
    with der:
        tabla_m = met[["Método", "HitRate@10", "AUC", "Cobertura (% nodos recomendados)", "Novedad (% que cruza comunidades)"]].rename(
            columns={"Cobertura (% nodos recomendados)": "Cobertura %", "Novedad (% que cruza comunidades)": "Novedad %"})
        st.dataframe(tabla_m.style.format({"HitRate@10": "{:.1%}", "AUC": "{:.3f}", "Cobertura %": "{:.1f}", "Novedad %": "{:.1f}"}, na_rep="—"),
                     hide_index=True, width="stretch")
        best = met.sort_values("HitRate@10", ascending=False).iloc[0]
        pop = met[met["Metodo"] == "Populares"].iloc[0]
        st.markdown(f"<div class='tarjeta azul'>{icono('emoji_events')} <b>{EVAL_ES[best['Metodo']]}</b> encuentra la co-inversión real en su top 10 "
                    f"el <b>{best['HitRate@10']:.0%}</b> de las veces, <b>{dec(best['HitRate@10'] / pop['HitRate@10'], 1)} veces</b> la línea base "
                    f"de populares ({dec(pop['HitRate@10'] * 100, 1)}%), que recomienda los mismos ~{pop['Cobertura (% nodos recomendados)'] / 100 * N:.0f} "
                    f"fondos a todo el mundo.</div>", unsafe_allow_html=True)

    izq, der = st.columns(2)
    with izq:
        fig = px.scatter(met, x="Novedad (% que cruza comunidades)", y="HitRate@10", size="Cobertura (% nodos recomendados)",
                         text="Método", size_max=45, color_discrete_sequence=[AZUL])
        fig.update_traces(textposition="top center", textfont_size=10)
        fig.update_layout(xaxis_title="Novedad: % de sugerencias que cruzan comunidades", yaxis=dict(title="HitRate@10", tickformat=".0%"))
        st.plotly_chart(estilo_fig(fig, 420, "Precisión vs. novedad (burbuja = cobertura)"), width="stretch")
    with der:
        li = tablas["liang"]
        fig = px.bar(li, x="Coinversores en comun", y="Tasa de co-inversion (%)", color_discrete_sequence=[AZUL], text_auto=".1f")
        fig.update_layout(xaxis_title="coinversores en común en la red de entrenamiento", yaxis_title="% de pares que coinvirtió")
        st.plotly_chart(estilo_fig(fig, 420, "Más socios en común → más co-inversión (sin saturarse)"), width="stretch")
    st.caption("El AUC compara los vínculos ocultos contra la misma cantidad de pares no conectados elegidos al azar. El gráfico de barras pone a prueba "
               "a Liang y Yuan (2016), que encontraron que demasiados vecinos comunes reducen la inversión inversionista → empresa; en la sindicación ocurre lo contrario.")


# =====================================================================
# 6. Simulador what-if
# =====================================================================
with tabs[5]:
    st.markdown("### ¿Qué pasa si los inversionistas clave salen de la red?")
    wi = tablas["whatif"].copy()
    wi["Estrategia_es"] = wi["Estrategia"].map(ESTRATEGIA_ES)
    metricas_wi = {"Inversionistas fuera de EE. UU. aún conectados (%)": "% fuera de EE.UU. conectado",
                   "Componente gigante (% de inversionistas)": "% en componente gigante", "Número de componentes": "Componentes",
                   "Longitud característica de camino": "Longitud caracteristica", "Eficiencia global": "Eficiencia global"}
    w1, w2, w3 = st.columns([1.3, 1.6, 1])
    metrica = w1.selectbox("Métrica", list(metricas_wi))
    estrategias = w2.multiselect("Estrategia de remoción", list(ESTRATEGIA_ES.values()),
                                 default=["Degree", "Betweenness", "Aleatoria (20 rep.)"])
    pct = w3.slider("% de inversionistas removidos", 0, 10, 5)
    col = metricas_wi[metrica]
    colores_e = {"Degree": MARINO, "Betweenness": NARANJO, "PageRank": AZUL, "Rol (outliers DBSCAN + hubs)": "#E0557A", "Aleatoria (20 rep.)": GRIS}

    fig = go.Figure()
    for e in estrategias:
        d = wi[wi["Estrategia_es"] == e].groupby("% removido")[col].agg(["mean", "std"]).fillna(0)
        if e.startswith("Aleatoria"):
            fig.add_trace(go.Scatter(x=list(d.index) + list(d.index[::-1]), y=list(d["mean"] + d["std"]) + list((d["mean"] - d["std"])[::-1]),
                                     fill="toself", fillcolor="rgba(91,107,127,0.18)", line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=d.index, y=d["mean"], mode="lines+markers", name=e, line=dict(color=colores_e[e], width=2.5)))
    fig.add_vline(x=pct, line_dash="dot", line_color=MARINO)
    fig.update_layout(xaxis=dict(title="% de inversionistas removidos (los más centrales primero)", dtick=1), yaxis_title=metrica)
    st.plotly_chart(estilo_fig(fig, 450), width="stretch")

    en_pct = wi[wi["% removido"] == pct].groupby("Estrategia_es")[list(metricas_wi.values())].mean()
    en_pct = en_pct.loc[[e for e in ESTRATEGIA_ES.values() if e in en_pct.index]]
    en_pct.columns = list(metricas_wi)
    k = st.columns(len(en_pct))
    for colk, (e, rr) in zip(k, en_pct.iterrows()):
        colk.metric(e, f"{rr['Inversionistas fuera de EE. UU. aún conectados (%)']:.1f}%".replace(".", ","),
                    f"comp. gigante {rr['Componente gigante (% de inversionistas)']:.1f}%".replace(".", ","),
                    delta_color="off", help="Inversionistas fuera de EE. UU. aún conectados al núcleo; abajo, tamaño de la componente gigante")
    n_rem = int(round(pct / 100 * N))
    st.markdown(f"<div class='tarjeta naranjo'>{icono('warning')} Al remover el <b>{pct}%</b> ({n_rem} inversionistas), el acceso de los "
                f"ecosistemas fuera de EE. UU. depende de los <b>puentes</b> más que de los hubs. Con el 10%, remover por betweenness deja conectado "
                f"al núcleo solo al 44% de los inversionistas no estadounidenses, frente al 70% si se remueve por degree y al 85% al azar. "
                f"<b>Acción:</b> una startup debería asegurar al menos dos puentes distintos; los programas públicos deberían fortalecerlos y diversificarlos.</div>",
                unsafe_allow_html=True)
