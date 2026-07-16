# RAG Chat — Chatbot conversacional sobre documentos propios con Claude

> Chat con interfaz tipo mensajería que responde preguntas sobre un documento propio (PDF), usando recuperación semántica (RAG) sobre una base vectorial local. Incluye medición real de calidad de recuperación (recall) y transparencia total: cada respuesta muestra los fragmentos exactos del documento que la sustentan.

![python](https://img.shields.io/badge/python-3.11+-blue) ![status](https://img.shields.io/badge/status-funcional-brightgreen) ![api](https://img.shields.io/badge/API-Anthropic-8A2BE2) ![vectordb](https://img.shields.io/badge/vectorDB-ChromaDB-orange) ![ui](https://img.shields.io/badge/UI-Streamlit-FF4B4B)

## Demo

![Chat funcionando con métricas visibles en el sidebar](docs/demo-chat.png)

<!-- Reemplazá esto por la captura real de tu app -->

**Ejemplo real de conversación:**

> **Vos:** ¿Cómo era el clima al principio del cuento?
> **Chat:** Según el contexto, al principio del cuento era verano y la región tenía su aspecto más amable del año: el trigo estaba dorado, la avena todavía verde, y el heno había sido apilado en parvas sobre las fértiles praderas.
> *(con un desplegable "Ver fragmentos usados para esta respuesta")*

> **Vos:** ¿Qué le dijeron los gansos silvestres al patito?
> **Chat:** Según el contexto, los gansos silvestres (los dos ánades) le dijeron al patito feo: "eres tan feo que te hemos tomado simpatía. ¿Quieres reunirte con nosotros y ser un ave de paso? Hay por aquí cerca otro pantano, con algunas gansitas silvestres encantadoras..."

Cada respuesta es verificable: el usuario puede expandir "Ver fragmentos usados" y confirmar que la respuesta viene del texto real, no de lo que Claude "recuerda" sobre el cuento.

## Por qué este proyecto

RAG es, sistemáticamente, una de las skills más pedidas en ofertas de AI Engineer — pero la mayoría de los tutoriales se quedan en "conectar un PDF a un LLM" sin medir si el sistema realmente encuentra la información correcta. Este proyecto va un paso más allá: mide la calidad de recuperación con una métrica real (recall), documenta un proceso de debugging genuino, y expone el resultado en una interfaz que prioriza la transparencia sobre la magia.

## Stack

- **Lenguaje:** Python 3.11+
- **LLM:** Anthropic API (Claude Sonnet 5)
- **Embeddings:** `paraphrase-multilingual-MiniLM-L12-v2` (Sentence Transformers, corre localmente, sin costo por request)
- **Base vectorial:** ChromaDB (persistente, local)
- **Interfaz:** Streamlit
- **Extracción de PDF:** pypdf

## Cómo correrlo

```bash
# 1. Cloná el repo
git clone https://github.com/caraqueleonardoAlfredo/ai-doc-rag-chat.git
cd ai-doc-rag-chat

# 2. Creá el entorno virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Instalá dependencias
pip install -r requirements.txt

# 4. Configurá tu API key
cp .env.example .env
# Completá ANTHROPIC_API_KEY= en el archivo .env con tu propia key

# 5. Indexá el documento (primera vez, o cada vez que quieras reindexar)
python main.py

# 6. Levantá la interfaz de chat
streamlit run app.py
```

Abrí `http://localhost:8501` en el navegador.

## Cómo funciona (arquitectura)

```
PDF
 │
 ▼
Extracción de texto (pypdf) → Chunking (500 caracteres, overlap 50)
 │
 ▼
Embeddings (paraphrase-multilingual-MiniLM-L12-v2) → ChromaDB (persistente)
 │
 ▼
Pregunta del usuario
 │
 ▼
Búsqueda semántica (top-5 chunks) + filtro por distancia
 │
 ▼
¿Hay contexto relevante?
 │             │
 no            sí
 │             │
 ▼             ▼
"No lo sé"   Claude Sonnet 5 genera la respuesta
             basándose ÚNICAMENTE en los chunks recuperados
```

## Métricas de recuperación (recall)

Este fue el corazón del trabajo de este proyecto: no me quedé con el primer resultado, medí, diagnostiqué, y ajusté.

| Iteración | Modelo de embeddings | k | Recall |
|---|---|---|---|
| 1 | `all-MiniLM-L6-v2` (inglés) | 3 | 0.29 |
| 2 | `paraphrase-multilingual-MiniLM-L12-v2` | 3 | 0.57 |
| 3 | `paraphrase-multilingual-MiniLM-L12-v2` | 5 | **0.71** |

**Medido sobre un mini dataset de 7 preguntas con respuesta conocida** (`eval_dataset.py`), verificando si una palabra clave específica del texto original aparecía entre los chunks recuperados.

**Diagnóstico:** el salto más grande (0.29 → 0.57) no vino de ajustar un parámetro, sino de identificar que el modelo de embeddings original (`all-MiniLM-L6-v2`) fue entrenado mayormente en inglés, y subestimaba la similitud semántica entre textos en español — aunque el contenido correcto existiera en la base, casi nunca aparecía entre los resultados más cercanos. Cambiar a un modelo multilingüe resolvió la causa raíz, no el síntoma.

**Limitación conocida:** con recall = 0.71, todavía hay casos borde donde la búsqueda semántica pura no alcanza (por ejemplo, preguntas que usan sinónimos muy alejados del texto original, como "clima" en vez de "verano"). Un sistema de búsqueda híbrida (semántica + palabras clave) resolvería esto — queda anotado en próximos pasos.

## Manejo de casos sin contexto relevante

El sistema filtra los resultados por distancia semántica antes de generar una respuesta. Si ningún chunk recuperado es suficientemente relevante, responde explícitamente que no tiene esa información, en vez de alucinar:

> **Vos:** ¿Cuál es la capital de Francia?
> **Chat:** No lo sé. El contexto proporcionado trata sobre el cuento "El Patito Feo" de Hans Christian Andersen y no contiene información sobre la capital de Francia.

## Lo que aprendí

- **El modelo de embeddings es tan importante como el resto del pipeline.** Un modelo mal elegido para el idioma del contenido puede hacer que un RAG "funcione" técnicamente pero recupere mal, sin que sea evidente hasta que lo medís.
- **Medir recall con un dataset propio, aunque sea chico, revela problemas invisibles a simple vista.** Probando manualmente con 2-3 preguntas, el sistema parecía funcionar bien; midiendo con 7 casos definidos de antemano, apareció un problema real.
- **Los efectos secundarios a nivel de módulo son peligrosos.** Tuve un bug donde borrar y recrear la colección de Chroma vivía fuera del bloque `if __name__ == "__main__":` — funcionaba perfecto corriendo `main.py` directo, pero rompía todo en silencio cuando `app.py` importaba ese mismo archivo, porque el borrado se ejecutaba sin que nadie volviera a llenar la base. Fue un buen recordatorio de que "funciona en un contexto" no es lo mismo que "funciona siempre".
- **La transparencia (mostrar las fuentes) es una feature, no un detalle estético.** Exponer los fragmentos usados en cada respuesta convierte una caja negra en un sistema auditable — algo que un reclutador nota inmediatamente.

## Próximos pasos

- [ ] Búsqueda híbrida (semántica + palabras clave) para cubrir los casos donde la similitud semántica pura falla
- [ ] Soportar múltiples documentos indexados simultáneamente, no solo uno
- [ ] Agregar tests automatizados que corran `calcular_recall_at_k` como parte de un pipeline de CI

---

Parte de mi roadmap de AI Engineer, construido con proyectos prácticos de dificultad creciente. Construido por Leonardo Alfredo Caraque — [GitHub](https://github.com/caraqueleonardoAlfredo)