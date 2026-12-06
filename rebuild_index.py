"""
Regenera index.html (ACADEM) con las categorías definidas abajo.
Uso: python rebuild_index.py
(requiere en la misma carpeta: index.html actual y plantilla.html)
Salida: index_nuevo.html  (el original no se toca)
"""
import json, re, unicodedata

ENTRADA = "index.html"
SALIDA = "index_nuevo.html"

# ──────────────────────────────────────────────────────────────
# 1) CATEGORÍAS: aquí se cambia todo. (nombre, color, icono SVG)
# ──────────────────────────────────────────────────────────────
CATEGORIAS = [
    ("Matemática", "#B5453C", '<path d="M4 5h16L12 12l8 7H4"/>'),
    ("Estadística", "#6D55B5", '<path d="M4 20V10m6 10V4m6 16v-7m4 7H2"/>'),
    ("Física", "#283593", '<ellipse cx="12" cy="12" rx="10" ry="4"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(60 12 12)"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(120 12 12)"/>'),
    ("Tecnología e Ingeniería", "#3F7F86", '<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 1v4m6-4v4M9 19v4m6-4v4M1 9h4m-4 6h4m14-6h4m-4 6h4"/>'),
    ("Optimización e Investigación de Operaciones", "#455A64", '<path d="M3 17l6-6 4 4 8-10m-6 0h6v6"/>'),
    ("Agroindustria", "#7A9A1F", '<path d="M12 22V3m0 8C5 11 4 7 4 5c5 0 8 2 8 6zm0 6c7 0 8-4 8-6-5 0-8 2-8 6z"/>'),
    ("Industria", "#8A6D1F", '<path d="M3 21V9l6 4V9l6 4V3h4l2 18z"/>'),
    ("Medio ambiente", "#2E8B57", '<path d="M4 20C2 8 10 3 21 3c0 11-5 19-17 17zm0 0L16 8"/>'),
    ("Economía", "#B8691A", '<path d="M3 20h18M5 16l5-6 4 3 6-8"/>'),
    ("Finanzas", "#1F5C4A", '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="12" cy="12" r="3"/>'),
    ("Salud", "#2E6DA4", '<path d="M12 3v18M3 12h18"/>'),
    ("Educación", "#A8446B", '<path d="M2 9l10-5 10 5-10 5zM6 11v6l6 3 6-3v-6"/>'),
    ("Política y Demografía", "#6B4A33", '<path d="M3 9l9-6 9 6zM5 10v9m7-9v9m7-9v9M3 21h18"/>'),
]

# Renombres de categorías antiguas -> nuevas (también aplica a la secundaria).
# Para FUSIONAR dos categorías, apunta ambas al mismo nombre y deja solo ese en CATEGORIAS.
RENOMBRAR = {
    "Agricultura": "Agroindustria",
    "Naturaleza": "Medio ambiente",
}

# Overrides puntuales por URL (opcional): {"url": "Categoría"}
OVERRIDES = {}

# ──────────────────────────────────────────────────────────────
# 2) Leer datos del index.html actual
# ──────────────────────────────────────────────────────────────
html = open(ENTRADA, encoding="utf-8").read()
i = html.find("const DATA = ")
if i == -1:
    raise SystemExit("No se encontró const DATA en " + ENTRADA)
data, _ = json.JSONDecoder().raw_decode(html[i + len("const DATA = "):])

m = re.search(r'class="brand-logo"\s+src="([^"]+)"', html)
logo = m.group(1) if m else ""

validas = {c[0] for c in CATEGORIAS}
for a in data["articles"]:
    a["category"] = OVERRIDES.get(a["url"], RENOMBRAR.get(a["category"], a["category"]))
    if "sec" in a:
        a["sec"] = RENOMBRAR.get(a["sec"], a["sec"])
        if a["sec"] == a["category"] or a["sec"] not in validas:
            del a["sec"]
    if a["category"] not in validas:
        raise SystemExit(f'Categoría sin definir: "{a["category"]}" en {a["title"]}')

data["categories"] = [{"name": c[0]} for c in CATEGORIAS]
autores = sorted({p[1] for a in data["articles"] for p in a["alist"]},
                 key=lambda s: s.lower())

def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

css_colores = "\n".join(f"    --c-{slug(n)}:{col};" for n, col, _ in CATEGORIAS)
iconos = {n: ic for n, _, ic in CATEGORIAS}

# ──────────────────────────────────────────────────────────────
# 3) Plantilla (archivo separado)
# ──────────────────────────────────────────────────────────────
PLANTILLA = open("plantilla.html", encoding="utf-8").read()

dump = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
out = (PLANTILLA
       .replace("/*__COLORES__*/", css_colores)
       .replace("__LOGO__", logo)
       .replace("__NCAT__", str(len(CATEGORIAS)))
       .replace("__DATA__", dump(data))
       .replace("__AUTHORS__", dump(autores))
       .replace("__ICONOS__", dump(iconos)))

sobrantes = sorted(set(re.findall(r"__[A-Z]+__", out)))
if sobrantes:
    raise SystemExit("Marcadores sin rellenar en la plantilla: " + ", ".join(sobrantes))

open(SALIDA, "w", encoding="utf-8").write(out)

from collections import Counter
print(f"Generado: {SALIDA}")
for n, c in Counter(a["category"] for a in data["articles"]).most_common():
    print(f"  {c:3d}  {n}")
