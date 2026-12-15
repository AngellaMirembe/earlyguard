# WAMP Server (MySQL / phpMyAdmin) Local Database Setup Guide

Your workstation has **WAMP Server** installed at `C:\wamp64` (MySQL 8.4.7).  
Follow these exact steps to run **EarlyGuard** directly on your local **WAMP MySQL** database.

---

## Step 1: Start WAMP Server
1. Open **Wampserver64** from your Start Menu / Desktop and wait until the WAMP tray icon turns **green**.
2. Open **phpMyAdmin** in your browser: `http://localhost/phpmyadmin`
   - Default WAMP username: `root`
   - Default WAMP password: *(blank — leave empty unless you configured one)*

---

## Step 2: Import the Complete EarlyGuard SQL Database
We generated a complete, ready-to-import MySQL 8.x SQL file containing the `earlyguard` database, all **31 normalized InnoDB tables**, indexes, foreign keys, and **seeded sample data** (including all 7 accounts with Argon2id password hashes):

**File to import:**
`c:\Users\DELL\Desktop\huawei\earlyguard\database\wamp_earlyguard.sql`

In **phpMyAdmin**:
1. Click the **Import** tab at the top (you don't even need to create the database first — the SQL file runs `CREATE DATABASE IF NOT EXISTS earlyguard` automatically!).
2. Click **Choose File** and select `earlyguard\database\wamp_earlyguard.sql`.
3. Scroll down and click **Import / Go**.
4. You will see the **`earlyguard`** database appear on the left with all **31 tables** populated!

*(Alternative via WAMP MySQL CLI):*
```powershell
& "C:\wamp64\bin\mysql\mysql8.4.7\bin\mysql.exe" -u root < "c:\Users\DELL\Desktop\huawei\earlyguard\database\wamp_earlyguard.sql"
```

---

## Step 3: Point EarlyGuard Backend to WAMP MySQL
Copy `earlyguard\backend\.env.wamp.example` to `earlyguard\backend\.env`:

```env
DATABASE_URL=mysql+pymysql://root:@127.0.0.1:3306/earlyguard
ENVIRONMENT=development
SIMULATION_ENABLED=true
SECRET_KEY=earlyguard-local-dev-secret-change-before-production-64chars
```

*(If your WAMP MySQL uses port `3308` instead of `3306`—common when WAMP also installs MariaDB on `3306`—check WAMP tray icon → MySQL → Port used, and update `3306` to `3308` in `DATABASE_URL`!)*

---

## Step 4: Start the EarlyGuard Application
```powershell
cd c:\Users\DELL\Desktop\huawei\earlyguard\backend
$env:DISABLE_SQLALCHEMY_CEXT = "1"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open **`http://localhost:8000/admin`** in your browser!
- Sign in with any of the 7 accounts below, **OR** click **Create Account** to register new accounts directly into your WAMP MySQL `users` table!
- Verify the active database engine inside the System Administration tab (`database_dialect: mysql_wamp`).

---

## Seeded Accounts in WAMP MySQL

| Role | Username (Sign In) | Email | Password |
|---|---|---|---|
| Community Member | `community@earlyguard` | `community@earlyguard.org` | `community123` |
| Boda-Boda Rider | `rider@earlyguard` | `rider@earlyguard.org` | `rider123` |
| Emergency Responder | `responder@earlyguard` | `responder@earlyguard.org` | `responder123` |
| Healthcare Facility | `hospital@earlyguard` | `hospital@earlyguard.org` | `hospital123` |
| Police / Disaster Officer | `police@earlyguard` | `police@earlyguard.org` | `police123` |
| District Administrator | `district@earlyguard` | `district@earlyguard.org` | `district123` |
| System Administrator | `admin@earlyguard` | `admin@earlyguard.org` | `admin123` |
