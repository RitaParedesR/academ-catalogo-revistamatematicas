
import json
import requests
import time
import csv
from bs4 import BeautifulSoup

# 1. Leer el HTML local
with open("index.html", "r", encoding="utf-8") as archivo:
    contenido = archivo.read()

# 2. Localizar y convertir el JSON
posicion = contenido.find("const DATA = ")

if posicion == -1:
    raise ValueError("No se encontraron los datos de ACADEM")

posicionJson = posicion + len("const DATA = ")
datos, fin = json.JSONDecoder().raw_decode(contenido[posicionJson:])

articulos = datos["articles"]
resultados = []

# 3. Recorrer todos los artículos
for i, articulo in enumerate(articulos, start=1):

    url = articulo["url"]
    resumen = ""
    keywords = ""
    estado = "Pendiente"

    print(f"[{i}/{len(articulos)}] {articulo['title']}")

    try:
        respuesta = requests.get(url, timeout=20)
        respuesta.raise_for_status()

        soup = BeautifulSoup(respuesta.text, "html.parser")

        # 4. Buscar el resumen
        seccionResumen = soup.find("section", class_="abstract")

        if seccionResumen is not None:
            parrafos = seccionResumen.find_all("p")

            resumen = "\n".join(
                p.get_text(" ", strip=True) for p in parrafos
            ).strip()

            # Algunos resúmenes no utilizan párrafos
            if not resumen:
                encabezado = seccionResumen.find("h2")

                if encabezado is not None:
                    encabezado.decompose()

                resumen = seccionResumen.get_text(" ", strip=True)

        # 5. Buscar palabras clave como alternativa
        if resumen:
            estado = "Resumen disponible"

        else:
            seccionKeywords = soup.find(
                "section", class_="keywords"
            )

            if seccionKeywords is not None:
                etiqueta = seccionKeywords.find(
                    "span", class_="value"
                )

                if etiqueta is not None:
                    keywords = etiqueta.get_text(" ", strip=True)

            if keywords:
                estado = "Solo palabras clave"
            else:
                estado = "Revisión manual"

    except requests.exceptions.RequestException as error:
        estado = "Error de conexión o HTTP"
        print(f"Error: {error}")

    # 6. Guardar la información
    resultado = {
        "titulo": articulo["title"],
        "autores": articulo["authors"],
        "anio": articulo["year"],
        "categoria_actual": articulo["category"],
        "categoria_secundaria": articulo.get("sec", ""),
        "url": url,
        "resumen": resumen,
        "palabras_clave": keywords,
        "estado": estado
    }

    resultados.append(resultado)

    print(f"Estado: {estado}\n")

    # Guardar avances después de cada artículo
    with open("metadatos.json", "w", encoding="utf-8") as archivo:
        json.dump(
            resultados,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    # Evitar saturar el servidor
    time.sleep(2)

# 7. Exportar a CSV
if resultados:
    with open(
        "metadatos.csv",
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=resultados[0].keys()
        )

        escritor.writeheader()
        escritor.writerows(resultados)

# 8. Mostrar estadísticas
print("\n--- EXTRACCIÓN FINALIZADA ---")
print("Total procesados:", len(resultados))

estados = {}

for resultado in resultados:
    estado = resultado["estado"]
    estados[estado] = estados.get(estado, 0) + 1

for estado, cantidad in estados.items():
    print(f"{estado}: {cantidad}")

print("\nArchivos generados:")
print("metadatos.json")
print("metadatos.csv")
