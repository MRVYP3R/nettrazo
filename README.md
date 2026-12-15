# MapRed

## Ejecutar en VSCode (Windows)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python run.py

En Linux/macOS activa con: source .venv/bin/activate
Abre http://127.0.0.1:5000

## MVC
- Modelo: app/models.py
- Vista: app/templates/ y app/static/
- Controlador: app/controllers.py

Los datos se guardan en mapred.db (respáldalo).
No tiene inicio de sesión: no lo expongas a la red sin agregarlo.
