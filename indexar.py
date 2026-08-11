from main import cargar_pdf, trocear_texto, guardar_chunks

if __name__ == "__main__":
    texto = cargar_pdf("docs/el_patito_feo_andersen.pdf")
    chunks = trocear_texto(texto)
    guardar_chunks(chunks, nombre_documento="patito_feo")
    print(f"Indexados {len(chunks)} chunks en Chroma.")