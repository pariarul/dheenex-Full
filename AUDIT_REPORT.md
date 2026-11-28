# DheeneX One — Admin & Backend Audit

**Date:** 2026-11-12. **Scope:** `server/` (NestJS 11 + Prisma 7, 33 controllers, about 190 routes) and `admin/` (Next.js 16).

## How this was checked

- **Code review.** Every controller and service was read and compared against the access model (`@Access` + permission matrix, `resolveViewer`). The admin's API calls were mapped against the server routes.
- **Live probes.**
  - The server was compiled and run against a **throwaway local Postgres (PGlite)** created from `schema.prisma`. The Supabase database was not touched.
  - Email, Supabase storage and Redis were pointed at dead addresses, so nothing left the machine.
  - One test user was created per role: Super Admin, Admin, HR, Team Lead, Employee, Intern, College Staff and Student.
  - 26 scripted attacks and checks were run, plus a pass over 28 GET endpoints.
- **Baseline before any change:**
  - Both projects typecheck cleanly.
  - **38 of 47 jest suites failed.** Two causes: `@nestjs/bullmq` ships ESM-only, and the "should be defined" specs mocked no providers.
  - **Only 2 of the 26 security probes passed.**

Severity:
- **Critical:** account takeover or privilege escalation by any user.
- **High:** cross-role data exposure or abuse.
- **Medium:** correctness, abuse or performance problems with real impact.
- **Low:** hygiene.

---

## 1. Critical findings (all reproduced live)

| ID | Issue | Cause | Proof |
|---|---|---|---|
| C1 | **Any logged-in user can make themselves Super Admin** | `PATCH /tasks/:id` has no `@Access` and spreads the request body into `prisma.task.update`. A nested write such as `assignedToEmp.update.user.update.role.connect` changes any user's role. The same path can also change their email, password hash or bank account. | An Employee sent the nested body and became **Super Admin** |
| C2 | **Anyone on the internet can overwrite an employee's bank and ID details** | `POST /employees/register` is public. The invite token is generated but never stored or checked, and the endpoint updates any employee whose email is known, including Active ones. | An anonymous POST set `bankAccount` to `HACKED` |
| C3 | **HR or Admin can create a Super Admin** | `POST /employees/invite` accepts any `roleName`, and activation then emails the credentials. | HR invite with `roleName: "Super Admin"` returned 201 |

## 2. Role-based access control

| ID | Sev | Issue | Cause |
|---|---|---|---|
| R1 | High | Students, Interns and Employees can read **every task with each assignee's bank, Aadhaar, PAN and salary**, and can change any task's status | `GET /tasks`, `GET /tasks/project/:id` and `PATCH /tasks/:id/status` only require login. They use `include: { assignedToEmp: true }`. |
| R2 | High | Any user without an employee record (Student, Intern, College Staff) sees **all projects** with client and admin details | `projects.service` only narrows the query `if (employee)` |
| R3 | High | College Staff can create, edit and delete any project, and can list and create clients | Default matrix gives `cs` full Project Management. `/clients` also accepts the PROJECTS module. |
| R4 | High | Any user can read **every support ticket** and its replies | `GET /support/tickets` and `GET /support/ticket/:id` have no ownership check |
| R5 | High | Admin can deactivate or delete a Super Admin. Admin and HR can deactivate, delete or permanently delete Super Admin and Admin employees, or themselves. | No check on the target's role in `users` / `employees` / `security` routes |
| R6 | High | Team Lead and College Staff get the full employee table with PII, including Super Admin rows | The `GET /employees` dropdown mode returns whole rows |
| R7 | High | Team Lead and Supervisor get org-wide PII through `/attendance`, `/leave/pending` and `/leave/all` | `employee: true` includes |
| R8 | High | Any user can read `/departments` (department head's full row, every member) and `/teams` | Only `JwtAuthGuard` |
| R9 | High | Students, College Staff and Team Leads get **org-wide dashboard stats** (onboarding names, clients, server RAM) | Only Employee and Intern get a personal branch. The rest fall through to admin stats. |
| R10 | Medium | `POST /workers/bulk` (delete or deactivate) is checked as **create** | POST maps to `create` in the guard |
| R11 | Medium | `GET /workers/template` needs no login. `GET /roles` and `/roles/:id` are open to every user. | Missing `@Access` |
| R12 | Medium | Admin menu gating differs from the server. Enquiries and Reports are not mapped to their matrix modules, and `/dashboard/quotation` is open to every role. | `dashboard/layout.tsx` uses hard-coded lists |

## 3. Security (authentication, tokens, uploads)

| ID | Sev | Issue | Cause |
|---|---|---|---|
| S1 | High | **Stored XSS through uploads.** A Student can upload `.html` or `.svg`, and it is served `text/html` from the API origin at `/uploads`. Identity documents go to a **public** Supabase bucket. | `/upload/*` only needs login, has no type allowlist, and `/uploads` is served inline |
| S2 | High | **Assessment answers leak.** `submit` and `/assessments/results` return `correctOptionIndex` and `explanation`, and retakes are unlimited. Submit once, read the answers, resubmit. | The breakdown is sent to the taker unchanged |
| S3 | High | **Code-runner DoS.** One submit runs every coding test sequentially at 1 s each, with no overall cap | No limit on tests or questions per submit |
| S4 | Medium | **OTP brute force.** `verify-otp` and `reset-password` have no attempt limit; only the global 200/min applies. | No per-route throttle or attempt counter |
| S5 | Medium | **Spoofable client IP.** Audit logs, lock alerts and "new IP" alerts trust the client's `X-Forwarded-For` | `clientIp()` reads the header instead of `req.ip` (trust proxy is already set) |
| S6 | Medium | **Hard-coded fallback secrets.** `JWT_SECRET`, `JWT_REFRESH_SECRET` and the data-encryption key fall back to `super_secret_jwt_key_123` | Fallback literals in the code |
| S7 | Medium | **Logout doesn't clear the cookie in production** | `clearCookie` is sent without the `sameSite: 'none', secure` options it was set with |
| S8 | Medium | **Public enquiry form can be spammed** | No max lengths, no route throttle |
| S9 | Low | **Infrastructure details exposed.** `/health` is public and shows pool stats and the Redis URL. Swagger `/api/docs` is public in production. | Missing gating |
| S10 | Low | **Startup failure leaves a zombie process.** If startup fails, the process stays alive without listening. | `bootstrap()` catches the error but never exits |
| S11 | Info | **JWT is readable by JavaScript in the admin.** The token is returned in the body and written to a non-HttpOnly cookie for the Bearer header. | Needed today because the API and admin are on different sites (third-party cookies). Fix by serving both from one parent domain. **Not changed**, because it would break production login. |
| S12 | Info | **Credentials in plaintext in `server/.env`.** It holds a commented-out Supabase connection string with a password, and `DATABASE_URL` points at the live DB. | Rotate that password. `.env` is gitignored. |
| S13 | Info | **`xlsx@0.18.5` (admin) has known CVEs.** The fixed versions are only published on the SheetJS CDN. | Dependency source decision. **Not changed.** |

## 4. Data validation and consistency

| ID | Sev | Issue |
|---|---|---|
| V1 | High | **Payroll pays Absent days** (it counts every attendance row) and Half Days in full. A double submit creates duplicate payroll. `month`/`year` are not validated. |
| V2 | Medium | **Employee permanent delete is unsafe.** It works on active, not-trashed employees and runs 12 non-transactional deletes, so a failure partway leaves orphans. |
| V3 | Medium | **`PATCH /departments/:id` wipes fields.** It clears head, location, email and budget whenever they are not in the body. |
| V4 | Medium | **Changing a student's email breaks their login.** `updateStudent` changes the student's email but not the login email. |
| V5 | Medium | **Registration uploads are rejected.** The form sends `idFront`, `idBack`, `educationCert`, `experienceCert`, `offerLetter` and `digitalSignature`, which the server's multer config rejects. Its "Validating invitation" step is a fake `setTimeout`. |
| V6 | Medium | **Most bodies are typed `any` or as interfaces**, so the global `ValidationPipe` checks nothing: tasks, employees, departments, support, assessments and others. |
| V7 | Low | **Leave approval is not atomic.** Two approvers can both act. |
| V8 | Low | **Some errors return 500 instead of 4xx.** Non-string `skills`, an invalid `month`, and similar inputs. |

## 5. Duplicate, dead and broken APIs

| ID | Issue |
|---|---|
| D1 | **The Designations API is broken.** `designations/` (registered) is an empty stub; the real code in `designation/` is in no module. The admin's Departments → Designations tab gets **404**. |
| D2 | **Unused refresh token.** Every login writes a refresh token that is never used (no refresh route exists), so the table grows without bound. |
| D3 | **Endpoints never called by the admin:** `permissions/*`, `roles/:id/permissions`, `teams/*`, `upload/*`, `users/*`, `tasks/queue/*`, `reports/*`, `payroll/history`, `payroll/slips/:id`, `leave/pending`, `enquiries/:id`, `support/ticket/:id/status`, `PUT /workers/:id`, `assessments/:id/all-results`. They are kept, because other clients may use them, but each is now access-checked. |
| D4 | **Dead admin RTK endpoints.** 14 endpoints duplicate the TanStack layer: attendance, assessments, verify/activate, validate-token and `getWorkerById`. A no-op `invalidateTags(['Attendance'])` also remains. |
| D5 | **Unused admin dependencies:** chart.js, react-chartjs-2, gsap, dayjs, react-icons, @react-pdf/renderer, socket.io-client, @tanstack/react-table, js-cookie, jwt-decode, maath. Unused server dependencies: @nestjs/websockets, @nestjs/platform-socket.io. **Dead admin files:** EditEmployeeModal, ViewEmployeeModal, ThemeToggle, ui/button. |
| D6 | **Fake data.** Dashboard "system health" returns **randomly generated** numbers when Redis is down. The Reports page shows a "downloaded" toast without downloading anything. |

## 6. Performance, loading and overload

| ID | Sev | Issue |
|---|---|---|
| P1 | High | **Missing indexes on foreign keys and filters.** None of these have indexes: `tasks`, `leave_requests`, `salaries`, `support_tickets`, `support_ticket_replies`, `questions`, `assessment_results`, `employees.departmentId/status/deletedAt`, `projects.*Id`, and others. Postgres does not index foreign keys automatically, so every list, join and cascade does a sequential scan as data grows. |
| P2 | High | **Unbounded queries.** These return whole tables with deep includes: `GET /attendance` (entire table), `/tasks`, `/projects`, `/interns`, `/enquiries`, `/assessments/system-results`. |
| P3 | Medium | **Dashboard stats are slow and polled often.** They run about 22 Prisma calls, mostly in sequence, including 5 sequential daily counts. The admin polls this every **30 s**, even in background tabs, for every role. |
| P4 | Medium | **Auth loads unused data.** Every auth cache miss loads `role.permissions` (unused legacy RBAC) for the user. |
| P5 | Medium | **Due-task cron is N+1.** It re-queries all Super Admins for each task and creates notifications one by one. |
| P6 | Medium | **Admin login page loads three.js eagerly** (the 3D hero), even on mobile where it is hidden. recharts is loaded eagerly on the dashboard home, xlsx in the assessment form, and jspdf and html2canvas on the quotation page. |
| P7 | Low | **Duplicate fetches and stale caches.** The full employee list is fetched three ways (RTK, raw axios on project pages, TanStack). RTK employee mutations don't refresh the TanStack list, and client edits don't refresh renewals. |
| P8 | Low | **Unnecessary Redis client.** The dashboard creates its own Redis client even when Redis is disabled. |

## 7. Code quality

- **Two permission systems.** The legacy `Permission`/`RolePermission` tables are never checked; all enforcement uses the permission matrix.
- **Duplicated helpers in the admin:** `apiError` / `errorMessage` (4 copies), `clean()` (3), `fmtDate` (6), and the menu-to-matrix mapping (2).
- **Admin crash and loop risks:**
  - An unguarded `JSON.parse` of the permission matrix runs in the layout on every render.
  - `/` can redirect-loop with `/login` when the cookie exists but local state is empty.
- **Admin accessibility and console noise:**
  - `userScalable: false` disables pinch-zoom.
  - The registration form logs form data with `console.log`.

---

## Fix status

Each fix is listed under the area it belongs to. The last group could not be finished without your decision or approval.

### Critical
- **C1:** The task update accepts only these fields: title, description, status, dueDate, assignee, project. All task routes now check access, and the task list is scoped to the user.
- **C2:** Registration requires a signed invite token. The token expires in 7 days and is tied to the email address. Only Pending invites are accepted. Uploads have size and type limits, and the field names now match the form. The admin register page checks the token on the server.
- **C3:** Who can assign which role:
  - Nobody can grant Super Admin through invite or activate.
  - Only a Super Admin can grant Admin.
  - HR cannot touch Admins.

### Access control
- **R1–R4, R6–R9:** These routes now check access, are scoped to the user, and return only the fields needed:
  - Tasks, projects, support, departments, teams and the dashboard.
  - The employee dropdown, attendance and leave lists.
- **R5:** One rule is applied to user status, user delete, employee deactivate/delete/purge and session revoke:
  - Nobody can act on themselves.
  - Only a Super Admin can act on a Super Admin.
  - HR cannot act on an Admin.
- **R10, R11:** Bulk worker actions are checked as edit (restore or activate) or delete (delete or deactivate). The workers template now requires access. The roles list stays open to signed-in users because many forms need role names; it only returns names and counts. `GET /roles/:id` now returns 404 instead of an empty 200.
- **R12:** Enquiries and Reports now follow their matrix modules, and Quotation is limited to roles that can open Clients.

### Security
- **S1:** Uploads require the Employee or Worker module and accept only an allowlist of types. Files under `/uploads` are served with `nosniff`, and anything that isn't an image or PDF downloads as an attachment.
- **S2:** The submit response and "my results" hide correct answers and explanations while an assessment is open. Retakes are still allowed, because the UI offers them; see "Your call" below.
- **S3:** Each submit now has limits:
  - At most 25 test cases per question.
  - An overall 15 s budget.
  - A question stops at its first timeout.
- **S4:** Rate limits are now: login 10/min, forgot-password 3/min, OTP 5/min. A wrong OTP five times deletes it.
- **S5:** The client IP now comes from `req.ip`.
- **S6:** The server refuses to start in production without `JWT_SECRET`.
- **S7:** The logout cookie is cleared with the same options it was set with.
- **S8:** The enquiry form has field length limits and a route throttle.
- **S9:** Public `/health` returns status only. Swagger is off in production unless `SWAGGER_ENABLED=true`.
- **S10:** Startup failure exits with code 1.
- **S14 (found while testing):** Request logs printed the `Authorization` header (Bearer tokens) on errors. Logs now redact `Authorization`, `Cookie` and `Set-Cookie`.
- **Rate limits:** `@Throttle({ default: … })` was silently ignored, because the app's throttlers are named `short`/`medium`/`long`. That included the existing limits on assessment submit and run. The new `@RateLimit()` helper (`common/throttle.ts`) targets the right throttler. Verified: the 6th OTP attempt within a minute gets 429.

### Validation
- **V1:** Payroll counts Present as 1 and Half Day as 0.5, validates the month, refuses to generate the same month twice, and runs in a transaction.
- **V2:** Permanent delete works only on trashed employees and runs in one transaction. The nightly purge continues if one employee fails.
- **V3:** A department PATCH only changes the fields that were sent.
- **V4:** Changing a student's email also changes their login email, after a uniqueness check.
- **V5:** See C2 above.
- **V7:** Leave approval is now atomic.
- **V6, V8:** Covered on the routes above. Remaining `any` bodies are listed for follow-up.

### Duplicate and dead code
- **D1:** The Designations controller and service now live in `designations/` with access checks. The dead `designation/` folder was removed.
- **D2:** The refresh-token write was removed.
- **D4:** The dead RTK endpoints and the no-op invalidation were removed.
- **D5:** Unused dependencies and dead files were removed.
- **D6:** The random system-health numbers were removed.

### Performance
- **P2:** `/attendance` defaults to the last 31 days. `/enquiries` returns at most 1000 rows.
- **P3:** Dashboard queries run in parallel. Polling is every 2 minutes and pauses in background tabs.
- **P4:** Auth no longer loads `role.permissions`.
- **P5:** The due-task cron reads admins once and creates notifications in one call.
- **P6:** The login 3D hero, dashboard charts, xlsx, jspdf and html2canvas now load on demand.
- **P7:** The employee list and renewals refresh after edits.
- **P8:** The dashboard uses the shared Redis setting.

### Code quality
- The guarded `JSON.parse`, the redirect-loop fix, pinch-zoom and the `console.log` are all fixed.
- **Test harness: 47/47 suites pass.**

### Multi-tenancy (later request)
- See `PLATFORM.md`. Tenant isolation, the Super Admin platform pages and the migration are built and tested locally. The migration is not applied to Supabase.

### Your call
- **P1 (indexes):** Indexes were added to `schema.prisma`, but they are **not pushed to Supabase**. They need your approval, and the SQL diff is ready.
- **S2 (retake policy):** Should students get one attempt only?
- **S11:** Moving the JWT to an HttpOnly cookie needs a shared domain for the admin and the API.
- **S12:** Rotate the database password that sits in `server/.env`.
- **S13:** Move `xlsx` to the CDN build.
- **D6:** The fake Reports download and the Settings 2FA / cache / backup buttons need real wiring or removal.
- **Attendance uniqueness:** A unique constraint per person per day needs a data check before it can be added.
