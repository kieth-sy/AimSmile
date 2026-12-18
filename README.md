# Dental Clinic Management System

![Dental Clinic Management System](report/diagrams/thumbnail.png)

A comprehensive, production-quality **Dental Clinic Management System** built with **Django**. It digitises the complete workflow of a modern dental practice — appointments, an interactive 32‑tooth chart, treatments, digital prescriptions, invoicing & payments, inventory, reviews and rich analytics — across four uniquely themed, **role-based dashboards** (Administrator, Dentist, Receptionist, Patient).

It includes local rule-based symptom, cost, and no-show tools, plus a local FAQ chatbot. DentaBot uses programmed replies and does not require an external AI API or API key.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Screenshots & Diagrams](#screenshots--diagrams)
- [Getting Started](#getting-started)
- [Free demo deployment](#free-demo-deployment)
- [Demo Login Accounts](#demo-login-accounts)
- [Key URLs](#key-urls)
- [Project Structure](#project-structure)
- [System Documentation](#system-documentation)
- [Project Report](#project-report)
- [License](#license)

---

## Features

- **Role-based dashboards** — a distinct theme, layout and permission set for Admin, Dentist, Receptionist and Patient.
- **Appointment management** — booking, status tracking (Pending / Confirmed / Completed / Cancelled / No‑Show), dentist-configured available days, cancellation/reschedule notices, and AI no-show risk.
- **Interactive tooth chart** — a 32‑tooth (universal numbering) chart with six condition types per patient.
- **Clinical records** — treatments linked to patient, service, tooth and cost.
- **Digital prescriptions** — multi-item prescriptions with a printable view.
- **Billing** — invoices with line items, tax, discount, partial payments and automatic balance calculation; completing an appointment can create an invoice from its positive-cost treatment records.
- **Inventory** — stock tracking with low-stock alerts.
- **Reviews** — patient feedback shown on the public website.
- **Assistant tools** — local rule-based symptom checker, cost estimator, no-show risk helper, and DentaBot FAQ chatbot; no external AI key is required.
- **Analytics** — revenue, appointment and patient-growth charts plus all-time appointment completion and cancellation rates, powered by Chart.js.
- **Custom admin panel** — a bespoke management console (the default Django admin is intentionally not used) with full CRUD.
- **Public marketing website** — home, services (with pricing), about and contact pages.
- **Patient identity verification** — local government-ID OCR followed by guided face capture and local face-to-ID comparison.
- **Minor dependent profiles** — an adult with a verified adult ID can add a child without a child ID scan or face match; the child profile cannot sign in.
- **Administrator activity logs** — administrator-only searchable sign-in and selected account, appointment, resource, and billing event history.
- **Responsive & accessible** — works beautifully on desktop, tablet and mobile.
- **Privacy-safe demo data** — seeded data uses `example.com` emails and placeholder phone numbers only.

---

## Tech Stack

| Layer        | Technology                        |
| ------------ | --------------------------------- |
| Language     | Python 3.10+                      |
| Framework    | Django 5.2+ (Model‑View‑Template)  |
| Database     | MySQL 8.0+                        |
| Styling      | Bootstrap 5 + custom CSS theming  |
| Icons        | Bootstrap Icons                   |
| Charts       | Chart.js                          |
| Images       | Pillow                            |
| Fonts        | Google Fonts (Inter)             |

---

## Screenshots & Diagrams

All system diagrams (architecture, use‑case, ER, DFD levels 0 & 1, class, sequence, activity and module hierarchy) are included in [`report/diagrams/`](report/diagrams) and embedded in the full project report.

---

## Getting Started

### Prerequisites

- **Python 3.10 or newer** — check with `python --version`
- **pip** (bundled with Python)
- **Git** (to clone the repository)
- **MySQL 8.0 or newer** — running locally or reachable from this machine

### 1. Clone the repository

```bash
git clone https://github.com/sumitkumar1503/Dental-Clinic-Management-System.git
cd Dental-Clinic-Management-System
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> If activation is blocked, run PowerShell once as admin: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

Create a database and a dedicated application user in MySQL (substitute a strong password):

```sql
CREATE DATABASE aimsmile CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aimsmile_user'@'localhost' IDENTIFIED BY 'replace-with-a-strong-database-password';
GRANT ALL PRIVILEGES ON aimsmile.* TO 'aimsmile_user'@'localhost';
```

Copy the environment template and set the matching MySQL credentials before running migrations:

```powershell
Copy-Item .env.example .env
notepad .env
```

Set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` in `.env`. Keep `.env` private and do not commit it.
The local DentaBot works without an API key or external AI service. Its answers are based on programmed rules and are intentionally limited.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Seed privacy-safe demo data (recommended)

This creates demo users, services, appointments, invoices and 12 months of data so the charts look great immediately.

```bash
python manage.py seed_demo
```

### Administrator-created accounts

When an administrator creates a user, they set its initial password in the management panel. Share the login details with the user through a secure channel; the system does not send account emails.

### 7. Run the development server

```bash
python manage.py runserver
```

### Patient identity verification

Patient sign-up now follows ID upload and OCR → prompted automatic face
capture → local face match → review of extracted personal details → final
registration. The scanner automatically detects Philippine National ID, Driver's License, Passport, or
UMID when its text is recognizable; users can select the type manually if
detection is uncertain. After face verification, the extracted name, birth date,
and address prefill the registration form for review and correction.

The OCR and face matching run locally; original ID photos and face captures are
not retained by the application (Django may temporarily buffer uploads during
a request). With separate, required consent, the application stores a keyed
digest of the normalized ID number and a Fernet-encrypted face template for
duplicate checks. It does not store the ID number in readable form. Exact ID
matches are blocked; possible face-only matches are sent to clinic staff for
manual review, and do not automatically block registration. Existing patients
must opt in through **My Profile → Duplicate-patient protection** before they
can be included in these checks. Patients can remove their stored digest and
template from that section.

### Minor patient profiles

An identity-verified adult patient can add a child under 18 from the patient
dashboard. The adult selects their relationship, records consent, and manages
the child's profile and appointments. Child profiles have no usable password
or active login and do not require an ID scan or face match. Appointment,
clinical-record, and billing access is restricted to that guardian's own
account and linked dependents. The relationship and consent are self-reported;
clinic staff should review them under clinic policy.

Complete these one-time setup steps before demonstrating registration:

1. Install the Tesseract OCR engine with English language data. Installing
   the Python requirements only installs the `pytesseract` wrapper; it does
   not install the Tesseract engine. On Windows:

   ```powershell
   winget install --id tesseract-ocr.tesseract --exact
   ```

   Restart the terminal or server after installation. If `tesseract` is not
   available on `PATH`, set `IDENTITY_TESSERACT_CMD` in `.env` to the full
   path of `tesseract.exe` (commonly
   `C:\Program Files\Tesseract-OCR\tesseract.exe`). Verify the installation
   with `tesseract --version`; if you configured a custom path, restart the
   Django server and try scanning an ID again.
2. Generate a private encryption key and put it in `.env`:

   ```powershell
   .\venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   Copy the command output to `IDENTITY_VERIFICATION_ENCRYPTION_KEY`. Do not
   share or commit this key. Back it up securely: changing or losing the key
   makes existing ID digests incomparable and encrypted face templates
   undecryptable.
3. Download these two OpenCV Zoo ONNX models into `models\identity`:
   - `face_detection_yunet_2023mar.onnx` from
     [OpenCV Zoo YuNet](https://media.githubusercontent.com/media/opencv/opencv_zoo/refs/heads/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx)
   - `face_recognition_sface_2021dec.onnx` from
     [OpenCV Zoo SFace](https://media.githubusercontent.com/media/opencv/opencv_zoo/refs/heads/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx)

   ```powershell
   New-Item -ItemType Directory -Force models\identity
   Invoke-WebRequest "https://media.githubusercontent.com/media/opencv/opencv_zoo/refs/heads/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx" -OutFile models\identity\face_detection_yunet_2023mar.onnx
   Invoke-WebRequest "https://media.githubusercontent.com/media/opencv/opencv_zoo/refs/heads/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx" -OutFile models\identity\face_recognition_sface_2021dec.onnx
   ```

   Set `IDENTITY_MODEL_DIR` to that directory if it is not the default
   `models/identity`.
4. Install the updated Python requirements, restart Django so it reloads `.env`,
   and run `python manage.py migrate` to create/update the verification tables.

This is a demonstration aid, not government-ID authentication or liveness
detection. OCR can misread details and face similarity can produce false
matches or rejections. Do not rely on the result alone for high-impact decisions;
use consented, synthetic or test records in demonstrations and protect the
private `.env` and database.

### Appointment notifications and Google Calendar

Configure providers in the private `.env` file:

- **Email:** configure the SMTP settings above. Contact-form submissions appear
  in **Admin Console → Contact Messages**; replies are sent to the email address
  the sender provided. The console email backend is for development only and
  does not deliver messages. For appointment notices, also set
  `APPOINTMENT_EMAIL_NOTIFICATIONS=true`.
- **SMS:** add a Semaphore API key and optional sender name, then set
  `APPOINTMENT_SMS_NOTIFICATIONS=true`. Patient phone numbers must be stored in
  international format.
- **Google Calendar:** enable the Google Calendar API and create an OAuth web
  client. Add the exact `GOOGLE_CALENDAR_REDIRECT_URI` from `.env.example` to
  its authorized redirect URIs, then set the client ID and secret. Generate a
  Fernet key with
  `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
  and save it as `GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY`. Each dentist connects
  their calendar from the dentist dashboard. An administrator can connect a
  dedicated shared-clinic Google account from the appointments page; new and
  existing appointments are synced to that account's primary calendar.
  Appointments assigned to connected dentists are also synced to their calendars;
  edits update events and cancellations remove them. Dentists and administrators
  can embed their connected calendar on the appointments page. Receptionists
  see the full clinic schedule, while patients see their own appointment details
  and anonymized busy times for a selected dentist. Patient bookings require a
  dentist and reject times that overlap an active appointment.
  Dentists can select their available weekdays from the dentist dashboard;
  bookings and reschedules outside those days are rejected. Appointments are
  available Monday through Saturday, 9 AM to 8 PM, with 30-minute start slots.
  Cancellation and reschedule notices use the enabled
  email/SMS channels and go to a linked guardian for dependent patients.
  Marking an appointment completed creates one invoice from its positive-cost
  treatment records when no invoice is already linked. If there
  are no billable treatment records, no invoice is created.
  The local HTTP callback is permitted only for loopback addresses while
  `DEBUG=true`; production deployments must use an HTTPS callback.

Run `python manage.py send_appointment_reminders` hourly using Task Scheduler
on Windows or cron on Linux/macOS. It sends reminders for confirmed appointments
about 24 hours away and records successful sends to avoid repeating them.

### 8. Open the app

Visit **http://127.0.0.1:8000/** in your browser.

### Migrating existing SQLite data

Back up `db.sqlite3` before starting. The export contains patient and account data, so keep it in a private local folder. Export the existing data while SQLite is selected, then switch back to MySQL and load it into the migrated, empty MySQL database:

```powershell
$env:DB_ENGINE = "sqlite"
python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude sessions --indent 2 --output sqlite-data.json

$env:DB_ENGINE = "mysql"
python manage.py migrate
python manage.py loaddata sqlite-data.json
Remove-Item Env:DB_ENGINE
```

Keep the JSON export private and remove it after verifying the transfer. This process copies database records; copy any files from `media/` separately. Do not run `seed_demo` after importing unless you intentionally want additional demo records.

---

## Render deployment with MySQL

The Render Blueprint uses an external MySQL database with TLS certificate
verification. Render's free web service does not provide persistent MySQL or
file storage. The Blueprint disables demo seeding so it will not mix sample
records into a real clinic database.

1. Create a MySQL database with a dedicated application user on a provider
   approved by the clinic for its patient-data privacy and backup requirements.
   The database must accept TLS connections from Render.
2. Push the repository to GitHub and create or sync a **Blueprint** in Render.
   Enter the provider's database name, user, password, host, and port for the
   `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` variables.
   Never use `localhost` for the remote database host.
3. Keep `DB_SSL=true` and use the CA certificate path provided by the host.
   The app refuses to start on Render if SQLite is selected, a MySQL setting is
   missing, or TLS is disabled. For a fake-data demo only, TLS can be disabled
   by explicitly setting `DB_SSL=false` and
   `ALLOW_INSECURE_DB_CONNECTION=true` in Render. This sends database
   credentials and data without encryption; never use it with patient data.
   The Docker image includes the system certificate bundle at
   `/etc/ssl/certs/ca-certificates.crt`; if the provider uses a private CA,
   add that certificate securely to the image and set `DB_SSL_CA` to its path.
4. Back up the local database before migrating. Restore the records directly
   to the remote database over a secure connection; do not put database
   exports, `.env`, or patient information in GitHub or this repository.
   Copy uploaded media separately to durable storage.
5. Set `IDENTITY_VERIFICATION_ENCRYPTION_KEY` and any other integration
   credentials in Render's Environment settings. Generate Fernet keys locally
   with:

   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

6. Wait for deployment to finish, then open the `onrender.com` URL shown in
   the Render dashboard. The service runs database migrations on startup but
   does not seed demo accounts; create or import the clinic's administrator
   through the secure database setup process.

Optional integrations must be configured under the Render service's
**Environment** settings; do not commit `.env` or provider secrets. For
reCAPTCHA, set `RECAPTCHA_ENABLED=true`, `RECAPTCHA_SITE_KEY`, and
`RECAPTCHA_SECRET_KEY`, then allow the Render hostname in the reCAPTCHA
console. For Google Calendar, set `GOOGLE_CALENDAR_CLIENT_ID`,
`GOOGLE_CALENDAR_CLIENT_SECRET`, and
`GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY`. Register and set the exact HTTPS
callback URL `https://<your-render-host>/app/google-calendar/callback/` in
both Render and the Google OAuth client.

## Alwaysdata deployment

Alwaysdata supports Python WSGI sites and MariaDB 10.11 or newer with SSL,
which are compatible with this Django project's database requirements. Its
free plan cannot be used only as a database host, so host both the app and
database there rather than connecting a Render app to an Alwaysdata free
database.

1. Create a Python WSGI site and a MariaDB database/user in the Alwaysdata
   administration interface. Select Python 3.12 for the site.
2. Upload or clone this repository into a persistent directory in your
   Alwaysdata account. Set the site's WSGI application path to
   `dental_clinic/wsgi.py` and its working directory to the project root.
3. Create and activate a Python virtual environment, then install
   `requirements.txt` using the selected Python version.
4. Configure the site's environment variables: `ALWAYSDATA_DEPLOYMENT=true`,
   `DEBUG=false`, a private `SECRET_KEY`, `ALLOWED_HOSTS`, `SITE_URL`,
   `CSRF_TRUSTED_ORIGINS`, `DB_ENGINE=mysql`, `DB_NAME`, `DB_USER`,
   `DB_PASSWORD`, `DB_HOST`, `DB_PORT=3306`, and `DB_SSL=true`. Use the
   hostname and database credentials shown under **Databases > MySQL**.
   Set `DB_SSL_CA` to the certificate bundle path available on the account if
   the default path does not exist.
5. From the project directory, run `python manage.py migrate --noinput` and
   `python manage.py collectstatic --noinput`. Alwaysdata uses uWSGI for WSGI
   sites, so the Render `entrypoint.sh` and Dockerfile are not used.
6. Check the site's uWSGI logs for Django HTTP 500 tracebacks; production
   errors are logged server-side, so do not enable `DEBUG` on the public site.
   The OCR identity-verification feature also needs the Tesseract executable;
   verify its availability on the account before enabling that feature.

The demo accounts are listed below. Change their passwords if you share the
URL publicly. The accounts are created only when you run `seed_demo` locally;
the MySQL Blueprint intentionally does not create them.

---

## Demo Login Accounts

After running `python manage.py seed_demo`, use any of the accounts below.
**All accounts share the password:** `demo1234`

| Role          | Username    | Password   |
| ------------- | ----------- | ---------- |
| Administrator | `admin`     | `demo1234` |
| Dentist       | `drsmith`   | `demo1234` |
| Receptionist  | `reception` | `demo1234` |
| Patient       | `john`      | `demo1234` |

> Demo credentials are intentionally **not** shown on the login page for a cleaner, production-like UI — use the table above.

To create your own superuser instead:

```bash
python manage.py createsuperuser
```

---

## Key URLs

| URL                                                   | Description                       |
| ----------------------------------------------------- | --------------------------------- |
| `/`                                                   | Public homepage                   |
| `/services/`, `/about/`, `/contact/`                  | Public marketing pages            |
| `/accounts/login/`, `/accounts/signup/`               | Authentication                    |
| `/accounts/go/`                                       | Role-based dashboard redirect     |
| `/app/appointments/`                                  | Appointment management            |
| `/app/patients/`                                      | Patient records & tooth chart     |
| `/app/invoices/`                                      | Billing & payments                |
| `/ai/symptom-checker/`, `/ai/cost-estimator/`, `/ai/chatbot/` | AI tools                  |
| `/manage/`                                            | Custom administration panel       |

---

## Project Structure

```
DentalClinicSystem/
├── dental_clinic/        # Project settings, root URLs, WSGI/ASGI
├── accounts/             # Custom user model, auth, profiles, RBAC
├── clinic/               # Appointments, tooth chart, treatments, billing, inventory
├── pages/                # Public marketing website
├── aiassistant/          # Local helper tools and rule-based DentaBot
├── manage_panel/         # Custom admin console (generic CRUD + reports)
├── templates/            # HTML templates (base, public, app shells, partials)
├── static/               # CSS, JS and images
├── models/identity/      # Local face detection and recognition models
├── report/               # Full project report (Word + PDF) and diagrams
├── requirements.txt      # Python dependencies
├── .env.example          # Environment-variable template
└── manage.py
```

## System Documentation

For the current role guide, module overview, data models, workflows, analytics, URL map, setup, and deployment notes, see [`SYSTEM_DOCUMENTATION.md`](./SYSTEM_DOCUMENTATION.md). The latest four-chapter academic report source is [`Dental_Clinic_Management_System_Academic_Report.md`](./report/Dental_Clinic_Management_System_Academic_Report.md); it includes the updated diagrams and verification results. The existing PDF exports are earlier snapshots and have not been regenerated for this update. The account model and role-theme details are also documented in [`accounts/MODELS.md`](./accounts/MODELS.md).

---

## Project Report

A complete **50+ page project report** (Word and PDF) with all diagrams is available in the [`report/`](report) folder:

- `report/Dental_Clinic_Management_System_Project_Report.docx`
- `report/Dental_Clinic_Management_System_Project_Report.pdf`
- `report/diagrams/` — all UML & system diagrams

> Tip: open the `.docx` in Word and, if prompted, choose **“Update Field”** to refresh the Table of Contents page numbers.

---

## License

This project is released under the **MIT License**. It is provided for educational and demonstration purposes. Assistant features provide informational guidance only and are **not** a substitute for professional medical advice. Do not send identifiable patient information to the external chat provider.

---

