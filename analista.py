# Analista con IA generativa (Gemini). La red recomienda; el analista solo explica.
# Misma arquitectura del Certamen 2: contexto estructurado, modelos de respaldo, registro de tokens
# y latencia, y una verificacion automatica de honestidad de cada respuesta.
import json
import re
import time
import unicodedata

# Se prueban en orden: si un modelo no existe o se acaba su cuota, se pasa al siguiente
MODELOS_POR_DEFECTO = ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash"]

SISTEMA = """Eres el analista de capital de riesgo de un dashboard que estudia la red de co-inversión de Crunchbase (1977–2015).
Un sistema de recomendación basado en la red ya calculó a qué inversionistas debería acercarse una startup. Tu trabajo NO es recomendar: es explicar lo que calculó la red a un fundador, en lenguaje simple.

Recibirás un CONTEXTO en JSON con: los inversionistas actuales de la startup, la lista recomendada (posición, nombre, país, rol estructural, comunidad, tipo de vínculo, puntaje, motivo y fuente), los caminos más cortos hacia los hubs de Silicon Valley, los principales puentes de la red y resultados de la evaluación y del what-if.

Reglas obligatorias:
1. Solo nombras inversionistas que aparecen en el CONTEXTO. Nunca agregas otros.
2. Nunca cambias el orden de la lista. Cuando nombres a un recomendado, escríbelo como "#k Nombre" con su posición exacta.
3. Usa solo los números del CONTEXTO. No inventes montos, fechas, tasas de éxito ni datos de las empresas.
4. Una recomendación es una asociación en la red, no una garantía de inversión. No afirmes que un inversionista "va a invertir".
5. Si el contexto marca arranque en frío o respaldo de populares, adviértelo.
6. Si la startup depende de un solo puente, advierte el riesgo usando el resultado del what-if del contexto.
7. Responde en español neutro, sin saludos ni relleno, con estas secciones en negrita: **Diagnóstico**, **A quién contactar primero**, **Ruta hacia el núcleo**, **Riesgos** y **Próximo paso**. Máximo 230 palabras.
"""

SISTEMA_PREGUNTA = SISTEMA.replace(
    "7. Responde en español neutro, sin saludos ni relleno, con estas secciones en negrita: **Diagnóstico**, **A quién contactar primero**, **Ruta hacia el núcleo**, **Riesgos** y **Próximo paso**. Máximo 230 palabras.",
    "7. Responde la pregunta del usuario en español neutro, en máximo 120 palabras, sin saludos. Si la pregunta pide datos que no están en el CONTEXTO, dilo.")


class Analista:
    def __init__(self, api_key, modelos=None):
        from google import genai
        from google.genai import types
        # Sin reintentos automaticos: con cuota gratuita un error 429 podia esperar minutos
        self.cliente = genai.Client(api_key=api_key, http_options=types.HttpOptions(
            timeout=45_000, retry_options=types.HttpRetryOptions(attempts=1)))
        # Google retira y renombra modelos seguido: se le pregunta cuales estan disponibles para esta llave
        self.modelos = modelos or (self._modelos_disponibles() + MODELOS_POR_DEFECTO)
        self.modelos = list(dict.fromkeys(self.modelos))       # sin repetidos, conservando el orden

    def _modelos_disponibles(self):
        try:
            nombres = []
            for m in self.cliente.models.list():
                nombre = (m.name or "").replace("models/", "")
                acciones = getattr(m, "supported_actions", None) or []
                if "flash" not in nombre or (acciones and "generateContent" not in acciones):
                    continue
                if any(x in nombre for x in ("image", "tts", "audio", "live", "embedding", "thinking-exp", "native")):
                    continue
                nombres.append(nombre)
            # Primero los lite (mas rapidos y con mas cuota), luego los estables y al final los preview
            orden = lambda n: ("lite" not in n, "preview" in n or "exp" in n, "latest" not in n, n)
            return sorted(nombres, key=orden)[:6]
        except Exception:
            return []

    def _llamar(self, sistema, pedido, temperatura=0.2):
        from google.genai import types
        errores, inicio = [], time.time()
        for modelo in self.modelos:
            for extra in ({"thinking_config": types.ThinkingConfig(thinking_level="low")}, {}):
                try:
                    r = self.cliente.models.generate_content(
                        model=modelo, contents=pedido,
                        config=types.GenerateContentConfig(system_instruction=sistema, temperature=temperatura, **extra))
                except Exception as e:
                    if extra and "think" in str(e).lower():
                        continue          # el modelo no admite razonamiento: reintenta sin el
                    errores.append(f"{modelo}: {str(e)[:70]}")
                    break                 # cuota agotada o modelo inexistente: siguiente modelo
                uso = r.usage_metadata
                return {"texto": r.text or "", "modelo": modelo, "latencia_s": round(time.time() - inicio, 2),
                        "tokens_entrada": getattr(uso, "prompt_token_count", 0) or 0,
                        "tokens_salida": (getattr(uso, "candidates_token_count", 0) or 0) + (getattr(uso, "thoughts_token_count", 0) or 0)}
        raise RuntimeError("Ningún modelo respondió. " + " | ".join(errores[:4]))

    @staticmethod
    def _bloque(contexto):
        return "CONTEXTO:\n```json\n" + json.dumps(contexto, ensure_ascii=False) + "\n```"

    def plan(self, contexto):
        return self._llamar(SISTEMA, self._bloque(contexto) + "\n\nEscribe el plan de acercamiento para esta startup.")

    def responder(self, pregunta, contexto):
        return self._llamar(SISTEMA_PREGUNTA, self._bloque(contexto) + f"\n\nPregunta del fundador: {pregunta}")


def _norm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t)


def verificar_honestidad(texto, contexto, todos_los_nombres):
    """Revisa que (1) no nombre inversionistas fuera del contexto y (2) cada '#k Nombre' calce con la posicion real."""
    permitidos = {_norm(n) for n in contexto.get("nombres_permitidos", [])}
    t = _norm(texto)
    fuera = sorted({n for n in todos_los_nombres if len(n) >= 6 and _norm(n) not in permitidos
                    and re.search(r"(?<![a-z0-9])" + re.escape(_norm(n)) + r"(?![a-z0-9])", t)})
    posiciones = {int(r["posicion"]): _norm(r["inversionista"]) for r in contexto.get("recomendados", [])}
    mal_numerados = []
    for k, resto in re.findall(r"#(\d+)\s+([^\n,.;:()]+)", texto):
        real = posiciones.get(int(k))
        if real is None or not _norm(resto).startswith(real[: max(4, min(len(real), 12))]):
            mal_numerados.append(f"#{k} {resto.strip()[:40]}")
    return {"ok": not fuera and not mal_numerados, "fuera_de_contexto": fuera[:8], "mal_numerados": mal_numerados[:8]}
