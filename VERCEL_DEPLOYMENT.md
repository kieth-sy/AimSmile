# Deploy AimSmile on Vercel

Vercel detects this Django project from `manage.py` and uses
`dental_clinic.wsgi:application`. Static assets are collected during the Vercel
build and served from its CDN. The project still needs external MySQL and
persistent object storage for user-uploaded images.

## Before deploying

1. Create a Vercel project connected to this repository. Leave the framework
   preset on **Other** or allow Vercel to detect Django.
2. Provision a reachable MySQL database with TLS enabled.
3. Create a private S3 bucket (or compatible object-storage bucket) for
   avatars and service images. Do not enable public bucket access; Django
   generates signed media URLs.
4. Configure the environment variables below in Vercel for Production and
   Preview as appropriate.
5. Deploy from the Vercel dashboard or run `vercel` from the repository root.

## Required Vercel environment variables

| Variable | Value |
| --- | --- |
| `DEBUG` | `false` |
| `SECRET_KEY` | A new, unique Django secret |
| `DB_ENGINE` | `mysql` |
| `DB_NAME` | Database name |
| `DB_USER` | Database username |
| `DB_PASSWORD` | Database password |
| `DB_HOST` | Public database hostname reachable from Vercel |
| `DB_PORT` | Usually `3306` |
| `DB_SSL` | `true` |
| `IDENTITY_VERIFICATION_ENCRYPTION_KEY` | A Fernet key dedicated to this deployment |
| `AWS_STORAGE_BUCKET_NAME` | Private media bucket name |
| `AWS_ACCESS_KEY_ID` | Storage access key with access only to that bucket |
| `AWS_SECRET_ACCESS_KEY` | Matching storage secret |
| `AWS_S3_REGION_NAME` | Bucket region |

Generate keys locally without putting them in source control:

```powershell
.\venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
.\venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set `SITE_URL` to the canonical production URL, for example
`https://your-project.vercel.app`. Add any custom domain to `ALLOWED_HOSTS`
(comma-separated) and `CSRF_TRUSTED_ORIGINS` (full `https://` origins).
Vercel preview and production `*.vercel.app` domains are allowed automatically.

For S3-compatible storage, optionally set `AWS_S3_ENDPOINT_URL`. AWS S3 uses
the AWS region and needs no custom endpoint. Keep credentials and database
secrets in Vercel's Environment Variables, never in this repository.

## Database migrations

Run migrations once after creating the production database, and again after
deployments that introduce new migrations. Make sure the Vercel CLI is linked
to this project, then pull the **production** environment into an ignored
local file and run Django's migration command:

```powershell
vercel env pull .env.production.local --environment=production
.\venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv('.env.production.local'); import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dental_clinic.settings'); from django.core.management import call_command; call_command('migrate', interactive=False)"
```

The Django settings do not override existing environment variables with the
local `.env` file, so values from `.env.local` remain effective.

## Runtime limitations to address

- The Docker image installs the `tesseract-ocr` operating-system package.
  Vercel's Python runtime does not use this Dockerfile, and `pytesseract` alone
  does not include the Tesseract executable. Therefore, ID-document OCR and
  identity-signup scanning will not work on Vercel until OCR is moved to a
  compatible external service or the executable is packaged for the Vercel
  runtime.
- The database and object-storage providers must be configured before the
  first Vercel build. Settings intentionally fail fast if Vercel is detected
  without persistent media storage credentials.
- This project has not been deployed to a Vercel account from this workspace.
  Verify database connectivity, media uploads, custom-domain CSRF settings,
  email/SMS integrations, and the OCR flow in a preview deployment before
  directing real users to it.
