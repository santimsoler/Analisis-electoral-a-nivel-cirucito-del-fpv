# ===== CELDA COLAB 6: escuelas y mesas de Goya (Junta Electoral de Corrientes, "Despliegue y repliegue de urnas") =====
import io, os, re, time, zipfile, requests
import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pdfplumber"], check=False)
import pdfplumber

OUT = "goya_mesas"; os.makedirs(OUT, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (investigacion censo Goya)"}
LOG = []
def log(m): print(m); LOG.append(str(m))

# PDFs conocidos (eleccion provincial 11/06/2023) + los que aparezcan en las paginas de la Junta Electoral
pdfs = {"https://juscorrientes.gov.ar/wp-content/uploads/sin-categoria/pdf/2023/Despliegue-y-Repliegue-de-URNAS-11-06-2023-Linea-1-a-5.pdf",
        "https://juscorrientes.gov.ar/wp-content/uploads/sin-categoria/pdf/2023/Despliegue-y-Repliegue-de-URNAS-11-06-2023-Linea-11-a-97.pdf"}
for pag in ["https://juscorrientes.gov.ar/junta-electoral/", "https://juscorrientes.gov.ar/junta-electoral/elecciones-2023/",
            "https://juscorrientes.gov.ar/junta-electoral/elecciones-2025/", "https://juscorrientes.gov.ar/elecciones-2023/"]:
    try:
        r = requests.get(pag, headers=H, timeout=120)
        if r.status_code == 200:
            for u in re.findall(r'href="([^"]+\.pdf)"', r.text, re.I):
                if re.search(r"urna|mesa|escuela|despliegue|ubicaci|circuito", u, re.I):
                    pdfs.add(u if u.startswith("http") else "https://juscorrientes.gov.ar" + u)
        log(f"  {pag}: {r.status_code}")
    except Exception as e:
        log(f"  {pag}: {type(e).__name__}")
log(f"PDFs a revisar: {len(pdfs)}")

for u in sorted(pdfs):
    try:
        r = requests.get(u, headers=H, timeout=300)
        if r.status_code != 200: log(f"  {r.status_code} {u}"); continue
        nombre = os.path.basename(u)
        texto = []
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            for i, p in enumerate(pdf.pages):
                t = p.extract_text() or ""
                if re.search(r"GOYA|CAROLINA|SAN ISIDRO|BUENA VISTA|IFR[AÁ]N", t, re.I):
                    texto.append(f"=== {nombre} pagina {i + 1}\n{t}")
        if texto:
            open(f"{OUT}/{nombre}.txt", "w").write("\n\n".join(texto))
            open(f"{OUT}/{nombre}", "wb").write(r.content)
        log(f"  {nombre}: paginas con Goya {len(texto)}")
    except Exception as e:
        log(f"  error {type(e).__name__} {u}")
    time.sleep(1)

open(f"{OUT}/log.txt", "w").write("\n".join(LOG))
with zipfile.ZipFile("goya_mesas.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in os.listdir(OUT): z.write(os.path.join(OUT, f), f)
print("\nLISTO -> goya_mesas.zip", round(os.path.getsize("goya_mesas.zip") / 1e6, 2), "MB")
from google.colab import files
try:
    files.download("goya_mesas.zip")
except Exception as e:
    print("No se pudo bajar automaticamente:", e)
print("Si no se descarga: icono de carpeta a la izquierda -> goya_mesas.zip -> tres puntitos -> Descargar")
