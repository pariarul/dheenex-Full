# DheeneX One: multi-tenant platform

DheeneX One is one shared platform that many **organizations** use: companies, colleges and training institutes. Each organization:
- has its own data, people, address (subdomain or custom domain) and modules;
- buys a **plan**, and the DheeneX **Super Admin** controls all organizations from the Platform pages.

This document covers phases 1–3 of the roadmap (built and tested), the rollout steps, and what comes next.

## Levels of control

```
DheeneX Super Admin  (platform organization "DheeneX", sees every tenant)
├── Company A ─ Admin → HR, Team Leads, Employees, Interns
├── Company B ─ Admin → …
├── College A ─ Admin → College Staff (Principal / HOD / Faculty), Students
└── Institute ─ Admin → …
```

- **Super Admin.** Manages organizations, domains, modules, plans and subscriptions. They can **work inside** any organization: a banner shows which one, and every page then shows that organization's data. Technically the admin sends `X-Organization-Id`, which the server honours only for Super Admins.
- **Organization Admin.** The existing `Admin` role, now limited to its own organization by data isolation. Edits its own organization's permission matrix (Roles page), profile and office locations. Only a Super Admin can create Admins.
- **Everyone else.** The existing roles, with the permission matrix of their own organization.

## How tenant isolation works (server)

| Piece | File | What it does |
|---|---|---|
| Tenant column | `prisma/schema.prisma` | 30 tenant tables have `organizationId` (users, employees, projects, tasks, clients, colleges, students, assessments, tickets, payroll, audit log…). Child tables (questions, documents, replies) inherit through their parent. |
| Request context | `common/tenant/tenant-context.ts`, `tenant.middleware.ts` | Every request runs in a context. It starts as the organization of the **host or Origin** (`acme.dheenexone.com`, a verified custom domain), or the platform organization. After sign-in, `JwtStrategy` switches it to the **user's organization**. |
| Automatic filter | `common/tenant/tenant.extension.ts` | A Prisma extension scopes every query on a tenant table: reads, updates and deletes match only the current organization, and creates are stamped with it. A caller cannot write into another tenant, and no service can forget the filter. |
| Plan gating | `common/access/access.guard.ts`, `common/tenant/modules.ts` | Each area maps to a product module (e.g. Clients → CRM). If the organization's plan doesn't include that module, the API returns 403 and the admin menu hides it. |
| Suspension | `JwtStrategy`, `AuthService` | Users of a suspended organization are signed out on their next request and cannot sign in. |
| Unique values | schema | Department names, client emails, college names and codes (EMP-, INT-, WRK-, EXC-, BAT-) are unique **per organization**. Each tenant numbers from 0001. |
| Cron jobs | `automation.service.ts` | Reminder jobs run once per organization, so a reminder never mentions another tenant's clients. |

Some code must see all organizations: sign-in lookups, platform pages, and the platform-wide email/username checks. It uses `runAsSystem()` explicitly.

**What is still global by design:**
- Sign-in emails and usernames: one account per email across the platform.
- Role names (every organization has the same roles) and system settings (`system.*` keys, Super Admin only).
- Raw SQL. Only `workers.nextCodes` uses it, and it filters by hand (with RLS on, Postgres also filters it).

**Tested on a local copy of the schema (not Supabase):**
- **16 tenant/platform tests pass.** A second organization cannot list, open, change or delete any record of the first: 14 list endpoints and 5 by-id routes were tried. Plan gating, Super Admin acting-as, suspension, host/Origin routing, per-tenant codes, invite links and subscription changes all behave.
- **All 37 earlier security probes still pass with tenancy on.**
- **Server unit tests:** 50/50 suites, 95 tests.

## Per-organization settings, plan limits and row-level security (phase 2 follow-up)

**Per-organization settings** (`common/tenant/organization-settings.service.ts`, table `organization_settings`):
- `permission_matrix`, `organization_profile` and `office_locations` are stored per organization, unique on (organization, key). The same `GET/PATCH /settings/:key` API reads and writes the current organization's value; other keys stay platform-wide in `settings`.
- The platform organization (DheeneX) keeps today's values (the migration copies them).
- A new organization gets its own copy when it is created: the platform's matrix, and the platform profile's working rules (timezone, currency, date format, financial year, working days, office hours) with its own name. Its offices start empty. Copies mean later changes to DheeneX's own settings don't change other tenants. An organization with no saved value reads the same defaults.
- Who edits: the organization's Admin (Roles page and Settings → Organization / Locations), or a Super Admin working inside it. Platform-wide keys stay Super Admin only. Only a Super Admin can create Admins (`common/access/manage.ts`, unchanged).
- `PermissionMatrixService` caches one matrix per organization for 30 s; saving a matrix clears the cache.
- The Roles page counts users per role inside the current organization only.

**Plan limits** (`common/tenant/plan-limits.ts`), read from the live subscription (newest TRIAL / ACTIVE / PAST_DUE), `SubscriptionPlan.limits`:
- `maxUsers`: every account that isn't deleted counts, active or not (a pending invite takes a seat). Checked wherever a login is created: employee invites, interns, college staff and student logins (also bulk imports, row by row), a Super Admin adding an organization admin, and restoring an employee from trash. Over the limit: **403** "Your organization's plan (Starter) allows 5 users and 5 are in use…".
- `storageMb`: uploads through `SupabaseStorageService` add to `organizations.storageUsedKb`; an upload that would go over is refused with a 403. Usage starts at 0 when the migration runs, and deleting a file doesn't lower it yet (there is no delete endpoint). Website images (CMS media) are not counted yet.
- No live subscription, a null or missing limit, or the platform organization: unlimited.
- The Organizations drawer shows **Plan usage**: users and storage against the limits.

**Postgres row-level security** (`prisma/pending-rls.sql`, `common/tenant/tenant-rls.ts`), off until `TENANT_RLS=on`:
- Every tenant table (30, plus `organization_settings`, the CMS tables and the billing tables `payments`, `invoices`, `billing_profiles`) gets a policy for the database role `dheenex_app`: a row is visible and writable only when the transaction's `app.organization_id` is the row's organization, or `app.bypass_rls = 'on'`. The table owner is not affected (RLS is enabled, not forced), so migrations, the seed and the Supabase dashboard work as before, and applying the SQL changes nothing until the server connects as `dheenex_app`.
- With `TENANT_RLS=on` the server wraps its pg pool. A statement outside a transaction runs as `BEGIN; set_config(…); statement; COMMIT` on one connection, and a transaction gets the settings right after `BEGIN`. The settings are transaction-local, so nothing leaks between requests, and this works behind a transaction-mode pooler. `runAsSystem()`, cron jobs and scripts get `bypass_rls = on`. A request with no organization sees nothing.
- Prisma queues some requests (findUnique, `$transaction([...])`) and sends them from whichever request queued first. That would run them as another tenant, failing closed and returning nothing. The server keys those batches by organization and sends each one in its own request's context. This patches a Prisma internal: a unit test fails, and the server refuses to start with RLS on, if a Prisma upgrade changes it.
- Cost: two extra round trips per statement outside a transaction and one per transaction. Child tables without `organizationId` (questions, documents, replies) are not covered; they hang off a covered parent.
- Known edge: with RLS on, a Super Admin working inside an organization doesn't see their own (platform) user row joined from that organization's records, e.g. as the author of an audit-log entry; it shows as empty.

**Tested on a local Postgres 18 copy (not Supabase):** both migrations apply in order after the tenancy migration, and `prisma migrate diff` shows the handwritten SQL matches the schema. With two organizations on different plans (Acme: 2 users, 1 MB; Beta: 5 users, 50 MB) and different matrices, all 14 checks pass with RLS off: own matrices and offices, per-organization enforcement, Super Admin working inside, Admins still not creatable by Admins, user and storage limits with their 403 messages, drawer usage, isolation. With RLS on (server connected as `dheenex_app`), the 9 read checks pass again, and so does a write run on a third organization: create it with its admin, save its matrix, invite within the limit, get refused over it, upload. Directly against Postgres as `dheenex_app`:
- queries without the Prisma filter, including raw SQL, see only the current organization;
- a write into another organization is rejected;
- 500 interleaved concurrent queries from two tenants all return the right rows (without the batch fix, 100 came back empty).

## Platform pages (admin)

- **Organizations** (`/dashboard/platform`):
  - Stats: active and suspended organizations, paying and trial subscriptions, MRR.
  - A searchable table of organizations.
  - Create form: details, plan (starts as a trial) and first administrator, who is emailed a temporary password.
  - Drawer per organization: subscription (change plan, cycle, status, history), modules, domains with DNS verification, administrators, and Work inside / Suspend / Edit.
- **Plans** (`/dashboard/platform/plans`): prices, included modules, user/storage limits and trial days. "Add starter plans" creates the six suggested packages (Website CMS, CRM + CMS, LMS + CMS, College ERP + LMS + CMS, CRM + ERP + HRMS, Complete Enterprise).

## Module catalog

| Key | Module | Status |
|---|---|---|
| HRMS | Employees, interns, departments, attendance, leave, payroll | Built |
| PROJECTS | Projects, tasks | Built |
| CRM | Clients, enquiries, quotations, renewals | Built |
| HELPDESK | Support tickets | Built |
| LMS | Assessments (MCQ and coding), extra courses | Built |
| CAMPUS | College ERP: colleges, classes, staff, students | Built |
| ERP | Workforce (workers); inventory, purchase, sales, accounts to come | Partly built |
| CMS | Website builder: pages, sections, images, menus, published on the organization's domains | Built (phase 3) |
| MANUFACTURING | General and textile production: BOMs, workflows, production orders, job cards, quality inspections | Built (see below) |
| AUTOMATION | Workflow automation | Listed, not built |
| AI | AI assistant | Listed, not built |
| DEVELOPER | API keys, webhooks, integrations | Listed, not built |

## Manufacturing

One module for General and Textile manufacturers, inside Dheenex One (it replaces the separate "Dheenex Manufacturing OS"
project, which was dropped). It reuses what the platform already has instead of copying it:

| Uses | From | For |
|---|---|---|
| Items, units, warehouses, stock ledger | ERP inventory (`server/src/erp/inventory.service.ts`) | Raw materials and finished goods. Every material issue, return and finished-goods receipt is an `erp_stock_movements` row (`refType = PRODUCTION`) in the same transaction as the order change. |
| Accounts | ERP accounting | Issue: Dr Work in progress / Cr Inventory. Completion: Dr Inventory / Cr Work in progress (rounding or a total loss to Inventory adjustments). The WIP account (code 1250–1254) is created the first time it is needed. The Inventory account always equals the stock value. |
| Departments | HRMS | Each workflow stage belongs to a department; set-up creates missing ones by name. |
| Workers | Worker Management | Job cards are assigned to workers (WRK-0001…). |
| Numbering | ERP sequences | `MO/26-27/00001` (production orders), `QC/26-27/00001` (inspections), per organization and financial year. |

**Code:** `server/src/manufacturing/` (presets, service, quality service, workforce service, controller); admin pages
**Production** (`/dashboard/manufacturing`: overview, production orders, shop floor, targets, bills of materials,
workflows & set-up), **Factory Workforce** (`/dashboard/workforce`: attendance register, overtime, leave, wages) and
**Quality Control** (`/dashboard/quality`: inspections, checklists, reports).

**Access:** plan module `MANUFACTURING`; matrix areas **Production** and **Quality Control** (Admin by default;
Team Lead / Supervisor may view and run job cards, and view and record inspections). A Super Admin switches the module
on per organization (Platform → Organizations); the Complete Enterprise starter plan includes it for new plans.

**Flow:** set-up from a preset (General: fabrication and assembly workflows; Textile: woven, knitted, job dyeing,
processing, filtered by the processes chosen) → BOM per finished item (with wastage %) → production order (draft,
material requirement from the BOM) → release (one job card per stage) → issue materials (from the raw-material
store) → job cards: assign, start, pause, resume, complete with good/rejected quantity, rework (a stage can start only
after the one before; QC stages need a passed in-process inspection) → final inspection (required by default) →
receive finished goods into the FG store at material cost → completed. Cancelling returns issued materials at cost.

**Factory Workforce** (`workforce.service.ts`, `workforce-math.ts`) is for shop-floor Workers (WRK-…), separate from
employee attendance in HRMS. It reuses HRMS shifts (`hr_shifts`); each worker has a default shift (`workers.shiftId`).
- *Attendance register:* per day, status Present / Half day / Absent / On leave / Week off, with in and out times
  ("HH:MM"; an out time at or before the in time is the next morning, for night shifts). The server works out worked
  minutes (break taken off), lateness (beyond the shift's grace) and overtime. No future dates.
- *Overtime:* time beyond the shift (half of it on a half day), from `otMinMinutes` on, in blocks of `otRoundMinutes`
  (defaults 30 / 30; set in Production → Workflows & set-up). It waits for approval; a correction that changes the
  minutes sends it back to Pending. Pay = hours × (daily wage ÷ shift hours) × `otMultiplier` (default 2).
- *Leave:* casual, sick (paid) or unpaid; approving marks the days On leave (days already worked are left alone);
  rejecting or deleting an approved leave clears them.
- *Wages:* daily wage × paid days (present 1, half day ½, paid leave 1) + approved overtime, per worker, with CSV.

**Targets** (Production → Targets): a daily target for the whole factory, a department or a worker, set for a range of
days and weekdays (setting again replaces the same day and scope). Factory output is finished goods (good quantity of
orders completed that day, as in "Finished today"); departments and workers count the job cards they completed.
Days are in the organization's time zone (`organization_profile.timezone`, default Asia/Kolkata), also on the overview.

**Tables:** 11 `mfg_*` tables in `server/prisma/pending-manufacturing.sql` (additive only), **applied to Supabase on
2026-12-03**; workforce: `mfg_attendance`, `mfg_leaves`, `mfg_targets`, `workers.shiftId` and four overtime-rule
columns on `mfg_profiles` in `server/prisma/pending-workforce.sql` (additive only), **applied to Supabase on
2026-12-03**. Not yet covered by `pending-rls.sql` (row-level security stays off by default).

**Tested:** `src/manufacturing/presets.spec.ts` (quality rules, presets), `manufacturing-db.spec.ts` on PGlite with
two organizations: full order cycle with balanced books, return and cancel, and isolation (9 tests);
`workforce-math.spec.ts` (shift, lateness, overtime and pay rules, 10 tests) and `workforce-db.spec.ts` on PGlite with
two organizations: register, overtime approval, leave, wages, targets by local day and isolation (6 tests). All admin
pages were clicked through on a local server against the Demo Company's data (attendance 16 Nov – 3 Dec, leave,
overtime and targets created through the API).

**Not done yet:** a worker-facing mobile screen for job cards (and worker self check-in), carrying worker wages into
Payroll, linking orders to sales orders in the UI, labour and
overhead costing, machine/loom tracking, textile roll and lot tracking, Excel import of BOMs, and production reports
in Reports.

## CMS & website builder (phase 3)

Each organization whose plan includes **CMS** gets a website, edited at **Website** (`/dashboard/website`) in the admin and
served by the separate **site app** (`site/`, Next.js) on its subdomain and verified custom domains.

| Piece | Where | What it does |
|---|---|---|
| Tables | `prisma/schema.prisma`, `pending-cms.sql` | `cms_sites`, `cms_pages`, `cms_sections`, `cms_media`, `cms_menus`. All tenant tables (`organizationId` + index, in `TENANT_MODELS`), so the Prisma filter scopes them like every other tenant table. |
| Draft / publish | `server/src/cms/cms.service.ts` | Sections are the draft. "Publish" stores a snapshot of the page (title, SEO, visible sections) in `cms_pages.published`; visitors only ever see that snapshot. The site is offline until "Put online", which needs a published home page. |
| Blocks | `server/src/cms/blocks.ts` | Hero, Text, Image, Gallery, Contact form, Course listing (needs LMS), College listing (needs CAMPUS). Settings are whitelisted per block and length-limited; links and images must be http(s), a site path, `mailto:` or `tel:`. No HTML is stored or rendered. |
| Admin API | `GET/PATCH /cms/site`, `/cms/pages…`, `/cms/menus/:location`, `/cms/media…` | Guarded by the **Website** row of the permission matrix (Admin by default) and the CMS module. |
| Public API | `GET /public/sites?host=`, `GET /public/sites/page?host=&path=` | Resolves the organization from the host with the same rules as `TenantMiddleware` (subdomain or verified custom domain). Unknown hosts, suspended organizations, plans without CMS and offline sites all get the same 404. Listings return public fields only (no notes, contacts or other tenants' rows). |
| Renderer | `site/` | `proxy.ts` rewrites every request to `/s/<host>/<path>`; pages are ISR (rendered on first visit, cached, refreshed every 60 s or at once when the API calls `/api/revalidate` after a publish). Also `/sitemap.xml` and `/robots.txt` per host. Branding: `Organization.branding` with the site's own theme on top. |
| Contact form | `site/src/components/ContactForm.tsx` | Posts from the visitor's browser to the existing `POST /enquiries`; the API files it under the organization of the request's Origin. Website editors can read Enquiries too, so a Website-only plan sees its submissions. |
| Files | `server/src/common/storage/object-storage.service.ts` | Every object is stored under `orgs/<organizationId>/<area>/…`: Cloudflare R2 (S3 API, signed in-house) when `R2_*` is set, else `uploads/`. Images are recognised by their bytes (JPEG, PNG, WebP, GIF, 5 MB). |

**Tested locally (PGlite, never Supabase):** 44 end-to-end checks through the API (two organizations, isolation of pages,
menus, images and enquiries; draft vs published; safe listings; custom domain; plan gating; CORS), two organizations
serving different sites on `acme.localhost:3100` and `globex.localhost:3100` (plus a verified custom domain), a browser
contact form landing in the right organization's Enquiries, and "Publish" refreshing the cached page within seconds.

**Next for the CMS:** a draft preview before publishing, enforcing the plan's `storageMb` on uploads, image resizing, and
more blocks (testimonials, FAQ, pricing, blog posts).

## Billing: Razorpay subscriptions and GST invoices (phase 6)

Organizations pay for their plan through **Razorpay Subscriptions** (test mode only for now) and get a **GST tax invoice**
for every payment. Code: `server/src/billing/`; admin: **Billing** (Organization Admin) and **Payments** (Super Admin).

| Piece | Where | What it does |
|---|---|---|
| Tables | `prisma/schema.prisma`, `pending-billing.sql` | `payments`, `invoices`, `billing_profiles` (tenant tables), `invoice_sequences`, `billing_events`, `razorpay_plans`, and 7 new columns on `subscriptions`. Amounts in paise. |
| Checkout | `billing.service.ts` → `startCheckout`, `verifyCheckout` | Creates a Razorpay subscription for the plan (price + 18% GST), opens Razorpay Checkout, verifies the signed callback and reads the result back from Razorpay. |
| Webhook | `POST /billing/webhook/razorpay` | HMAC-verified over the raw body (`RAZORPAY_WEBHOOK_SECRET`). `subscription.charged` / `invoice.paid` record the payment and issue the invoice; `authenticated` / `activated` switch plans; `pending` / `halted` mark **past due**; `cancelled` / `completed` close. Idempotent: duplicate event ids are skipped and each Razorpay payment id gets exactly one payment and one invoice, even under concurrent deliveries. |
| GST invoices | `gst.ts`, `invoice-pdf.ts` | Seller = platform organization (or `BILLING_SELLER_*`), buyer = organization + `Organization.gstNumber` (checksum-validated). Same state as the seller: CGST + SGST; otherwise IGST. Numbers `INV/26-27/00001`: one gapless series per financial year (row-locked counter). PDF on demand. |
| Plan changes | `startCheckout` | **Upgrade** (dearer per day): switches now, prorated difference charged upfront. **Downgrade / cycle change**: starts when the paid period ends. **From a trial**: new plan now, first charge when the trial ends. **Lapsed**: charged now, access restored at once. |
| Expiry policy | `policy.ts`, `billing-access.interceptor.ts`, hourly `lifecycle` job | See below. Replaces the old daily "mark EXPIRED" job. |

**What happens when a subscription isn't paid** (all configurable):

1. Period/trial running: full access.
2. **Grace period** (`BILLING_GRACE_DAYS`, default 7; `BILLING_TRIAL_GRACE_DAYS`, default 3 after a trial): full access, a banner asks to pay, the billing email gets a notice.
3. **Read-only** (`BILLING_READ_ONLY_DAYS`, default 23): everyone can sign in and view; every change returns HTTP 402 `BILLING_READ_ONLY`.
4. **Blocked**: only sign-in and the Billing page work (402 `BILLING_BLOCKED`); non-admins see "ask your administrator".

Paying at any point restores full access immediately; data is never deleted. `BILLING_READ_ONLY_DAYS=0` blocks straight
after grace, a negative value never blocks. `BILLING_ENFORCEMENT=warn` shows banners only, `off` disables it. The Super
Admin is never restricted, and organizations with no subscription row (created before billing) stay unrestricted.
A Super Admin who sets a subscription by hand cancels the organization's Razorpay subscription, so hand-set plans and
Razorpay never both charge.

**Tested** on a throwaway local Postgres 18 (not Supabase) with a fake Razorpay API and signed webhooks: 32 end-to-end
checks (checkout from trial, renewals, a 5× concurrent webhook burst, upgrade proration, failed charge → grace →
read-only → blocked → pay → restored, scheduled downgrade, cancel, IGST and CGST/SGST invoices, gapless numbering,
PDF download and tenant isolation, abandoned checkouts). All 32 also pass with row-level security on (`TENANT_RLS=on`,
connected as `dheenex_app`): `pending-rls.sql` now covers `payments`, `invoices` and `billing_profiles`. Unit tests cover
GST maths, GSTIN checksums, the policy and signatures.

**Not done yet:** refunds and credit notes, usage-based charges, dunning emails beyond the past-due notice, and a run
against Razorpay's real test API (needs test keys and a public webhook URL).

## Rollout (needs your approval: nothing has been applied to Supabase)

1. **Back up the Supabase database** (Dashboard → Database → Backups).
2. Apply `server/prisma/pending-indexes.sql`. This adds 36 indexes and nothing else.
3. Apply `server/prisma/pending-tenancy.sql`. It runs in one transaction:
   - creates 5 platform tables;
   - adds `organizationId` to 30 tables;
   - makes 9 unique indexes per-organization;
   - creates the DheeneX platform organization and assigns **every existing row** to it.
   No rows are deleted, and existing logins keep working.

   Then apply `server/prisma/pending-cms.sql` (phase 3): 5 new CMS tables and their indexes, nothing existing changes.

   Then apply `server/prisma/pending-org-settings.sql`: the `organization_settings` table and `organizations.storageUsedKb`,
   and a copy of today's matrix, organization profile and office locations into the DheeneX organization.

   Then apply `server/prisma/pending-billing.sql` (phase 6): 6 billing tables and 7 nullable/defaulted columns on
   `subscriptions`; nothing is deleted.

   Optional, any time later: `server/prisma/pending-rls.sql` (row-level security). It is inert until you give `dheenex_app`
   a password (`ALTER ROLE dheenex_app LOGIN PASSWORD '...'`) and deploy with `TENANT_RLS=on` and `DATABASE_URL` as that role.
   Keep migrations and the seed on the owner role. Roll back by switching both back.
4. Deploy the server, then run `npm run seed` once. The seed is idempotent; it adds the starter plans and links the Super Admin to the platform organization.
5. Set these environment variables:
   - `PLATFORM_DOMAIN=dheenexone.com`: tenants get `<slug>.dheenexone.com`.
   - `PLATFORM_CNAME_TARGET`: the host that custom domains point their CNAME at.
   - `JWT_SECRET`: the server now refuses to start in production without it.
   - `DATA_ENCRYPTION_KEY`: recommended.
   - Websites (phase 3), on the API: `SITE_REVALIDATE_URL` (the site app's `/api/revalidate`) and `SITE_REVALIDATE_SECRET`
     so "Publish" refreshes pages at once; `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`,
     `R2_PUBLIC_URL` to store images on Cloudflare R2 (without them they go to the server's `uploads/` folder).
   - Billing (phase 6): `RAZORPAY_KEY_ID` (must be `rzp_test_...`; a live key is refused unless
     `RAZORPAY_ALLOW_LIVE=true`), `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`. In the Razorpay Dashboard add a webhook
     to `https://<api>/billing/webhook/razorpay` with the `subscription.*`, `invoice.paid` and `payment.failed` events.
     Invoice details: `BILLING_SELLER_GSTIN` (or the platform organization's GSTIN), `BILLING_SELLER_NAME`,
     `BILLING_SELLER_ADDRESS`, `BILLING_SELLER_STATE_CODE`, `BILLING_SELLER_EMAIL`, `BILLING_SAC_CODE` (default 998315:
     confirm with your CA), `BILLING_INVOICE_PREFIX` (default INV). Policy: `BILLING_GRACE_DAYS`,
     `BILLING_TRIAL_GRACE_DAYS`, `BILLING_READ_ONLY_DAYS`, `BILLING_ENFORCEMENT`, `BILLING_GST_RATE`.
   - On the site app (`site/.env.example`): `API_URL`, `NEXT_PUBLIC_API_URL`, `SITE_REVALIDATE_SECRET`, `SITE_SCHEME=https`.
6. DNS: create a wildcard `*.dheenexone.com` and point it at the **site app** (`site/`), which serves each organization's
   website; tenants' custom domains CNAME to the same place. Keep the portal on its own host (e.g. `admin.dheenexone.com`,
   a reserved slug) and list it in `FRONTEND_URL`. Tenant websites need no CORS entry: the API allows the hosts it
   recognises, without credentials, on the public website routes only.

Apply steps 2–3 **before** deploying this server version: it reads the new columns on every request.

## Roadmap

| Phase | Work | State |
|---|---|---|
| 1 | Multi-tenant foundation, tenant isolation, Super Admin | **Done** |
| 2 | Organization management, plans, modules, domains | **Done** (per-organization roles and settings next) |
| 3 | CMS and website builder (tenant websites on their domains) | **Done** (see below) |
| 4 | CRM depth: pipeline, WhatsApp Business API | |
| 5 | LMS courses and the student portal | |
| 6 | Billing: Razorpay, GST invoices, auto-renewal, usage limits | **Built, test mode** (see Billing above; usage-based charges next) |
| 7 | College ERP (admissions, timetable, exams, fees, library, placement, parent portal) and HRMS depth (shifts, performance reviews) | |
| 8 | Workflow automation and AI | |
| 9 | Kubernetes, observability (Prometheus/Grafana/Loki/OpenTelemetry), Cloudflare R2 | When traffic justifies it |
| 10 | Mobile apps, API marketplace | Future |

**Phase 2 follow-up, done:** per-organization settings, plan limits (users and storage) and Postgres row-level security
(opt-in). See "Per-organization settings, plan limits and row-level security" above.

**Known gaps to close next:**
- **Storage accounting.** Usage only grows (files aren't deleted yet) and website (CMS) images aren't counted.
- **Billing go-live.** Run against Razorpay's real test API, then switch to live keys (`RAZORPAY_ALLOW_LIVE=true`).

**Infrastructure advice:**
- Keep the modular monolith (NestJS) and Docker Compose / a single VPS until traffic requires more.
- Kubernetes adds operations work, not speed. Introduce it in phase 9 when there are multiple services and real scaling needs.
