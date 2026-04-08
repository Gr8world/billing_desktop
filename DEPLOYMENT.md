# Deploy (Free)

Ye project Django app hai. Free deployment ke liye best combo:

- **Database:** Supabase Postgres (free tier)
- **App hosting:** Render (free tier / sleeps) ya PythonAnywhere (free tier)

## Option A: Render + Supabase (Recommended)

### 1) Code GitHub par push karo
- Is folder ko Git repo bana ke GitHub par push karo.

### 2) Supabase par database banao
1. Supabase me new project banao.
2. Project Settings -> Database -> Connection string copy karo.
3. Us string ko Render me env var **`DATABASE_URL`** me paste karo.

### 3) Render par Web Service banao
1. Render -> New -> **Web Service**
2. GitHub repo select karo
3. **Build command**:
   - `sh render-build.sh`
4. **Start command**:
   - `sh start.sh`

### 4) Render env vars set karo
Render -> Environment me ye add karo:
- `DJANGO_DEBUG=0`
- `DJANGO_SECRET_KEY=<new-random-secret>`
- `DJANGO_ALLOWED_HOSTS=<your-render-domain>`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://<your-render-domain>`
- `DATABASE_URL=<supabase-connection-string>`

Optional:
- `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`

### 5) Migrate + admin
Render deploy ke baad:
- `python manage.py createsuperuser` (Render Shell se)

## Option C: Railway + Supabase / Railway Postgres

### 1) Code GitHub par push karo
- Is folder ko Git repo bana ke GitHub par push karo.

### 2) Railway par project banao
1. Railway -> New Project -> **Deploy from GitHub repo**
2. Repo select karo.

### 3) Database choose karo
- **Railway Postgres:** Railway me Postgres add karo; usually `DATABASE_URL` auto set ho jata hai.
- **Supabase Postgres:** Supabase ka connection string lo aur Railway me `DATABASE_URL` set karo.

### 4) Railway env vars set karo (deploy se pehle)
Railway -> Service -> Variables me ye add karo:
- `DJANGO_DEBUG=0`
- `DJANGO_SECRET_KEY=<new-random-secret>`
- `DJANGO_ALLOWED_HOSTS=<railway-domain>`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://<railway-domain>`
- `DATABASE_URL=<postgres-connection-string>` (agar auto set nahi hua)

**Railway domain**: Railway -> Service -> Settings/Networking -> Domains me jo domain mile, wahi use karo.

### 5) Start command
Railway -> Service -> Settings me **Start Command**:
- `sh start.sh`

### 6) Admin user
Deploy ke baad Railway shell/console me:
- `python manage.py createsuperuser`

## Option D: Koyeb + Supabase / Neon (Docker)

### 1) GitHub par push
- Repo GitHub par push hona chahiye (Koyeb GitHub se deploy karta hai).

### 2) Postgres ready karo
- Supabase ya Neon me Postgres project banao.
- Connection string ko `DATABASE_URL` ke liye copy kar lo.

### 3) Koyeb me service banao (Dockerfile)
1. Koyeb -> Create App/Service -> **GitHub**
2. Repo select karo
3. Builder/Runtime me **Dockerfile** choose karo (repo me `Dockerfile` already hai).
4. Exposed port: Koyeb jo `PORT` dega, app `start.sh` usi par bind karega.

### 4) Koyeb env vars set karo
Koyeb -> Service -> Environment/Variables me:
- `DJANGO_DEBUG=0`
- `DJANGO_SECRET_KEY=<new-random-secret>`
- `DJANGO_ALLOWED_HOSTS={{ KOYEB_PUBLIC_DOMAIN }}`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://{{ KOYEB_PUBLIC_DOMAIN }}`
- `DATABASE_URL=<postgres-connection-string>`

### 5) Deploy + admin user
- Deploy ke baad superuser banana easiest: apne PC par same `DATABASE_URL` set karke run karo:
  - `python manage.py migrate`
  - `python manage.py createsuperuser`

## Option B: PythonAnywhere (Simple)
1. PythonAnywhere account banao (free plan).
2. Web app create karo (Manual config / Django).
3. Code upload (git clone / upload).
4. Virtualenv me `pip install -r requirements.txt`
5. Env vars set karo (same as `.env.example`)
6. Static files mapping set karo (`/static/` -> `staticfiles/` after collectstatic).

## Notes (Important)
- **Media uploads** (`media/`): free hosting par often persistent nahi hota. Logo/product images ke liye aage chalke cloud storage (Cloudinary/S3/Supabase Storage) use karna padega.
- `DJANGO_SECRET_KEY` production me required hai, warna app start nahi hogi.
