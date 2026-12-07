# Setup — run locally

Status: living · 2026-12-07

## Prerequisites
- Python 3.10+ · Flutter 3.x (app) · Node (DrawDB GUI optional)

## App (legacy Flask engine — current runtime)
```bash
./setup.sh    # or setup.bat
./run.sh      # python legacy/src/app.py --db legacy/data/bonds.db
```

## Tests
```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest legacy/tests/ -q
```

## Database design check
```bash
cd docs/database_design/liquibase
liquibase --changeLogFile=db.changelog-master.yaml --classpath=lib/sqlite-jdbc-3.47.1.0.jar validate
```

## DrawDB (optional)
```bash
cd ~/tools/drawdb-mcp && node apps/backend/dist/main-http.js --port 3000 &
pnpm gui:dev   # http://localhost:5173
```

See also root `README.md` and `RELEASING.md`.
