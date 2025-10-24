# UTS - Events & Participants API

This repository contains a small Django project that provides an Events management API and a simple browser UI. It supports:

- Events CRUD (admin-only for create/update/delete)
- Participant registration (public)
- Admin dashboard UI for viewing/editing/deleting records
- JWT-based authentication for admin actions (simple custom JWT + SimpleJWT endpoints available)

This README documents the API endpoints, auth usage, and quick run instructions.

# UTS - API Events & Participants (Dokumentasi Bahasa Indonesia)

Repositori ini berisi proyek Django sederhana yang menyediakan API pengelolaan Events dan UI browser. Fitur utama:

- CRUD Events (create/update/delete hanya untuk admin)
- Pendaftaran Participant (publik)
- Dashboard admin untuk melihat/mengedit/menghapus data
- Autentikasi berbasis JWT untuk operasi admin (tersedia custom JWT dan SimpleJWT)

README ini mendokumentasikan endpoint API, cara autentikasi, dan cara cepat menjalankan proyek untuk development.

## Mulai cepat (development)

1. Buat dan aktifkan virtual environment serta pasang dependency (contoh):

```powershell
# dari root project (tempat manage.py)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt   # isi requirements.txt dengan: Django, djangorestframework, PyJWT, djangorestframework-simplejwt
```

2. Jalankan migrasi dan buat admin (sudah tersedia management command):

```powershell
python .\manage.py makemigrations
python .\manage.py migrate
# buat user admin default (opsional)
python .\manage.py create_admin --username admin --password admin123 --email admin@example.com
```

3. Jalankan development server:

```powershell
python .\manage.py runserver
```

Buka UI di browser:

- Main UI: `http://127.0.0.1:8000/ui/`
- Login: `http://127.0.0.1:8000/ui/login/`
- Register: `http://127.0.0.1:8000/ui/register/`
- Admin dashboard: `http://127.0.0.1:8000/ui/admin-dashboard/`

## Autentikasi

- Terdapat dua metode auth yang didukung:

  - Custom JWT yang dihasilkan oleh `/api/auth/login/` dan `/api/auth/register/` (UI menggunakan ini). Token membawa klaim `username` dan `exp`.
  - SimpleJWT (DRF) tersedia di `/api/token/` dan `/api/token/refresh/`.

- Endpoint yang hanya untuk admin memerlukan header Bearer token:

  Authorization: Bearer <token>

- Header legacy `X-ADMIN-TOKEN` juga didukung jika `ADMIN_TOKEN` di-set di `settings.py`.

## Endpoint API

Semua endpoint mengembalikan JSON kecuali disebutkan lain.

### Events

- GET /api/events/list/

  - Deskripsi: Daftar semua event
  - Auth: tidak
  - Response: { "events": [ {id, title, date, location, quota}, ... ] }

- POST /api/events/create/

  - Deskripsi: Buat event baru
  - Auth: admin (Bearer JWT)
  - Payload JSON: { "title": string, "date": "YYYY-MM-DD", "location": string, "quota": int }
  - Response: event yang dibuat (201)

- GET /api/events/<event_id>/read/

  - Deskripsi: Detail event
  - Auth: tidak

- PUT/PATCH /api/events/<event_id>/update/

  - Deskripsi: Update event (admin)
  - Auth: admin
  - Payload JSON: salah satu atau beberapa dari { title, date, location, quota }

- DELETE /api/events/<event_id>/delete/
  - Deskripsi: Hapus event (admin)
  - Auth: admin

Catatan: field `quota` pada implementasi ini diperlakukan sebagai sisa kursi (remaining seats). Lihat bagian catatan.

### Participants

- POST /api/participants/register/

  - Deskripsi: Daftarkan participant ke sebuah event (publik)
  - Auth: tidak
  - Payload JSON: { "name": string, "email": string, "event_id": int }
  - Perilaku: melakukan validasi email unik per event dan memeriksa sisa quota; jika berhasil, participant dibuat dan `event.quota` dikurangi satu.

- GET /api/participants/list/

  - Deskripsi: Daftar participants (admin)
  - Auth: admin

- PUT/PATCH /api/participants/<participant_id>/update/

  - Deskripsi: Update participant oleh admin (termasuk memindahkan ke event lain)
  - Auth: admin
  - Perilaku: bila mengubah event, kode akan mengatur `quota` (mengurangi quota target, menambah quota sumber) dan memvalidasi target memiliki sisa kursi.

- DELETE /api/participants/<participant_id>/delete/
  - Deskripsi: Hapus participant (admin)
  - Auth: admin
  - Perilaku: saat dihapus, `event.quota` akan ditambah satu (jika tidak null).

### Auth

- POST /api/auth/register/

  - Payload JSON: { "username": string, "password": string, "email": string }
  - Response: { "token": "<jwt>" } (201)

- POST /api/auth/login/

  - Payload JSON: { "username": string, "password": string }
  - Response: { "token": "<jwt>" }

- GET /api/auth/me/

  - Deskripsi: Validasi Bearer token dan kembalikan info user saat ini
  - Auth: Bearer token
  - Response: { "id": int, "username": string, "email": string, "category": "user"|"admin" }

- Token SimpleJWT:
  - POST /api/token/ (dapatkan token)
  - POST /api/token/refresh/ (refresh)

## Route UI

- `/ui/` - UI utama (form registrasi + tabel events)
- `/ui/login/` - halaman login (menyimpan token di localStorage)
- `/ui/register/` - halaman register (menyimpan token di localStorage)
- `/ui/admin-dashboard/` - dashboard admin (menggunakan token admin di localStorage)

Catatan: halaman Login/Register akan memeriksa token yang tersimpan dan otomatis redirect ke dashboard admin bila token tersebut milik admin.

## Data & Perilaku Quota

- Implementasi saat ini memperlakukan `Event.quota` sebagai sisa kursi (remaining seats). Ketika participant mendaftar, `event.quota` dikurangi 1; saat participant dihapus, `event.quota` ditambah 1. Saat participant dipindahkan antar event, quota disesuaikan.
- Catatan penting: pendekatan ini sederhana tetapi rentan terhadap race condition saat banyak request bersamaan. Untuk produksi, pertimbangkan:
  - menyimpan `capacity` dan `remaining` terpisah,
  - menggunakan transaksi database / row-level locking untuk operasi decrement yang atomik,
  - atau menghitung sisa kursi sebagai `capacity - participants_count`.

## Management command

- `python manage.py create_admin --username <username> --password <password> --email <email>`
  - Membuat superuser Django (atau memastikan sudah ada) dan `AppUser` dengan category `admin` untuk kebutuhan aplikasi.

## Contoh (PowerShell)

Daftarkan participant (publik):

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/participants/register/ -Body (ConvertTo-Json @{name='Alice'; email='a@example.com'; event_id=1}) -ContentType 'application/json'
```

Login dan gunakan token untuk panggilan admin:

```powershell
$resp = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/login/ -Body (ConvertTo-Json @{username='admin'; password='admin123'}) -ContentType 'application/json'
$token = $resp.token
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/events/create/ -Headers @{ Authorization = "Bearer $token" } -Body (ConvertTo-Json @{title='Test'; date='2025-10-24'; location='Room 1'; quota=10}) -ContentType 'application/json'
```

## Tips testing & debugging

- Jika muncul error `OperationalError: no such table`, jalankan `makemigrations` dan `migrate`.
- Jika verifikasi JWT gagal, periksa `settings.JWT_SECRET` / `JWT_ALGORITHM` agar sesuai dengan token issuer. Endpoint `me` mengharapkan klaim `username` pada token custom yang digunakan oleh aplikasi ini. Jika menggunakan token dari SimpleJWT, perlu menyesuaikan pembacaan klaim `user_id`.

## Peningkatan yang Disarankan

- Gunakan DRF serializers & viewsets untuk validasi yang lebih jelas dan respons error yang konsisten.
- Implementasikan decrement quota secara atomik di level DB untuk menghindari race condition.
- Simpan token secara lebih aman (HttpOnly cookie + refresh token) untuk produksi alih-alih localStorage.

---

Jika Anda mau, saya bisa: membuat `requirements.txt`, menambahkan OpenAPI/Swagger, mengonversi API ke DRF viewsets, atau mengubah penanganan quota menjadi `capacity` + sisa yang dihitung. Mau yang mana saya lanjutkan?
If you'd like, I can: add `requirements.txt`, add a more formal OpenAPI/Swagger spec, convert APIs to DRF viewsets, or change quota handling to `capacity` + derived remaining. Tell me which one to do next.
