# 🚛 Yuk Agregatori

O'zbekiston logistika yuklari uchun Telegram bot + Web App agregatori.

## Tizim qismlari

| Qism | Texnologiya | Port |
|------|------------|------|
| Backend API | Django 5 + DRF + PostgreSQL | 8000 |
| Telegram Bot | aiogram 3 | — |
| Scraper (Userbot) | Telethon | — |
| Web App | React 18 + Vite | 3000 |

## Docker'siz lokal ishga tushirish (SQLite)

Docker yoki PostgreSQL kerak emas — `DATABASE_URL` bo'sh bo'lsa loyiha avtomatik **SQLite** ishlatadi.

### Backend (Django)
```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install Django==5.0.6 djangorestframework==3.15.2 `
  djangorestframework-simplejwt==5.3.1 django-cors-headers==4.3.1 `
  python-dotenv==1.0.1 openai==1.35.0 httpx==0.27.0
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
$env:DEBUG="True"; .\venv\Scripts\python.exe manage.py runserver
```
Backend: http://127.0.0.1:8000 · Admin: http://127.0.0.1:8000/admin/

### Frontend (React)
```powershell
cd frontend
npm install
npm run dev
```
Web App: http://localhost:3000 (`/api` so'rovlari avtomatik 8000-portga proksi qilinadi)

### Bot va Scraper (ixtiyoriy, tokenlar kerak)
```powershell
cd bot
python -m venv venv; .\venv\Scripts\pip install -r requirements.txt
.\venv\Scripts\python.exe main.py    # BOT_TOKEN .env da bo'lishi shart
```

> **SQLite cheklovi:** `pg_trgm` trigram "yaqin natijalar" qidiruvi PostgreSQL'da ishlaydi.
> SQLite'da uning o'rniga so'zma-so'z `icontains` fallback avtomatik ishlaydi — funksional, biroz soddaroq.
> PostgreSQL'ga o'tish uchun `.env`'da `DATABASE_URL=postgres://...` kiriting, boshqa o'zgarish shart emas.

---

## Ishga tushirish (Docker bilan)

### 1. `.env` faylini sozlang

```bash
cp .env.example .env
# Keyin .env faylni to'ldiring
```

Zaruriy o'zgaruvchilar:
- `DJANGO_SECRET_KEY` — Django maxfiy kalit
- `BOT_TOKEN` — @BotFather dan olingan token
- `TELETHON_API_ID` / `TELETHON_API_HASH` — my.telegram.org dan
- `OPENAI_API_KEY` — OpenAI API kaliti

### 2. Docker Compose bilan ishga tushiring

```bash
docker-compose up --build
```

### 3. Birinchi marta ishga tushirganda

```bash
# Superuser yarating
docker-compose exec backend python manage.py createsuperuser

# Guruh qo'shing
docker-compose exec backend python manage.py add_source_group -1001234567890 "Yuk Toshkent"

# Boshlang'ich scraping (so'nggi 200 xabar)
docker-compose exec scraper python scraper.py --initial
```

### 4. Eski e'lonlarni arxivlash (cron)

```bash
# Har 6 soatda ishga tushirish uchun crontab'ga qo'shing:
0 */6 * * * docker-compose exec backend python manage.py archive_old_listings
```

## Admin panel

`http://localhost:8000/admin/` — guruhlar va e'lonlarni boshqarish uchun.

## API hujjatlar

### Autentifikatsiya
```
POST /api/auth/telegram/
Body: {"init_data": "<Telegram WebApp initData>"}
Returns: {"access": "<JWT>", "profile": {...}}
```

### Qidiruv
```
GET /api/cargo/search/?origin=Toshkent&destination=Samarqand&cargo_type=sement
GET /api/cargo/ai-search/ + Body: {"text": "Toshkentdan Samarqandga 10 tonna sement"}
```

## Xavfsizlik eslatmalari

- `scraper/session/*.session` fayllarini hech qachon git'ga commit qilmang
- `BOT_TOKEN` va `OPENAI_API_KEY` ni `.env` faylda saqlang
- Production'da `DEBUG=False` va `ALLOWED_HOSTS` ni to'g'ri sozlang
- `/api/internal/` endpointlarini nginx orqali faqat ichki tarmoqga cheklang
