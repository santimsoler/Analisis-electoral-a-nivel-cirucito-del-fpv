# ===== CELDA COLAB 6b: probar los PDF de urnas que faltan (lineas 6 a 10 de 2023 y rutas 2025) =====
import io, os, re, zipfile, requests, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pdfplumber"], check=False)
import pdfplumber

OUT = "goya_mesas2"; os.makedirs(OUT, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36",
     "Accept": "text/html,application/pdf,*/*", "Accept-Language": "es-AR,es;q=0.9", "Referer": "https://juscorrientes.gov.ar/"}
base23 = "https://juscorrientes.gov.ar/wp-content/uploads/sin-categoria/pdf/2023/Despliegue-y-Repliegue-de-URNAS-11-06-2023-"
cands = [base23 + f"Linea-{a}-a-{b}.pdf" for a in range(5, 8) for b in range(8, 12)] + [base23 + f"Linea-{a}.pdf" for a in range(6, 11)]
for anio, fecha in [("2025", "31-08-2025"), ("2025", "26-10-2025")]:
    for carpeta in ["sin-categoria/pdf/2025", f"junta-electoral/elecciones-{anio}/pdf/{anio}"]:
        for lin in ["Linea-1-a-5", "Linea-6-a-10", "Linea-11-a-97", "Linea-1-a-10"]:
            cands.append(f"https://juscorrientes.gov.ar/wp-content/uploads/{carpeta}/Despliegue-y-Repliegue-de-URNAS-{fecha}-{lin}.pdf")
encontrados = 0
for u in cands:
    try:
        r = requests.get(u, headers=H, timeout=120)
    except Exception as e:
        continue
    if r.status_code != 200 or r.content[:4] != b"%PDF":
        continue
    nombre = os.path.basename(u); paginas = []
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        for i, p in enumerate(pdf.pages):
            t = p.extract_text() or ""
            if re.search(r"GOYA|CAROLINA|SAN ISIDRO|BUENA VISTA|IFR[AÁ]N", t, re.I):
                paginas.append(f"=== {nombre} pagina {i + 1}\n{t}")
    print(f"{nombre}: {len(paginas)} paginas con Goya")
    if paginas:
        encontrados += 1
        open(f"{OUT}/{nombre}.txt", "w").write("\n\n".join(paginas)); open(f"{OUT}/{nombre}", "wb").write(r.content)
print("PDF con Goya:", encontrados)
with zipfile.ZipFile("goya_mesas2.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in os.listdir(OUT): z.write(os.path.join(OUT, f), f)
if encontrados:
    from google.colab import files
    try: files.download("goya_mesas2.zip")
    except Exception as e: print("Bajalo desde el icono de carpeta:", e)
