# AIM Smiles Dental Clinic Management System

## 1. System overview

AIM Smiles is a Django-based clinic system for managing patient accounts, appointments, clinical records, prescriptions, billing, inventory, and public clinic information. Staff use role-specific dashboards and a custom management panel; patients can register, book appointments, and review their records.

The application is organized as Django Model-View-Template apps:

1. A URL configuration routes the request to an application view.
2. The view checks authentication/role access, loads or updates model data, and prepares template context.
3. Forms validate user input, models persist the data, and templates render the page.
4. Shared and page-specific CSS/JavaScript provide presentation and chart behavior.

The standard Django admin app is not installed; administrators use the custom `manage_panel` app.

### Request-to-response flow

```text
Browser
  -> dental_clinic/urls.py selects an app from the URL prefix
  -> the app's urls.py selects a view function
  -> authentication, role, and record-access checks run
  -> the view reads models or validates a submitted form
  -> a successful write is saved and usually redirects
  -> a GET (or invalid form) renders a template with context
  -> template HTML and JavaScript display the page/charts
```

For example, `GET /app/dentist/` is mounted by `dental_clinic/urls.py`, matched by `clinic/urls.py`, and handled by `clinic.views.dentist_dashboard`. Its `role_required('dentist')` decorator checks access. The view queries appointments and treatments, calls analytics helpers, serializes chart values as JSON, and renders `templates/clinic/dashboard_dentist.html`. The template reads the JSON and initializes the chart helpers from `static/js/app.js`.

For a form workflow, the same route usually handles both requests: `GET` creates a blank form, while `POST` binds submitted data to the form. If valid, the view saves the model, shows a message, and redirects; otherwise it renders the form again with validation errors.

The project-level prefixes are:

| Prefix | URL module | Responsibility |
| --- | --- | --- |
| `/` | `pages/urls.py` | Public website |
| `/accounts/` | `accounts/urls.py` | Login, registration, identity checks, and profiles |
| `/app/` | `clinic/urls.py` | Clinic operations and patient/staff dashboards |
| `/ai/` | `aiassistant/urls.py` | Assistant tools |
| `/manage/` | `manage_panel/urls.py` | Administrator console |

In development, the project URL configuration also serves configured static and uploaded media files.

## 2. Roles and access

| Role | Main capabilities |
| --- | --- |
| Administrator | Clinic dashboard and reports, staff/user management, and management of services, inventory, and reviews. |
| Dentist | Dentist dashboard, assigned appointments, patient and treatment records, and prescriptions. |
| Receptionist | Front-desk dashboard and clinic scheduling, patient, invoice, and inventory workflows. |
| Patient | Patient dashboard, appointment booking and history, own clinical/billing information, profile, and review submission. Identity-verified adults can also manage linked minor dependents. |

`accounts.User.role` stores the application role. `accounts.decorators.role_required()` checks roles for protected views; its `admin_required` and `staff_required` wrappers define common access groups. Superusers pass role checks. Some views also apply object-level filters—for example, patients see their own records and the records of dependents explicitly linked to their account; unrelated patient records remain inaccessible.

After login, `accounts.redirect_dashboard()` sends each role to the correct dashboard. A patient or dentist profile is created by the `clinic` post-save signal when a matching user is saved.

For the detailed `User` fields, properties, and theme classes, see [Account model documentation](./accounts/MODELS.md).

## 3. Main application areas

### Public website

The `pages` app renders the home, services, about, and contact pages. The homepage uses active `Service` records and public `Review` records. Public routes are defined in [`pages/urls.py`](./pages/urls.py); the shared public shell is [`templates/public_base.html`](./templates/public_base.html).

### Accounts and profiles

The `accounts` app provides sign-up, login/logout, role-based dashboard redirects, profile editing, and password setup for any previously issued setup links. Administrators set an initial password when creating a user; the application does not send account emails. Adult eligibility for dependent management is taken from the verified ID scan when available; legacy verified accounts fall back to their profile date of birth.

An eligible adult can create a minor patient profile with a date of birth, guardian relationship, and consent timestamp. The child receives a separate inactive patient account with an unusable password, no identity-verification record, and no login access. The guardian can select only their own account or linked dependents when booking and can access only those patients' appointments, clinical records, invoices, and receipts. Guardian relationship and consent are self-reported and should be checked by clinic staff according to clinic policy.

### Clinic operations

The `clinic` app contains the dashboards and workflows for appointments, patients, tooth records, treatments, prescriptions, invoices, payments, inventory, and reviews.

The appointment page uses a custom weekly time-grid rendered by `appointment_list.html` and its inline JavaScript. Previous/next week and Today controls move the displayed week; selecting an appointment fills the details panel. Patients choose a dentist and service, then select an available calendar time to book in a dialog; their former standalone booking-page URL redirects to the calendar. The page is not currently using FullCalendar.

Dentists configure whether they accept new bookings and which weekdays they work from the Availability action on their dashboard. New appointments and changed schedules are checked against those settings; the system does not enforce working hours. Patient or staff cancellation and staff rescheduling notices are sent through the enabled email/SMS integrations. Dependent notices continue to go to the linked guardian. When staff marks an appointment completed, the system creates one invoice from its positive-cost treatment records if no invoice is already linked. If no such treatments exist, it leaves invoicing to staff.

### Administration and analytics

The `manage_panel` app provides an administrator dashboard, reports, staff account management, and generic resource CRUD. Its resource registry currently exposes Services, Inventory, and Reviews. New accounts require an administrator-provided initial password.

The reports page includes revenue and patient-growth charts, appointment status, treatment mix, all-time appointment completion and cancellation rates, and a Top Services polar-area chart. Each outcome rate divides its respective status count by all appointment records, including pending, confirmed, and no-show records; an empty appointment table yields 0%. Revenue includes confirmed payments only: the KPI shows the all-time collected total, and the trend groups payments by `paid_on` month. Patients can submit a downpayment request for 50% of the final invoice total, less confirmed payments; staff must verify it before it changes the balance or revenue. Top Services counts treatment records by service; when there are no treatment records, it uses appointment bookings as its data source. The UI displays an empty state when neither source has service data.

Administrators can open **Activity Logs** from the sidebar at `/manage/activity-logs/`. The page records successful and failed sign-ins, sign-outs, account and resource changes, appointment changes, and payment/invoice actions. Entries include the actor where known, event time, event summary, target record reference, and remote IP; passwords, one-time codes, and submitted form contents are not stored. The list is searchable, filterable by event, and paginated.

### Assistant tools

The `aiassistant` app provides a symptom checker, DentaBot, a cost estimator, and a role-protected hub. The symptom checker, cost estimator, and no-show score use local rules and heuristics in [`aiassistant/engine.py`](./aiassistant/engine.py):

- `symptom_triage()` matches symptom keywords to a possible condition, urgency, suggested service, and general advice.
- `no_show_risk()` calculates a heuristic appointment risk score; `risk_band()` maps the score to Low, Medium, or High.
- `estimate_cost()` applies a complexity multiplier, tooth count, tax, and optional estimated insurance coverage.

DentaBot uses local programmed replies in `engine.chatbot_response()`; it does not call an external AI provider, require an API key, or save chat history. It answers a limited set of common questions about appointments, listed services and prices, payments, and contacting the clinic. Unknown hours, prices, and location details are not invented. The public endpoint has a per-IP request limit.

The local assistant is informational only and does not diagnose or replace care from a licensed dentist. Its replies are rule-based rather than generative AI.

## 4. Data model summary

The models live in [`clinic/models.py`](./clinic/models.py), except for the custom account model in [`accounts/models.py`](./accounts/models.py).

| Model | Purpose and key attributes |
| --- | --- |
| `User` | Django account plus `role`, phone, gender, date of birth, address, avatar, and bio. Provides display name, initials, role checks, and theme metadata. |
| `IdentityVerification` | Consented identity-check metadata, verified-adult flag, keyed ID digest, and encrypted face template for duplicate checks. |
| `SignupDuplicateReport` | Possible duplicate-signup record with optional candidate, matched-user, and reviewer links. |
| `PhoneVerification` | Hashed one-time phone code with expiry and attempt state. |
| `DoctorProfile` | Dentist-specific specialization, license, experience, consultation fee, available days, rating, and availability. One-to-one with a user. |
| `PatientProfile` | Patient code, blood group, emergency contact, allergies, medical history, registration date, optional guardian, relationship, and consent timestamp. One-to-one with a user; generates a patient code if blank. |
| `Service` | Service name, description, price, duration, icon/image, and active flag. |
| `Appointment` | Patient, optional dentist/service, date/time, status, reason/notes, no-show risk, and creation timestamp. Status choices: pending, confirmed, completed, cancelled, and no-show. |
| `ToothRecord` | Patient, universal tooth number (1–32), condition, note, and last update. A patient cannot have duplicate records for the same tooth. |
| `TreatmentRecord` | Patient, optional dentist/appointment/service, optional tooth number, description, cost, date, and completion flag. |
| `Prescription` | Patient, optional dentist/appointment, date, diagnosis, and notes. |
| `PrescriptionItem` | Medicine, dosage, frequency, duration, and instructions; belongs to a prescription. |
| `Invoice` | Patient, optional appointment, issue/due dates, tax, discount, status, and notes. Provides subtotal, tax, total, amount paid, and balance calculations. |
| `InvoiceItem` | Description, quantity, unit price, and calculated line total; belongs to an invoice. |
| `Payment` | Invoice, amount, payment method, date, optional reference, and pending/confirmed/rejected verification status. Methods include cash, card, UPI, and insurance. |
| `ActivityLog` | Audit event with actor snapshot, event type, safe summary, optional target reference, remote IP, and timestamp. |
| `ContactMessage` | Public inquiry and administrator response/status, with an optional replying user. |
| `ClinicGoogleCalendarConnection` | Optional clinic-scoped calendar credentials and connecting-user reference. |
| `InventoryItem` | Name, category, quantity/unit, reorder level, unit price, supplier, and icon. `is_low` is true when quantity is at or below the reorder level. |
| `Review` | Patient, optional dentist, rating, comment, creation date, and public visibility flag. |

### Important relationships

- One patient can have many appointments, treatments, tooth records, prescriptions, invoices, and reviews.
- A guardian may be linked to multiple minor patient profiles; each dependent profile has an optional guardian user reference.
- An appointment may be linked to a service and dentist; those links can be empty.
- A treatment can reference its appointment, service, dentist, and tooth; some of these relations are nullable in the database.
- A prescription contains one or more prescription items.
- An invoice contains invoice items and can have multiple payments.

### Choices and calculated properties

- Appointment status: Pending, Confirmed, Completed, Cancelled, or No Show.
- Tooth condition: Healthy, Cavity, Filled, Root Canal, Crown, or Missing.
- Invoice status: Unpaid, Partially Paid, or Paid. `recalculate_status()` updates it from recorded payments.
- `Appointment.is_upcoming` checks the date and pending/confirmed status; `Appointment.status_color` maps status to a UI color.
- `ToothRecord.condition_color` maps the selected condition to a chart color.
- `Invoice.subtotal`, `tax_amount`, `total`, `amount_paid`, and `balance` are calculated from line items, tax, discount, and payments.
- `InventoryItem.is_low` compares quantity with its reorder level. Patient and invoice numbers are generated when their model records are first saved without a number.

## 5. Main workflows

### Patient registration and appointment

1. A visitor creates an account; self-registration creates a patient account.
2. The profile signal creates the matching `PatientProfile`.
3. An identity-verified adult may add a child under 18, record their relationship and consent, and manage the child's separate non-login patient profile. No child ID or face scan is required.
4. The patient or guardian books a service, date, and time for an allowed patient profile. New patient bookings start with Pending status.
5. The dentist's configured availability days are enforced when an appointment is created or rescheduled.
6. Staff manage the appointment status and can access appointment details according to role; cancellation and rescheduling notices use enabled channels.
7. Completed appointments generate an invoice from associated positive-cost treatments when an invoice does not already exist.

### Treatment and tooth chart

1. Staff select a patient and record a treatment, optionally linking it to an appointment, service, and tooth.
2. Tooth records store one condition per numbered tooth for each patient.
3. Treatment records contribute to the treatment mix and Top Services analytics.

### Prescription and billing

1. A prescription stores diagnosis/notes and related medicine items.
2. An invoice stores line items and applies its tax and discount values. Appointment completion can create invoice items from linked positive-cost treatment records.
3. Staff record confirmed payments, while patient-submitted 50% downpayments remain pending until staff verifies or rejects them. Only confirmed payments affect the invoice balance and revenue.

### Admin-created accounts

1. An administrator creates a user in the management panel.
2. The administrator sets the account's initial password.
3. The administrator shares the login details with the recipient through a secure channel.
4. The recipient signs in through the normal login page.

## 6. Analytics and charts

Reusable data aggregation functions are in [`clinic/analytics.py`](./clinic/analytics.py):

| Function/helper | What it handles |
| --- | --- |
| `_last_12_months()` | Uses the current local date, resets it to the first of the month, then returns 12 `(year, month)` pairs in oldest-to-newest order. The current month is included. For December 2026, the sequence is January–December 2026. |
| `revenue_by_month()` | Payment totals by month for the latest 12 months. |
| `appointments_by_status()` | Appointment counts for every defined status. |
| `appointment_outcome_rates()` | All-time completion and cancellation percentages, each divided by all appointment records. |
| `appointments_per_month()` | Appointment counts by month for the latest 12 months. |
| `treatment_distribution()` | Up to six treatment-record groups by service. |
| `patient_growth()` | Cumulative patient registrations by month for the latest 12 months. |
| `admin_kpis()` | Patient/dentist/appointment/treatment totals, today's appointments, revenue, and outstanding invoice balance. |

Chart rendering helpers are in [`static/js/app.js`](./static/js/app.js). Chart.js is loaded by the shared base template. Most dashboard and report charts use neumorphic inset wells, soft raised shadows on chart marks, and theme-aware labels/tooltips. Revenue Trend and Patient Growth retain their plain chart presentation. The Top Services chart uses a polar-area plot with a right-side legend. The appointment status chart uses a visible color key on the administrator dashboard: Pending (yellow), Confirmed (blue), Completed (green), Cancelled (orange), and No Show (red).

Dashboard data flow:

```text
dentist_dashboard
  -> appointments_per_month()
  -> treatment_distribution()
  -> appointments_by_status()
  -> dashboard_dentist.html -> line / doughnut / status charts

receptionist_dashboard
  -> revenue_by_month()
  -> appointments_by_status()
  -> appointments_per_month()
  -> dashboard_receptionist.html -> revenue / status / appointment charts

manage_panel dashboard and reports
  -> admin_kpis() and applicable analytics helpers
  -> management templates -> KPI cards and charts
```

`revenue_by_month()` buckets confirmed payments by `paid_on` and emits the most recent month first. `appointments_per_month()` emits oldest-to-newest month labels. `patient_growth()` accumulates new patient registrations over the same 12-month window, then reverses the output for its chart. Analytics functions generally return a `labels` list and a matching `data` list; dashboard views JSON-encode these values for the templates.

## 7. URL-to-view reference

The following paths are mounted by the project URL configuration. `<pk>` is an integer record ID, `<status>` is a status string, and `<slug>` is a registered management resource.

### Public pages (`pages/urls.py`)

| Path | View | Result |
| --- | --- | --- |
| `/` | `pages.views.home` | Homepage |
| `/about/` | `pages.views.about` | About page |
| `/services/` | `pages.views.services` | Public service list |
| `/contact/` | `pages.views.contact` | Contact form |
| `/contact/sent/` | `pages.views.contact_sent` | Contact submission confirmation |

### Accounts (`accounts/urls.py`)

| Path | View | Result |
| --- | --- | --- |
| `/accounts/login/` | `accounts.views.AppLoginView` | Sign in |
| `/accounts/logout/` | Django `LogoutView` | Sign out |
| `/accounts/signup/` | `accounts.views.signup_view` | Patient registration |
| `/accounts/identity/scan-id/` | `accounts.views.identity_scan_id` | ID scan and extraction |
| `/accounts/identity/match-face/` | `accounts.views.identity_match_face` | Face comparison |
| `/accounts/identity/enroll/` | `accounts.views.identity_enrollment_view` | Identity enrollment page |
| `/accounts/identity/enroll/scan-id/` | `accounts.views.identity_enrollment_scan_id` | Enrollment ID scan |
| `/accounts/identity/enroll/match-face/` | `accounts.views.identity_enrollment_match_face` | Enrollment face match |
| `/accounts/identity/enroll/remove/` | `accounts.views.identity_enrollment_delete` | Remove saved identity enrollment |
| `/accounts/two-factor/login/` | `accounts.views.two_factor_login_view` | Two-factor login step |
| `/accounts/sms/login/` | `accounts.views.sms_login_view` | SMS login verification |
| `/accounts/sms/login/resend/` | `accounts.views.sms_login_resend_view` | Resend SMS code |
| `/accounts/two-factor/settings/` | `accounts.views.two_factor_settings_view` | Configure two-factor settings |
| `/accounts/password-reset/` | `accounts.views.InlinePasswordResetView` | Request password reset |
| `/accounts/password-reset/done/` | Django `PasswordResetDoneView` | Reset request confirmation |
| `/accounts/password-reset/<uidb64>/<token>/` | Django `PasswordResetConfirmView` | Choose a new password |
| `/accounts/password-reset/complete/` | Django `PasswordResetCompleteView` | Reset completion |
| `/accounts/password-setup/<uidb64>/<token>/` | `accounts.views.password_setup` | Set an administrator-issued password |
| `/accounts/profile/` | `accounts.views.profile_view` | Edit profile |
| `/accounts/dependents/` | `accounts.views.dependent_patients_view` | Manage dependent profiles |
| `/accounts/go/` | `accounts.views.redirect_dashboard` | Redirect by role after login |

### Clinic (`clinic/urls.py`, mounted at `/app/`)

| Path | View | Result |
| --- | --- | --- |
| `/app/dentist/` | `clinic.views.dentist_dashboard` | Dentist dashboard |
| `/app/dentist/availability/` | `clinic.views.dentist_availability` | Edit dentist availability |
| `/app/reception/` | `clinic.views.receptionist_dashboard` | Receptionist dashboard |
| `/app/me/` | `clinic.views.patient_dashboard` | Patient dashboard |
| `/app/appointments/` | `clinic.views.appointment_list` | Appointment calendar/list |
| `/app/appointments/new/` | `clinic.views.appointment_create` | Create/book appointment |
| `/app/appointments/<pk>/` | `clinic.views.appointment_detail` | Appointment detail |
| `/app/appointments/<pk>/edit/` | `clinic.views.appointment_update` | Edit/reschedule appointment |
| `/app/appointments/<pk>/delete/` | `clinic.views.appointment_delete` | Delete appointment |
| `/app/appointments/<pk>/status/<status>/` | `clinic.views.appointment_set_status` | Change appointment status |
| `/app/appointments/<pk>/cancel/` | `clinic.views.appointment_cancel` | Cancel appointment |
| `/app/google-calendar/connect/` | `clinic.views.google_calendar_connect` | Start calendar connection |
| `/app/google-calendar/callback/` | `clinic.views.google_calendar_callback` | Handle calendar authorization callback |
| `/app/patients/` | `clinic.views.patient_list` | Patient list |
| `/app/patients/<pk>/` | `clinic.views.patient_detail` | Patient details and records |
| `/app/patients/<pk>/tooth/` | `clinic.views.tooth_update` | Update a tooth record |
| `/app/treatments/` | `clinic.views.treatment_list` | Treatment records |
| `/app/treatments/new/` | `clinic.views.treatment_create` | Create treatment record |
| `/app/treatments/<pk>/edit/` | `clinic.views.treatment_update` | Edit treatment record |
| `/app/treatments/<pk>/delete/` | `clinic.views.treatment_delete` | Delete treatment record |
| `/app/prescriptions/` | `clinic.views.prescription_list` | Prescription list |
| `/app/prescriptions/new/` | `clinic.views.prescription_create` | Create prescription |
| `/app/prescriptions/<pk>/` | `clinic.views.prescription_detail` | Prescription details |
| `/app/prescriptions/<pk>/delete/` | `clinic.views.prescription_delete` | Delete prescription |
| `/app/invoices/` | `clinic.views.invoice_list` | Invoice list |
| `/app/invoices/new/` | `clinic.views.invoice_create` | Create invoice |
| `/app/invoices/<pk>/` | `clinic.views.invoice_detail` | Invoice details |
| `/app/invoices/<pk>/pay/` | `clinic.views.invoice_add_payment` | Record/request payment |
| `/app/invoices/payments/<pk>/receipt/` | `clinic.views.payment_receipt` | Payment receipt |
| `/app/invoices/<pk>/xendit/` | `clinic.views.invoice_create_xendit_checkout` | Start Xendit checkout |
| `/app/xendit/webhook/` | `clinic.views.xendit_payment_webhook` | Receive payment-provider webhook |
| `/app/invoices/payments/<pk>/review/` | `clinic.views.invoice_review_payment` | Review a submitted payment |
| `/app/invoices/<pk>/delete/` | `clinic.views.invoice_delete` | Delete invoice |
| `/app/inventory/` | `clinic.views.inventory_list` | Inventory list |
| `/app/inventory/new/` | `clinic.views.inventory_create` | Add inventory item |
| `/app/inventory/<pk>/edit/` | `clinic.views.inventory_update` | Edit inventory item |
| `/app/inventory/<pk>/delete/` | `clinic.views.inventory_delete` | Delete inventory item |
| `/app/reviews/new/` | `clinic.views.review_create` | Submit a review |

### Assistant tools (`aiassistant/urls.py`)

| Path | View | Result |
| --- | --- | --- |
| `/ai/` | `aiassistant.views.hub` | Assistant landing page |
| `/ai/symptom-checker/` | `aiassistant.views.symptom_checker` | Rule-based symptom guidance |
| `/ai/chatbot/` | `aiassistant.views.chatbot` | DentaBot page |
| `/ai/chatbot/api/` | `aiassistant.views.chatbot_api` | Chatbot request endpoint |
| `/ai/cost-estimator/` | `aiassistant.views.cost_estimator` | Cost estimate tool |

### Administrator panel (`manage_panel/urls.py`)

| Path | View | Result |
| --- | --- | --- |
| `/manage/` | `manage_panel.views.dashboard` | Administrator dashboard |
| `/manage/reports/` | `manage_panel.views.reports` | Analytics reports |
| `/manage/activity-logs/` | `manage_panel.views.activity_log_list` | Search/filter activity log |
| `/manage/contact-messages/` | `manage_panel.views.contact_message_list` | Contact inbox |
| `/manage/contact-messages/<pk>/` | `manage_panel.views.contact_message_detail` | Contact message details |
| `/manage/contact-messages/<pk>/reply/` | `manage_panel.views.contact_message_reply` | Reply/update contact message |
| `/manage/users/` | `manage_panel.views.user_list` | User list |
| `/manage/users/new/` | `manage_panel.views.user_create` | Create user |
| `/manage/users/<pk>/edit/` | `manage_panel.views.user_update` | Edit user |
| `/manage/users/<pk>/delete/` | `manage_panel.views.user_delete` | Delete user |
| `/manage/users/<pk>/review/` | `manage_panel.views.pending_user_review` | Review pending user |
| `/manage/users/duplicates/<pk>/review/` | `manage_panel.views.duplicate_signup_review` | Review possible duplicate signup |
| `/manage/<slug>/` | `manage_panel.views.resource_list` | List a registered resource |
| `/manage/<slug>/new/` | `manage_panel.views.resource_create` | Create a registered resource |
| `/manage/<slug>/<pk>/edit/` | `manage_panel.views.resource_update` | Edit a registered resource |
| `/manage/<slug>/<pk>/delete/` | `manage_panel.views.resource_delete` | Delete a registered resource |

Generic management resource slugs are resolved by the resource registry. The currently documented resources are services, inventory, and reviews. All route definitions can be checked in [`dental_clinic/urls.py`](./dental_clinic/urls.py) and the corresponding app URL modules.

## 8. Templates, CSS, and JavaScript

- [`templates/base.html`](./templates/base.html) loads shared Bootstrap, Bootstrap Icons, Chart.js, and application assets.
- [`templates/public_base.html`](./templates/public_base.html) is the public-site shell.
- [`templates/app_base.html`](./templates/app_base.html) is the signed-in application shell with role-aware navigation.
- [`static/css/app.css`](./static/css/app.css) contains shared layout, typography, and reusable components.
- [`static/css/aimsmile.css`](./static/css/aimsmile.css) contains the AimSmile dashboard/neumorphic styling and theme behavior.
- `static/css/pages/` contains styles scoped to specific pages, including the dashboard, appointment list, and homepage.
- [`static/js/app.js`](./static/js/app.js) contains shared dashboard interactions and chart helpers such as line, bar, doughnut, appointment-status, and pie charts.

Role theme metadata uses root classes such as `theme-admin`, `theme-dentist`, `theme-receptionist`, and `theme-patient`. The current shared CSS uses a common blue palette; see [Account model documentation](./accounts/MODELS.md) for details.

## 9. Development setup

From the project root on Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. If activation is blocked, the virtual environment can also be used directly, for example `.\venv\Scripts\python.exe manage.py check`.

The default database is MySQL, configured through `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` in `.env`; `DB_ENGINE=sqlite` selects the local SQLite database for development or data export. The MySQL driver is PyMySQL. Uploaded media is stored under `media/`, the timezone is `Asia/Kolkata`, and the clinic currency is PHP. Do not commit `.env` or real credentials.

## 10. Production and safety notes

The checked-in settings are development-oriented. Before deployment:

- set `DEBUG=False` and restrict `ALLOWED_HOSTS`;
- load a strong `SECRET_KEY` from the environment rather than source code;
- configure a production database, HTTPS, static/media hosting, and email delivery;
- set the timezone to the clinic's actual location;
- change demo credentials and use a strong password policy;
- protect patient data with appropriate access controls, backups, and retention procedures.

Demo data and placeholder contact information are for local testing only. Assistant responses are local, rule-based, informational, and must not be used as a clinical diagnosis.

## System diagrams

The current editable diagrams are maintained in [`report/diagrams/`](./report/diagrams/):

- [Context diagram](./report/diagrams/12_context_diagram.svg)
- [Level 1 data-flow diagram](./report/diagrams/11_dfd_level1_clean.svg)
- [Entity-relationship diagram](./report/diagrams/03_er_diagram.svg), with editable Mermaid source at [03_er_diagram.mmd](./report/diagrams/03_er_diagram.mmd)
- [Input–Process–Output framework](./report/diagrams/13_conceptual_framework_ipo.svg)

The diagrams include the ActivityLog model and administrator activity/login workflow. The system diagrams describe implemented features and optional integrations; they do not imply that every external provider is enabled. DentaBot is rule-based and does not send chat messages to an external AI provider.

## Related documentation

- [Project overview and installation](./README.md)
- [Account models, role attributes, and theme classes](./accounts/MODELS.md)
