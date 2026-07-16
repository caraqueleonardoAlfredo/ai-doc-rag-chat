"""
Mini dataset de evaluación para medir el recall@k del sistema RAG.
Cada caso tiene una pregunta y una palabra clave que DEBE aparecer
en el chunk correcto, según el texto de "El Patito Feo" (Andersen).

Las palabras clave fueron confirmadas contra el texto real extraído
del PDF (chunks impresos) y las respuestas ya generadas por el RAG.
"""

mini_dataset = [
    {
        "pregunta": "¿Cómo era el clima al principio del cuento?",
        "palabra_clave": "verano",
        # confirmado: primer chunk impreso -> "Era verano, y la región..."
    },
    {
        "pregunta": "¿Qué idioma hablaba la cigüeña?",
        "palabra_clave": "egipcio",
        # confirmado: primer chunk impreso -> "parloteando en egipcio"
    },
    {
        "pregunta": "¿Qué apiló el campesino sobre las praderas?",
        "palabra_clave": "heno",
        # confirmado: primer chunk impreso -> "El heno había sido apilado"
    },
    {
        "pregunta": "¿Dónde cayó el patito feo cuando huyó asustado en la casa del campesino?",
        "palabra_clave": "manteca",
        # confirmado: respuesta del RAG -> "cayó dentro de la cuba de la manteca"
    },
    {
        "pregunta": "¿Qué le ofrecieron los gansos silvestres al patito feo?",
        "palabra_clave": "gansitas",
        # confirmado: respuesta del RAG -> "gansitas silvestres cerca con las que podría probar suerte"
    },
    {
        "pregunta": "¿Qué querían hacer los niños de la casa con el patito?",
        "palabra_clave": "jugar",
        # confirmado: respuesta del RAG -> "Los niños quisieron jugar con él"
    },
    {
        "pregunta": "¿Cómo describían los animales al patito feo?",
        "palabra_clave": "feo",
        # confirmado: aparece repetidamente en título y texto ("tan feo")
    },
]