# Chat with Your PDF — RAG con subida dinámica de documentos

> Herramienta de preguntas y respuestas sobre cualquier documento PDF que el usuario suba, con recuperación semántica (RAG) y aislamiento por sesión. Las respuestas están ancladas exclusivamente en el contenido real del documento — si la información no está, el sistema lo dice explícitamente en vez de inventar.

![python](https://img.shields.io/badge/python-3.13-blue) ![status](https://img.shields.io/badge/status-funcional-brightgreen) ![api](https://img.shields.io/badge/API-Anthropic-8A2BE2) ![vectordb](https://img.shields.io/badge/vectorDB-ChromaDB-orange) ![ui](https://img.shields.io/badge/UI-Streamlit-FF4B4B)

## Demo

Probado con un modelo real de contrato de alquiler argentino (actualizado a la normativa vigente, DNU 70/2023):

![Chat respondiendo sobre el contrato de alquiler, incluyendo un rechazo correcto ante una pregunta fuera de contexto](docs/demo-contrato.png)

**Lo que muestra la captura, en detalle:**

> **Pregunta:** ¿Cuál es el monto máximo que me pueden pedir de depósito en garantía?
> **Respuesta:** El depósito en garantía no podrá ser mayor a un (1) mes de alquiler, conforme al artículo 1194 del Código Civil y Comercial de la Nación.

> **Pregunta:** ¿Cuál es la capital de Francia?
> **Respuesta:** No lo sé. El contexto proporcionado corresponde a un contrato de locación para uso habitacional y no contiene información sobre la capital de Francia.

El segundo caso es tan importante como el primero: el sistema reconoce los límites de lo que sabe y se niega a inventar, algo especialmente crítico al trabajar con documentos legales reales.

## Por qué este proyecto

RAG genérico sobre un documento fijo demuestra la técnica, pero no resuelve un problema reconocible. Esta versión permite subir **cualquier PDF** (contratos, manuales, papers) y obtener respuestas confiables sobre su contenido específico — con aislamiento entre usuarios, para que sea seguro de exponer como herramienta pública, no solo como demo personal.

## Stack

- **Lenguaje:** Python 3.13
- **LLM:** Anthropic API (Claude Sonnet 5)
- **Embeddings:** `paraphrase-multilingual-MiniLM-L12-v2` (local, sin costo por request)
- **Base vectorial:** ChromaDB (una colección aislada por sesión de usuario)
- **Interfaz:** Streamlit, con subida de archivos en tiempo real
- **Extracción de PDF:** pypdf
- **Contenerización:** Docker

## Cómo correrlo

```bash
git clone https://github.com/caraqueleonardoAlfredo/ai-doc-rag-chat.git
cd ai-doc-rag-chat

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Completá ANTHROPIC_API_KEY= en .env

streamlit run app.py
```

Abrí `http://localhost:8501`, subí un PDF (máximo 30 páginas) desde la barra lateral, y empezá a preguntar.

## Arquitectura

```
Usuario abre la app → se genera un session_id único (UUID)
                              │
                              ▼
                  Sube un PDF (máx. 30 páginas)
                              │
                              ▼
        Chunking (500 caracteres, overlap 50) + embeddings
                              │
                              ▼
     Colección de Chroma exclusiva para esa sesión (sesion_<uuid>)
                              │
                              ▼
                  Usuario hace una pregunta
                              │
                              ▼
        Búsqueda semántica (top-5) + filtro por distancia
                              │
                    ┌─────────┴─────────┐
                   no                   sí
                    │                    │
                    ▼                    ▼
              "No lo sé"      Claude Sonnet 5 genera la respuesta
                              ÚNICAMENTE con el contexto recuperado
```

## Decisiones de diseño

- **Aislamiento por sesión, no una colección compartida.** Cada usuario recibe un `session_id` único (UUID) que nombra su propia colección de Chroma — necesario para que la demo pueda exponerse públicamente sin que el documento de una persona contamine las respuestas de otra.
- **Reindexado en tiempo real, no durante el build de la imagen.** A diferencia de la versión anterior (con un documento fijo indexado en el build de Docker), esta versión procesa el PDF en el momento en que el usuario lo sube — el Dockerfile ya no necesita un paso de indexado previo.
- **Límite de 30 páginas por documento.** Protege el servicio de procesar archivos desproporcionadamente grandes en una demo pública con recursos limitados.
- **Manejo explícito de bloques de razonamiento extendido.** Claude Sonnet 5 puede devolver la respuesta como múltiples bloques (`thinking` + `text`); el código filtra explícitamente el bloque de tipo `text` antes de mostrarlo, evitando un error si el modelo activa razonamiento extendido en una consulta.

## Lo que aprendí

- **Los mismos bugs de manejo de contenido aparecen en proyectos distintos si no se generaliza la solución.** El error de `ThinkingBlock` (intentar leer `.text` de un bloque que no lo tiene) ya se había resuelto en otro proyecto de este portfolio — encontrarlo de nuevo acá confirmó que vale la pena convertir estas soluciones en utilidades reusables, no soluciones puntuales por proyecto.
- **Habilitar subida dinámica de contenido cambia los requisitos de seguridad del proyecto por completo.** Un documento fijo controlado por mí no necesita las mismas protecciones que un sistema donde cualquier usuario sube su propio archivo — de ahí la necesidad de límites de tamaño y aislamiento por sesión antes de siquiera considerar un despliegue público.
- **Verificar con un documento cuyo contenido conozco con precisión (no solo "a ojo") es la única forma confiable de validar un RAG.** Usar un contrato real, leyendo antes cada respuesta esperada, permitió detectar con certeza si el sistema citaba bien cláusulas y artículos específicos, no solo si "sonaba razonable".

## Estado del despliegue

**Todavía no está desplegado públicamente.** A diferencia de otros proyectos de este portfolio, este maneja documentos subidos por el usuario en tiempo real, lo que exige protecciones adicionales antes de exponerlo (límite de solicitudes, límite de tamaño de archivo ya implementado, posible expiración automática de sesiones y limpieza periódica de `chroma_db/`). El despliegue en producción está en progreso.

## Próximos pasos

- [ ] Desplegar en Railway con rate limiting adaptado a subida de archivos
- [ ] Limpieza automática de colecciones de sesión inactivas (evitar crecimiento indefinido de `chroma_db/`)
- [ ] Soportar más de un documento simultáneo por sesión

---

Construido por Leonardo Alfredo Caraque — [GitHub](https://github.com/caraqueleonardoAlfredo)