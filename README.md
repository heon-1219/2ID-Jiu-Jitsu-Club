# 2ID Jiu Jitsu Club

Mobile-first training schedule and club administration for the USAG Humphreys 2ID KATUSA Jiu Jitsu Club. It is built with SolidJS and FastAPI for a small, low-maintenance Vercel deployment.

## What it includes

- English, Korean, and Spanish public page with the Sittman Gym location, beginner-friendly message, conduct standard, and KCPL Chang contact information.
- Public, no-account session sign-up with a name and phone number.
- Twenty-person, first-come first-served limit enforced in a Postgres transaction.
- No self-service cancellation; the confirmation directs members to contact the admin.
- Admin login, session create/edit/delete, private attendee contact list, and attendance marking.
- Attendance versus registration totals by member, plus weekly, monthly, quarterly, yearly, and all-time completed training hours.

## Deploy to Vercel

The code is ready to import into Vercel. Persistent data needs a managed Postgres database because Vercel Functions do not retain a local filesystem between requests. For this small club, a free Neon Postgres database through the Vercel Marketplace is a good fit.

1. Create a Postgres database and copy its SSL connection string.
2. Push this repository to GitHub, then import it from [Vercel](https://vercel.com/new).
3. In **Project Settings → Environment Variables**, add the following values for Production, Preview, and Development:

   | Name | Value |
   | --- | --- |
   | `DATABASE_URL` | Your Postgres connection string, including `sslmode=require` when supplied by the provider. |
   | `ADMIN_USERNAME` | `2idsbdeumt` |
   | `ADMIN_PASSWORD` | `1q2w3e4r!!` |
   | `JWT_SECRET` | A new long random string; do not use the example value. |

4. Click **Deploy**. Vercel runs `npm run build`, packages the resulting Solid site into the FastAPI function, and serves both the public site and `/api` from that one function.
5. The API creates its two tables automatically on the first data request. Open the site, use **Admin**, sign in, and create the first training session.

For a CLI deployment after `vercel login`:

```powershell
npx vercel --prod
```

## Local development

```powershell
python -m pip install -r requirements.txt
npm install
Copy-Item .env.example .env
```

Set `DATABASE_URL` in `.env` to a real development Postgres database. The simplest option is Neon: create a project, click **Connect** on its dashboard, and copy the provided Postgres connection string into `.env`.

```env
DATABASE_URL="postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require&channel_binding=require"
ADMIN_USERNAME=2idsbdeumt
ADMIN_PASSWORD=1q2w3e4r!!
JWT_SECRET=replace-with-a-long-random-secret-before-production
```

Then start the full local app with one command:

```powershell
npm run dev
```

This runs FastAPI on port `8000` and SolidJS on the local URL Vite prints (normally `http://localhost:5173`), with `/api` requests automatically routed to FastAPI. The production data model is intentionally small: `sessions` and `signups`. Phone numbers are excluded from every public endpoint and shown only after an authenticated admin request.

## Verification

```powershell
python -m pytest -v
npm run test -- --run
npm run build
```
