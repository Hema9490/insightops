# InsightOps — Cloud-Deployed Analytics & Automation Platform

Users log in, submit/track orders, view live analytics on a dashboard,
get automated daily email reports, and the system auto-flags unusual
spikes/drops in order volume and revenue using an IsolationForest model.

**Stack:** Flask · PostgreSQL · Redis · Celery · JWT Auth · React (Vite) ·
Docker · GitHub Actions · scikit-learn

## What's included

```
insightops/
├── backend/           Flask API (auth, orders, analytics, admin)
│   ├── app/
│   │   ├── auth/       register, login, refresh, /me
│   │   ├── orders/     CRUD for orders (role-scoped)
│   │   ├── analytics/  summary, timeseries, anomalies (Redis-cached)
│   │   ├── admin/      user list + role management (admin-only)
│   │   ├── ml/          IsolationForest anomaly detection
│   │   ├── tasks.py     Celery task: daily report + anomaly scan + email
│   │   └── celery_app.py
│   ├── seed.py         sample data generator (45 days, incl. 2 spikes)
│   ├── tests/          pytest — already passing
│   └── Dockerfile
├── frontend/           React + Vite (login/register, dashboard, orders, admin)
│   └── Dockerfile      builds to static files, served by nginx
├── docker-compose.yml  postgres + redis + api + worker + beat + frontend
└── .github/workflows/ci.yml   tests + docker build on every push
```

Everything has been smoke-tested: the Flask app factory loads all routes,
the pytest suite passes, and the anomaly detector correctly flags injected
spikes in sample data.

---

## 1. Run it locally (recommended first step)

You need Docker + Docker Compose installed. Nothing else.

```bash
cd insightops
docker compose up --build
```

This starts 6 containers: `postgres`, `redis`, `api` (Flask/gunicorn),
`worker` (Celery), `beat` (Celery scheduler), `frontend` (nginx).

Once it's up:

```bash
# create tables + load 45 days of sample orders (with 2 artificial spikes)
docker compose exec api python seed.py
```

Then open **http://localhost** — log in with `admin@insightops.com` /
`admin123` (created by the seed script), or register your own account
at `/register`.

- Frontend: http://localhost
- API directly: http://localhost:5000/api/health
- The dashboard's anomaly list will show the 2 seeded spikes once you
  either wait for the daily Celery beat task or trigger it manually:

```bash
docker compose exec worker python -c "from app.tasks import generate_daily_report; generate_daily_report()"
```

### Email reports (optional for local dev)
Reports work without SMTP configured — they just print to the `worker`
container's logs instead of sending. To actually receive emails, set
`MAIL_USERNAME` / `MAIL_PASSWORD` / `REPORT_RECIPIENTS` in `backend/.env`
(a Gmail App Password works well) and restart the `worker`/`beat` containers.

---

## 2. Push to GitHub

```bash
cd insightops
git init
git add .
git commit -m "Initial commit: InsightOps platform"
git branch -M main
git remote add origin https://github.com/<your-username>/insightops.git
git push -u origin main
```

`.gitignore` already excludes `.env` files, so your local secrets won't
be committed — but **do not commit real credentials**. The `.env` files
currently in your local folder are copies of `.env.example` with
placeholder values; that's fine to keep locally.

The CI workflow (`.github/workflows/ci.yml`) will run automatically on
push: backend tests (pytest), frontend build, and both Docker images
build. Check the **Actions** tab on GitHub after pushing to confirm it's
green.

---

## 3. Deploying to AWS

This is the part most people get wrong on the first try — go in this
order and test each piece before moving to the next.

### Step A — RDS (PostgreSQL)
1. AWS Console → RDS → Create database → PostgreSQL → Free tier (or
   `db.t3.micro` for a real deployment).
2. DB name: `insightops`, master username: `insightops`, set a strong
   password.
3. Under "Connectivity", note the **endpoint** once it's created
   (looks like `insightops.xxxxx.us-east-1.rds.amazonaws.com`).
4. Edit the RDS security group to allow inbound port `5432` **only**
   from your EC2 instance's security group (not `0.0.0.0/0`).

### Step B — ElastiCache (Redis)
1. AWS Console → ElastiCache → Create Redis cluster → `cache.t3.micro`.
2. Note the **primary endpoint**.
3. Its security group should likewise only allow inbound `6379` from
   your EC2 security group.

### Step C — EC2 (runs Docker Compose)
1. Launch an EC2 instance — Ubuntu 24.04, `t3.small` or larger (Celery
   + Flask + nginx together need more than `t2.micro` in practice).
2. Open a security group allowing inbound `22` (SSH, your IP only),
   `80` (HTTP), and `443` if you add TLS later.
3. SSH in and install Docker:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-plugin
   sudo usermod -aG docker $USER   # log out/in after this
   ```
4. Clone your repo:
   ```bash
   git clone https://github.com/<your-username>/insightops.git
   cd insightops
   ```
5. Create `backend/.env` on the server with **real** values:
   ```
   SECRET_KEY=<generate a long random string>
   JWT_SECRET_KEY=<a different long random string>
   DATABASE_URL=postgresql://insightops:<password>@<rds-endpoint>:5432/insightops
   REDIS_URL=redis://<elasticache-endpoint>:6379/0
   CELERY_BROKER_URL=redis://<elasticache-endpoint>:6379/1
   CELERY_RESULT_BACKEND=redis://<elasticache-endpoint>:6379/2
   MAIL_SERVER=smtp.gmail.com
   MAIL_PORT=587
   MAIL_USERNAME=<your email>
   MAIL_PASSWORD=<gmail app password>
   MAIL_FROM=<your email>
   REPORT_RECIPIENTS=<who gets the daily report>
   CORS_ORIGINS=*
   ```
6. Since you're now using RDS/ElastiCache instead of local containers,
   remove the `postgres` and `redis` services from `docker-compose.yml`
   on the server (or leave them — they just won't be used if `.env`
   points elsewhere; removing them saves memory on a small instance).
7. Start it:
   ```bash
   docker compose up -d --build
   docker compose exec api flask db upgrade   # or python seed.py for demo data
   ```
8. Visit `http://<ec2-public-ip>` — you should see the login page.

### Step D — Point CI/CD at it (optional but you asked for this)
The `.github/workflows/ci.yml` file has a commented-out deploy job at
the bottom. To activate auto-deploy on every push to `main`:

1. In your GitHub repo → Settings → Secrets and variables → Actions,
   add: `EC2_HOST` (public IP), `EC2_USER` (`ubuntu`), `EC2_SSH_KEY`
   (the private key content for that instance — generate a dedicated
   deploy key, don't reuse your personal one).
2. Uncomment the "Deploy to EC2 over SSH" block in `ci.yml`.
3. Push to `main` — GitHub Actions will SSH in, pull, and rebuild.

(The ECR push steps are also stubbed in there if you'd rather pull
prebuilt images than rebuild on the EC2 box — that needs an ECR repo
and the `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` secrets too. Not
required to get a working deployment — the SSH-and-rebuild path above
is simpler for a first deploy.)

---

## What to do next, in order

1. **Run it locally with `docker compose up --build`** and confirm you
   can register, log in, add orders, and see the dashboard. Don't skip
   this — debugging is far easier locally than on EC2.
2. **Push to GitHub** and confirm the CI Actions tab goes green.
3. **Spin up RDS + ElastiCache + EC2** and deploy manually via SSH
   (Step C above) before trying to automate it.
4. Once manual deploy works, wire up the GitHub Actions auto-deploy
   (Step D).
5. Nice-to-haves once the core is solid and demoable: HTTPS via
   Let's Encrypt/Certbot on the EC2 nginx, a proper domain name,
   moving secrets into AWS Secrets Manager instead of a plaintext
   `.env`, and an actual `alembic`/`flask db migrate` migration history
   (right now `flask db upgrade` runs against an empty migrations
   folder — run `flask db init && flask db migrate -m "init"` once
   locally and commit the generated `migrations/` folder before your
   first real deploy).
