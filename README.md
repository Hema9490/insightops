# InsightOps: Analytics & Automation Platform
![CI](https://github.com/Hema9490/insightops/actions/workflows/ci.yml/badge.svg)


**Live demo:** https://insightops-web.onrender.com
(Hosted on Render's free plan, so the first load can take up to 50 seconds.)

![Dashboard](Screenshot%202026-12-08%20104948.png)

Users log in, submit and track orders, and view analytics on a dashboard. An IsolationForest model flags unusual spikes in daily order volume.

## Tech stack
- **Frontend:** React (Vite), Recharts
- **Backend:** Flask, SQLAlchemy, JWT authentication with admin/user roles
- **Data:** PostgreSQL, Redis caching
- **Background jobs:** Celery worker and beat scheduler (daily report + anomaly scan)
- **ML:** scikit-learn IsolationForest
- **DevOps:** Docker, Docker Compose, GitHub Actions CI, deployed on Render

## Features
- Register and log in; the first registered user becomes admin
- Role-based access: users see their own orders, admins see all orders and manage roles
- Dashboard with total orders, revenue and a 30-day orders chart
- Anomaly alerts for unusual daily order counts
- Redis-cached analytics endpoints, invalidated when orders change
- CI pipeline: backend tests, frontend build and Docker image builds on every push

## Run locally
Requires Docker and Docker Compose.

    docker compose up --build
    docker compose exec api python seed.py

Open http://localhost and log in with `admin@insightops.com` / `admin123`.

## Deployment notes
- The live demo runs the Flask API, PostgreSQL and Redis on Render.

**Demo login:** `demo@insightops.com` / `Demo@12345`

- The Celery worker and beat scheduler are included in `docker-compose.yml`. The free live demo runs without them, so demo anomalies are generated once by an admin-only `/api/admin/seed` endpoint.

## Project structure
    backend/    Flask API (auth, orders, analytics, admin, ml, Celery tasks)
    frontend/   React + Vite app
    .github/    CI workflow

## Planned improvements
- TypeScript frontend
- More backend tests and coverage reporting
- Database migrations
- Better anomaly detection using more features than daily order count
