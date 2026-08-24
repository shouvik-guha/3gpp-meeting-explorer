# 3GPP Explorer V3

Docker-first 3GPP RAN1/RAN2/RAN3 meeting and TDoc explorer.

## Architecture

- React + Vite frontend: `http://localhost:5173`
- FastAPI backend: `http://localhost:8000`
- PostgreSQL: `localhost:5432` (internal application connection)
- Scheduled sync: 00:00 / 06:00 / 12:00 / 18:00 Asia/Kolkata

## Start

From the project root:

```powershell
docker compose up --build
```

Then open:

- UI: http://localhost:5173
- API docs: http://localhost:8000/docs
- API health: http://localhost:8000/api/health
- Tree: http://localhost:8000/api/tree/root

The backend performs an initial background 3GPP Dynareport sync at startup. The UI tree is built from the meetings stored in PostgreSQL.

## Stop

```powershell
docker compose down
```

To remove the database volume too:

```powershell
docker compose down -v
```

## V3 fixes

- Removed the broken `@ag-grid-community/*` package imports.
- Uses `ag-grid-community` + `ag-grid-react`, pinned to 36.1.0.
- Removed duplicate database model implementations.
- Added the missing tree API endpoints used by the frontend.
- Added PostgreSQL as a Docker service.
- Added backend/database health checks and startup ordering.
- Added a real backend health/status indicator.
