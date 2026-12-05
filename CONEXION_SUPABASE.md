# Ejecutar Actividad 1
1. Extrae el ZIP y abre Evolve_Project-main en VS Code. Selecciona Python 3.12 (recomendado por README).
2. Edita env/conect.env, sustituyendo la URI de ejemplo por la real: Supabase > Connect > Session pooler > URI. Codifica caracteres especiales de la contraseña si corresponde. No subas el archivo a GitHub.
3. Abre notebooks/04_eda_contratos_deudas.ipynb. Ejecuta la primera celda de instalación, reinicia el kernel si hace falta y ejecuta las demás en orden. Alternativa: python -m pip install -r requirements-eda.txt.
4. Si faltan tablas, revisa permisos y esquemas. Si hay nombres de columnas distintos, ajusta el diccionario manual de la sección de gráficos.
5. No se han validado credenciales reales ni esquema remoto: el ZIP original contiene marcadores de ejemplo. No se generan resultados inventados. Las tablas se cargan completas; si son muy grandes, adaptar a agregaciones SQL o lotes.
