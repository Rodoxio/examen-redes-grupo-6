# ¿A qué inversionistas debería acercarse una startup fuera de EE. UU.?

**Examen · Aprendizaje no supervisado · UDD 2026 · Grupo 6**
Ariel Ignacio Linero Torres · Lucas Ignacio Hermosilla Díaz · Rodolfo Enrique Hidalgo Memmel
Docente: Danilo Gómez Correa

**Dashboard publicado:** [red-capital-riesgo-grupo6.streamlit.app](https://red-capital-riesgo-grupo6.streamlit.app/)

---

## Pregunta del proyecto

> ¿A qué inversionistas debería acercarse una startup fuera de EE. UU. para entrar a la red global de capital de riesgo, y quiénes actúan como puentes entre ecosistemas?

**Decisión que apoya:** a quién contactar primero para levantar capital (fundadores) y qué inversionistas fortalecer para mantener conectado un ecosistema local (programas como Start-Up Chile o CORFO).

## La red

| | |
|---|---|
| **Fuente** | Exportación oficial de Crunchbase del 4 de diciembre de 2015, en CSV en [notpeter/crunchbase-data](https://github.com/notpeter/crunchbase-data) (archivo `investments.csv`). Licencia CC-BY-NC |
| **Nodo** | Inversionista: fondo de capital de riesgo, aceleradora, corporativo o ángel |
| **Arista** | Dos inversionistas coinvirtieron en **al menos 2 rondas** (co-ocurrencia; proyección de la red bipartita inversionista–ronda) |
| **Tipo** | No dirigida, ponderada por rondas compartidas |
| **Tamaño** | 6.072 inversionistas y 35.938 aristas en la componente gigante (90,5% de la red) |
| **Atributo externo** | País del inversionista (declarado o imputado por su portafolio) y sector principal |

## Hallazgos principales

1. **Mundo pequeño con hubs:** distancia media de 3,8 saltos y clustering 250 veces mayor que una red aleatoria equivalente.
2. **Tres formas de poder:** coordinador (500 Startups), status (SV Angel) y puente (Octopus Ventures). 5 de los 10 mejores puentes están fuera de EE. UU.
3. **Comunidades** (Louvain, modularidad 0,469): siguen la geografía fuera de EE. UU. y la etapa o el sector dentro de EE. UU.
4. **Cuatro roles estructurales** (k-means sobre el perfil de centralidad): hub, conector, integrado de comunidad y periferia. Los outliers de DBSCAN son, en la mitad de los casos, puentes no estadounidenses.
5. **Recomendador:** Adamic–Adar acierta el 28% de las co-inversiones ocultas en su top 10, 3,6 veces más que recomendar a los más populares.
6. **Al revés que Liang y Yuan (2016):** compartir socios aumenta la co-inversión sin saturarse.
7. **What-if:** retirar el 10% de inversionistas con más betweenness deja conectados al núcleo solo al 44% de los inversionistas fuera de EE. UU. (70% si se retiran por degree): el acceso internacional depende de los puentes.

## Estructura del repositorio

```
├── README.md
├── requirements.txt
├── app.py                              ← dashboard de Streamlit (6 módulos)
├── analista.py                         ← analista IA (Gemini): contexto, modelos de respaldo y verificación de honestidad
├── .streamlit/config.toml              ← colores de la app
├── Examen_Grupo_6.ipynb                ← notebook completo (secciones 0 a 10), ejecutado
├── red_coinversion_interactiva.html    ← red interactiva con física (PyVis), abre sin Python
└── data/                               ← archivos precalculados por la sección 10 del notebook
    ├── nodos.csv                       ← centralidades, comunidad, rol, ACP, GMM, DBSCAN
    ├── aristas.csv
    ├── recomendaciones.csv             ← top 5 de 7 métodos para cada inversionista
    ├── hitrate.csv
    ├── metricas_recomendador.csv       ← HitRate@10, AUC, cobertura, novedad
    ├── whatif.csv
    ├── resumen_red.csv
    ├── vecinos_comunes_vs_coinversion.csv
    ├── centroides_roles.csv · centroides_roles_z.csv · rol_x_comunidad.csv · cargas_acp.csv
```

## Módulos del dashboard

1. **Resumen de la red:** indicadores, comparación con Erdős–Rényi, tres formas de poder y comunidades.
2. **Explorador de actores:** grafo interactivo con color por comunidad, rol, región o sector y tamaño por la centralidad elegida; tabla ordenable con descarga en CSV y buscador con red del ego.
3. **Roles y comunidades:** mapa ACP por rol, centroides, tabla rol × comunidad y outliers de DBSCAN.
4. **Recomendador:** recomendaciones para un inversionista de la red o para una startup que arma su propio conjunto de inversionistas; selector de método, motivo, puntaje, comunidad de destino y aviso de respaldo de populares (arranque en frío). Incluye el **Analista IA** (ver abajo).
5. **Evaluación:** HitRate@N, AUC, cobertura, novedad y la prueba del hallazgo de Liang y Yuan.
6. **Simulador what-if:** estrategia y porcentaje de inversionistas removidos, con la curva resultante.

## Analista IA (Gemini)

**Regla de oro: la red recomienda; el analista solo explica.** El recomendador estructural genera la lista y su orden. El analista (Gemini) recibe un contexto estructurado con esa lista (posición, país, rol, comunidad, tipo de vínculo, puntaje y motivo), los caminos más cortos desde los inversionistas de la startup hasta los hubs de Silicon Valley, los principales puentes de la red y la evidencia de la evaluación y del what-if, y redacta un **plan de acercamiento** (diagnóstico, a quién contactar primero, ruta hacia el núcleo, riesgos y próximo paso). El fundador también puede hacerle preguntas sobre esa recomendación.

- **Verificación de honestidad automática:** cada respuesta se revisa para que no nombre inversionistas fuera del contexto y para que cada `#k Nombre` corresponda a la posición real de la lista.
- **Modelos de respaldo:** se prueban en orden `gemini-flash-lite-latest`, `gemini-flash-latest` y `gemini-2.5-flash`; se muestran el modelo usado, la latencia y los tokens.
- **Sin llave, la app funciona igual:** el módulo solo muestra un aviso.

## Cómo ejecutar

**Notebook:** abrir `Examen_Grupo_6.ipynb` en Google Colab y ejecutar todo (10 a 12 minutos). Descarga los datos solo desde GitHub y al final genera la carpeta `data/`.

**Dashboard en local:**

```bash
pip install -r requirements.txt
streamlit run app.py
```

Para activar el analista en local, crear `.streamlit/secrets.toml` con `GEMINI_API_KEY = "..."` (está en `.gitignore`, nunca se sube al repositorio).

**Publicar en Streamlit Community Cloud:** *Create app* → elegir este repositorio, rama `main` y archivo `app.py` → en *Advanced settings* elegir **Python 3.12** → *Deploy*. La llave del analista se configura en *Settings → Secrets* como `GEMINI_API_KEY = "..."`.

## Uso de inteligencia artificial

Se usó Claude (Anthropic) como apoyo para programar el notebook y el dashboard, buscar trabajos similares y redactar textos. Dentro del producto, el analista usa Gemini (Google). Todas las decisiones de construcción de la red, la pregunta y la interpretación fueron revisadas por el grupo.
