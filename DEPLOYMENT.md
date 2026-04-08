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
   - `bash render-build.sh`
4. **Start command**:
   - `bash start.sh`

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
- `bash start.sh`

### 6) Admin user
Deploy ke baad Railway shell/console me:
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
