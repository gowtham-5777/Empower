# EMPOWER — Master Architectural Blueprint (`masterplan.md`)

> **Connecting People. Creating Opportunities. Empowering Work.**  
> *Work does not disappear. Access to work does.*

| Attribute | Specification |
|---|---|
| **Project Name** | EMPOWER |
| **Product Category** | Hyperlocal Gig & Temporary Employment Marketplace |
| **Launch Footprint** | 5 Indian Metro Hubs: Hyderabad, Chennai, Bangalore, Delhi, Mumbai (scalable nationwide) |
| **Architecture Style** | Modular Monolithic Client-Server (Single Repository) |
| **Frontend** | React 18, Vite, Tailwind CSS, React Router v6, TanStack Query, Axios, React Three Fiber (Public Landing Only) |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn |
| **Database** | Neon PostgreSQL (Serverless — Pooled Runtime + Direct Migration URLs) |
| **Payments** | Razorpay Test Mode + Double-Entry Sandbox Escrow Ledger (Zero Real-Money Custody) |
| **Deployment** | Vercel (Frontend + Same-Origin `/api` Reverse Proxy) + Render (FastAPI) + Neon PostgreSQL |
| **Version** | 2.0 (Unified Production Blueprint) |

---

## 1. App Overview & Objectives

### 1.1 The Core Problem
India's temporary, seasonal, daily-wage, and task-based labor market is heavily fragmented across informal middlemen and word-of-mouth referrals. Skilled and unskilled workers face sudden layoffs between seasons (such as post-harvest rice mill slowdowns) with no organized way to discover nearby work, while households, small shopkeepers, and enterprises struggle to reliably hire verified short-term staff on short notice.

### 1.2 The EMPOWER Solution
EMPOWER organizes short-term, part-time, daily-wage, seasonal, contractual, and task-based employment into one structured, trust-oriented marketplace. Whether a family needs a private driver for 3 months, a homeowner needs a chef for a 3-day wedding, a shopkeeper needs a temporary caretaker while travelling, or a contractor needs 25 laborers for a 20-day site project, EMPOWER handles discovery, smart matching, digital agreements, sandboxed escrow tracking, messaging, and mutual reviews end-to-end.

### 1.3 Primary Objectives
1. Launch cleanly across **Hyderabad, Chennai, Bangalore, Delhi, and Mumbai** using a normalized `cities` + `localities` taxonomy so expanding to 50+ cities requires only data seeding, never code changes.
2. Provide **one unified identity account** while keeping **Worker** and **Employer** experiences in **strictly separate, role-tailored environments** with an effortless top-bar **Workspace Switcher**.
3. Support three distinct registration and verification tracks: **Job Seeker (Worker)**, **Individual / Household Employer**, and **Organization / Bulk-Hiring Employer**.
4. Deliver both **manual discovery (20+ curated job categories)** and **deterministic auto-matching (0–100% Match Score)** without runtime LLM costs.
5. Demonstrate a realistic, legally compliant **Razorpay Test Mode + Escrow Ledger** workflow with clear sandbox disclosures and fair evidence-based dispute resolution.
6. Stand out as both a **startup-ready MVP** and a **flagship engineering portfolio product** featuring a lazy-loaded 3D public showcase paired with high-speed, mobile-first operational dashboards.

### 1.4 North Star Metric
**Mutually Confirmed Successful Job Engagements Completed per Month** — measured strictly when both the employer and worker confirm completion of an active digital engagement.

---

## 2. Target Audience & Account Architecture

### 2.1 Unified Identity, Strictly Isolated Environments
A single person may drive part-time on weekends and hire an electrician for their home on Monday. Instead of forcing duplicate emails or mixing features into one cluttered dashboard:
* Users create **one core identity** (`users` table: email, phone, password).
* **Worker Mode (`/worker/*`)** and **Employer Mode (`/employer/*`)** are completely separate visual and functional environments with distinct layouts, color palettes, sidebars, and backend permission gates.
* Switching environments via the **Workspace Switcher** either enters the unlocked workspace or routes the user through that workspace's mandatory onboarding flow.

### 2.2 Tiered Registration & Verification Tracks

| User Track | Target Audience | Onboarding & Verification Requirements | Core Capabilities |
|---|---|---|---|
| **Worker (Job Seeker)** | Daily-wage workers, gig workers, drivers, chefs, tradespeople, 18+ college students, seasonal farm/mill laborers | Full name, city & preferred localities, selection from **20+ job categories**, skills, years of experience, expected wage & frequency, availability status, **valid non-Aadhaar ID/credential upload** (Driving License, PAN, Voter ID, Student ID, or Trade Certificate) | Browse & filter 5-city jobs, view Match Score recommendations, apply/withdraw, sign digital work agreements, chat, track escrow milestones, receive ratings |
| **Individual / Household Employer** | Families, homeowners, individuals, solo shopkeepers hiring for occasional or short-term tasks | Full name, city & locality, contact phone, basic identity verification (PAN, Voter ID, or Driving License) | Post single or short-term jobs, review matched applicants, accept candidates, sign agreements, initiate Razorpay Test Mode escrow, review workers |
| **Organization / Bulk Employer** | Rice mills, construction contractors, warehouses, event companies, retail chains, restaurants, logistics hubs | Organization legal/trade name, industry sector, office city & localities, authorized contact person, **business registration proof** (GSTIN, Shop & Establishment Certificate, or Trade License) | Post multi-vacancy & bulk-hiring campaigns, filter candidate tables, execute **batch Shortlist / Accept / Reject**, manage multiple simultaneous worker engagements |
| **Platform Administrator** | Internal operations & Trust/Safety team *(never self-registered; provisioned via CLI/seed only)* | Admin credentials + strict backend `is_admin` enforcement | Review ID & business verification queue, moderate users/jobs, adjudicate disputes (Release / Split / Refund), monitor KPIs & audit logs |

> **Privacy & Compliance Rule:** EMPOWER intentionally **does not collect or store raw Aadhaar numbers** to avoid UIDAI Vault and DPDP compliance liabilities during MVP/demo phases. Role-appropriate alternatives (e.g., Driving License for driving jobs, Trade/GSTIN proof for bulk organizations) are used instead.

---

## 3. Core Features & Functional Modules

### 3.1 Curated 20+ Job Category Taxonomy
Stored in the `job_categories` table (never hardcoded) and exposed as a searchable dropdown, filter bar, and quick-pick chips across both Worker onboarding and Job discovery:

1. Driving & Private Chauffeur *(license recommended)*
2. Cooking, Chefs & Catering
3. Agriculture & Seasonal Farm Labor
4. Construction, Masonry & Site Labor
5. Shop & Retail Assistance
6. Warehouse, Loading & Packaging
7. Delivery & Local Logistics
8. Housekeeping & Domestic Help
9. Event & Wedding Staff
10. Electrical & Wiring Services
11. Plumbing & Sanitary Work
12. Carpentry & Woodwork
13. Painting & Renovation
14. AC & Appliance Repair
15. Security & Watchman Services
16. Gardening & Landscaping
17. Tutoring & Academic Coaching
18. Office Admin & Data Entry
19. Elder Care & Babysitting
20. Vehicle Mechanic & Roadside Repair
21. *Other / Custom Task* (flexible catch-all)

### 3.2 Manual Discovery & Deterministic Auto-Matching
* **Faceted Search & Filtering:** Filter `OPEN` jobs by City (5 launch cities), Locality, Category (20+ options), Employment Type (`DAILY_WAGE`, `PART_TIME`, `TEMPORARY`, `SEASONAL`, `CONTRACTUAL`, `TASK_BASED`, `FULL_TIME`), Compensation Range, Pay Frequency (`HOURLY`, `DAILY`, `WEEKLY`, `MONTHLY`, `FIXED`), and keyword search with pagination.
* **Explainable `MatchingService` (0–100% Score):** Runs deterministically on the backend (zero LLM latency or API cost) to rank jobs for workers and rank applicants for employers:
  * **40%** — Category & Skill Overlap
  * **30%** — City & Locality Proximity Match
  * **15%** — Compensation vs. Expected Wage Alignment
  * **15%** — Worker Availability, Verification Badge & Average Rating

### 3.3 Single & Bulk Hiring + Digital Work Agreements (`Engagements`)
* **Bulk Vacancy Management:** Organization employers specify `vacancies >= 1` and toggle `is_bulk_campaign`. Applicants appear in a structured table supporting **batch Shortlist, Accept, and Reject** actions.
* **Transactional Capacity Locking:** Accepting an applicant locks the `jobs` row (`SELECT ... FOR UPDATE`), verifies `vacancies_filled < vacancies`, increments `vacancies_filled`, creates a dedicated `Engagement`, and automatically transitions the job to `FILLED` once capacity is reached.
* **Auto-Generated Digital Contract:** Every `Engagement` snapshots the agreed scope, location, start date, duration, agreed compensation, and transparent **3%–6% tiered platform fee**. Both employer and worker confirm/sign before work status moves to `ACTIVE`.

### 3.4 Razorpay Test Mode & Legal-Safe Sandbox Escrow
* **Full Checkout Workflow:** Employers initiate funding on an engagement via **Razorpay Checkout JS (Test Mode — `rzp_test_*`)**, previewing UPI/Card/NetBanking test payments with server-side HMAC signature verification (plus an automatic sandbox simulator fallback if Razorpay test keys are absent in local dev).
* **Tiered Platform Fee Preview:** Automatically calculates transparent platform commission (3%–6% depending on engagement value) and clearly separates Gross Employer Payment, Platform Fee, and Net Worker Payout.
* **Mandatory Legal Safeguard Popup:** Shown prior to completing checkout and whenever a user attempts live payment or bank payout actions:
  > *"Sandbox Workflow Notice: Real-money payments and bank settlements are not live yet. You are experiencing EMPOWER's Razorpay Test Mode workflow to preview how escrow protection operates. Live payments will launch once formal payment-aggregator onboarding is completed."*
* **Immutable Double-Entry Ledger:** Every financial milestone (`INITIATED → FUNDS_HELD → WORK_STARTED → COMPLETION_REQUESTED → RELEASED / DISPUTED / REFUNDED`) writes balanced debit/credit entries with idempotency keys to `ledger_entries`.

### 3.5 Fair Dispute Management & Trust System
* **No Arbitrary ₹0 Worker Forfeiture:** Disputes never auto-forfeit a worker's pay solely on an employer's click.
* **Evidence-Backed Resolution:** Either party can raise a dispute during `FUNDS_HELD`, `WORK_STARTED`, or `COMPLETION_REQUESTED`, freezing escrow release. Both sides attach text statements and evidence URLs.
* **Admin Dispute Courtroom:** Administrators review contract terms, chat context, and submitted evidence, then execute one of three audited ledger resolutions: **Full Release to Worker (100%)**, **Partial Split (custom %)**, or **Refund to Employer (100%)**.

### 3.6 Messaging, Mutual Reviews & Notifications
* **Job-Scoped Chat:** Conversations are strictly scoped to valid job/application participants, persisted in PostgreSQL, and updated via lightweight polling (upgradeable to WebSockets).
* **Mutual Reviews:** Unlocked only after `engagement.status == COMPLETED`. Ratings (1–5 stars + comment) enforce uniqueness per `(engagement_id, reviewer_id)`, prevent self-reviews, and update cached `avg_rating` on both profiles.
* **In-App Notifications:** Triggered on new applications, shortlist/accept decisions, contract signature requests, escrow status updates, chat messages, verification decisions, and dispute updates.

### 3.7 Revenue Strategy Showcase (MVP + Future Commercial Model)
* **Primary:** Tiered completion commission (3%–6% modeled in escrow breakdown) + Organization Subscription tiers (displayed on the public Pricing page).
* **Secondary:** Featured job boosts, optional background/skill verification services, corporate bulk-hiring packages.
* **Worker Access Rule:** Workers never pay to browse or apply for standard jobs.

---

## 4. High-Level Technical Stack Recommendations

| Layer | Technology | Rationale & Trade-Offs |
|---|---|---|
| **Frontend Core** | **React 18 + Vite + Tailwind CSS + React Router v6 + TanStack Query + Axios + Lucide React** | Component modularity, rapid builds, automatic caching/invalidation of job feeds and dashboards via TanStack Query. *Trade-off vs. Next.js:* Avoids running a second Node SSR server alongside FastAPI, cutting hosting complexity in half. |
| **3D Showcase** | **React Three Fiber (`@react-three/fiber`, `@react-three/drei`)** — *Isolated to Public Landing* | Delivers a standout interactive 3D hero (5-city India opportunity network & depth cards) while `React.lazy` code-splitting + reduced-motion/low-GPU detection guarantees fast mobile performance and automatic 2D fallback. |
| **Backend API** | **Python 3.12 + FastAPI + Pydantic v2 + Uvicorn + SlowAPI** | Clean modular monolith, strict request/response typing, built-in Swagger/OpenAPI docs, native Python compatibility for future ML matching. |
| **Database & ORM** | **Neon PostgreSQL + SQLAlchemy 2.0 + Alembic + psycopg2-binary** | Strict relational integrity, ACID transactions, row-level locking (`FOR UPDATE`) for bulk hiring and escrow ledgers. Uses Neon **pooled URL** at runtime (`pool_pre_ping=True`, `pool_recycle=300`) and **direct URL** for Alembic migrations. |
| **Auth & Security** | **Argon2id (`pwdlib[argon2]`) + JWT (`python-jose`) in `HttpOnly` Cookies** | Memory-hard password hashing, XSS-safe cookie tokens, plus `users.token_version` for immediate server-side logout invalidation. |
| **File Storage** | **Cloudinary Free Tier / Cloudflare R2** (with local dev upload fallback) | Render's filesystem resets on every deploy; external object storage keeps profile images, business logos, and verification documents persistent. |
| **Deployment** | **Vercel + Render + Neon** | Vercel rewrites `/api/:path*` directly to Render, keeping frontend and backend **same-origin** so `HttpOnly`, `Secure`, `SameSite=Lax` cookies work seamlessly in Chrome and Safari without third-party cookie blocking. |

---

## 5. Conceptual Data Model & State Machines

### 5.1 Entity Relationship Overview

```mermaid
erDiagram
    USERS ||--o| WORKER_PROFILES : has
    USERS ||--o| EMPLOYER_PROFILES : has
    USERS ||--o{ VERIFICATION_DOCUMENTS : uploads
    CITIES ||--o{ LOCALITIES : contains
    CITIES ||--o{ JOBS : located_in
    JOB_CATEGORIES ||--o{ JOBS : classifies
    USERS ||--o{ JOBS : posts_as_employer
    JOBS ||--o{ APPLICATIONS : receives
    USERS ||--o{ APPLICATIONS : submits_as_worker
    APPLICATIONS ||--o| ENGAGEMENTS : converts_to
    JOBS ||--o{ ENGAGEMENTS : spawns
    ENGAGEMENTS ||--o| ESCROW_RECORDS : funded_by
    ESCROW_RECORDS ||--o{ LEDGER_ENTRIES : records
    ENGAGEMENTS ||--o{ DISPUTES : may_have
    ENGAGEMENTS ||--o{ REVIEWS : collects
    JOBS ||--o{ CONVERSATIONS : scopes
    CONVERSATIONS ||--o{ MESSAGES : holds
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ ADMIN_AUDIT_LOGS : audited_by
```

### 5.2 Core Tables Summary (18 Entities)

1. **`users`**: `id`, `email` (unique), `phone` (unique), `password_hash`, `is_active`, `is_admin`, `token_version`, `created_at`, `updated_at`.
2. **`cities`**: `id`, `name` (unique), `slug`, `state`, `is_active` *(seeded: Hyderabad, Chennai, Bangalore, Delhi, Mumbai)*.
3. **`localities`**: `id`, `city_id` (FK), `name`, `pincode`.
4. **`job_categories`**: `id`, `slug` (unique), `name`, `icon_name`, `requires_license`, `sort_order`.
5. **`worker_profiles`**: `id`, `user_id` (unique FK), `full_name`, `city_id` (FK), `locality_id` (FK), `primary_category_ids` (JSONB/array), `skills` (JSONB/array), `experience_years`, `expected_wage`, `wage_unit`, `availability_status`, `bio`, `languages` (JSONB), `verification_status` (`UNVERIFIED` | `PENDING` | `VERIFIED` | `REJECTED`), `avg_rating`, `total_reviews`, `onboarding_completed`.
6. **`employer_profiles`**: `id`, `user_id` (unique FK), `employer_type` (`INDIVIDUAL` | `ORGANIZATION`), `display_name`, `business_name`, `industry`, `business_reg_number`, `city_id` (FK), `locality_id` (FK), `bio`, `logo_url`, `verification_status`, `avg_rating`, `total_reviews`, `onboarding_completed`.
7. **`verification_documents`**: `id`, `user_id` (FK), `target_workspace` (`WORKER` | `EMPLOYER`), `doc_type` (`DRIVING_LICENSE` | `PAN` | `VOTER_ID` | `STUDENT_ID` | `TRADE_CERT` | `GSTIN` | `SHOP_EST_LICENSE`), `doc_number_masked`, `file_url`, `status` (`PENDING` | `APPROVED` | `REJECTED`), `reviewed_by` (FK), `reviewer_notes`, `created_at`.
8. **`jobs`**: `id`, `employer_id` (FK), `category_id` (FK), `city_id` (FK), `locality_id` (FK), `title`, `description`, `employment_type`, `compensation_min`, `compensation_max`, `pay_frequency`, `duration_text`, `start_date`, `working_hours`, `required_skills` (JSONB), `vacancies`, `vacancies_filled`, `is_bulk_campaign`, `status` (`DRAFT` | `OPEN` | `FILLED` | `CLOSED` | `CANCELLED` | `EXPIRED`), `created_at`, `updated_at`.
9. **`applications`**: `id`, `job_id` (FK), `worker_id` (FK), `match_score`, `cover_note`, `status` (`APPLIED` | `SHORTLISTED` | `ACCEPTED` | `REJECTED` | `WITHDRAWN`), `applied_at`, `updated_at` *(partial unique index on `(job_id, worker_id)` where status in active states)*.
10. **`engagements`**: `id`, `job_id` (FK), `application_id` (unique FK), `employer_id` (FK), `worker_id` (FK), `agreed_amount`, `platform_fee_pct`, `platform_fee_amount`, `net_worker_amount`, `contract_terms_json`, `employer_signed_at`, `worker_signed_at`, `status` (`PENDING_SIGNATURE` | `ACTIVE` | `COMPLETION_REQUESTED` | `COMPLETED` | `DISPUTED` | `CANCELLED`), `created_at`, `updated_at`.
11. **`escrow_records`**: `id`, `engagement_id` (unique FK), `mode` (`SANDBOX_RAZORPAY` | `SANDBOX_SIMULATED`), `razorpay_order_id`, `razorpay_payment_id`, `gross_amount`, `platform_fee_amount`, `net_worker_amount`, `status` (`INITIATED` | `FUNDS_HELD` | `WORK_STARTED` | `COMPLETION_REQUESTED` | `RELEASED` | `PARTIALLY_SETTLED` | `DISPUTED` | `REFUNDED`), `created_at`, `updated_at`.
12. **`ledger_entries`**: `id`, `escrow_id` (FK), `idempotency_key` (unique), `entry_type` (`DEBIT` | `CREDIT`), `account_bucket` (`EMPLOYER_SANDBOX` | `ESCROW_HOLD` | `PLATFORM_FEE` | `WORKER_PAYOUT`), `amount`, `note`, `created_at`.
13. **`disputes`**: `id`, `engagement_id` (FK), `raised_by_id` (FK), `reason_category`, `description`, `evidence_urls` (JSONB), `counter_statement`, `counter_evidence_urls` (JSONB), `status` (`OPEN` | `UNDER_REVIEW` | `RESOLVED`), `resolution_type` (`RELEASE_WORKER` | `PARTIAL_SPLIT` | `REFUND_EMPLOYER`), `worker_payout_pct`, `resolved_by` (FK), `admin_notes`, `created_at`, `resolved_at`.
14. **`conversations`**: `id`, `job_id` (FK), `employer_id` (FK), `worker_id` (FK), `created_at` *(unique on `(job_id, employer_id, worker_id)`)*.
15. **`messages`**: `id`, `conversation_id` (FK), `sender_id` (FK), `body`, `is_read`, `created_at`.
16. **`reviews`**: `id`, `engagement_id` (FK), `reviewer_id` (FK), `reviewee_id` (FK), `rating` (1–5 check constraint), `comment`, `created_at` *(unique on `(engagement_id, reviewer_id)`)*.
17. **`notifications`**: `id`, `user_id` (FK), `title`, `body`, `link_path`, `is_read`, `created_at`.
18. **`admin_audit_logs`**: `id`, `admin_id` (FK), `action_type`, `target_entity`, `target_id`, `metadata_json`, `created_at`.

### 5.3 Core State Machines

```mermaid
stateDiagram-v2
    [*] --> PENDING_SIGNATURE: Application Accepted
    PENDING_SIGNATURE --> ACTIVE: Both Sign + Escrow Held
    ACTIVE --> COMPLETION_REQUESTED: Worker Marks Complete
    COMPLETION_REQUESTED --> COMPLETED: Employer Confirms (Release)
    ACTIVE --> DISPUTED: Dispute Raised
    COMPLETION_REQUESTED --> DISPUTED: Dispute Raised
    DISPUTED --> COMPLETED: Admin Release / Split
    DISPUTED --> CANCELLED: Admin Refund
    PENDING_SIGNATURE --> CANCELLED: Mutually Cancelled
```

---

## 6. User Interface Design Principles

### 6.1 Three Distinct Visual Worlds
* **Public Showcase (`/`):** Modern dark-indigo hero featuring a **lazy-loaded interactive 3D scene** (floating 5-city India opportunity nodes & layered workforce cards with automatic 2D CSS fallback on mobile/low-power devices), 20-sector explorer, transparent Escrow walkthrough, Assisted Onboarding (Mee Seva future roadmap) banner, Pricing preview, and live marketplace metrics.
* **Worker Environment (`/worker/*`):** Clean, high-contrast **Indigo + Emerald** light workspace optimized for mobile thumbs—featuring a prominent 20-category dropdown, 5-city/locality switcher, Match Score badges, one-tap Apply, active Engagement contract cards, and earnings/escrow tracker.
* **Employer Environment (`/employer/*`):** Crisp **Deep Slate + Amber** operational console—clearly distinguishing **Individual Employer** (streamlined single-task wizard) from **Organization / Bulk Employer** (multi-vacancy campaign tracker, sortable applicant table, bulk Shortlist/Accept/Reject toolbar, and Razorpay Test Mode escrow panel).
* **Admin Console (`/admin/*`):** Dedicated **Charcoal + Violet** operations interface for verification approvals, job/user moderation, dispute courtroom, and audit logs.

### 6.2 Zero-Confusion Navigation
* Every authenticated screen displays a persistent **Workspace Switcher** badge (`Worker Workspace` ↔ `Employer Workspace`).
* Switching into an uninitialized environment immediately opens that track's tailored onboarding wizard without logging out.
* Login page includes a clean **"Quick Demo Login"** drawer (Admin, Verified Worker, Individual Employer, Bulk Organization Employer) so recruiters and reviewers can explore every role end-to-end in seconds.

---

## 7. Security, Privacy & Compliance Architecture

1. **Authentication & Session Hygiene:**
   * Passwords hashed with **Argon2id** (never logged or serialized in API responses).
   * Signed JWTs delivered in `HttpOnly`, `Secure` (production), `SameSite=Lax` cookies using one consolidated `JWT_SECRET_KEY`.
   * Server-side logout increments `users.token_version`, immediately invalidating stale tokens.
2. **Backend-Enforced RBAC & Ownership:**
   * Dedicated FastAPI dependencies (`get_current_user`, `require_worker_profile`, `require_employer_profile`, `require_org_employer`, `require_admin`).
   * Strict resource ownership checks on every job edit, applicant decision, engagement signature, chat thread, and escrow action.
3. **CSRF, CORS & Rate Limiting:**
   * Explicit CORS origin allowlist (never `*` with credentials) + Vercel same-origin `/api` proxy in production.
   * Origin/Referer verification on state-changing cookie requests + `slowapi` rate limiting on auth, job creation, and application routes.
4. **Data Minimization & Legal Guardrails:**
   * No raw Aadhaar collection; phone numbers remain masked until shortlisting/acceptance.
   * Every payment screen and API response carries explicit `mode: "SANDBOX_*"` tagging and non-custody legal disclosures.

---

## 8. Development Phases & Milestones (5 Sprints)

| Sprint | Scope & Deliverables | Definition of Done |
|---|---|---|
| **Sprint 0 & 1** | **Repo Cleanup, Neon DB, Unified Auth & Tiered Onboarding** | Clean `.gitignore`, untrack `venv/` & `node_modules/`, `requirements.txt`, React+Vite+Tailwind bootstrap, all 18 SQLAlchemy models + Alembic migration on Neon, idempotent seed script (5 cities, 40 localities, 20+ categories, 4 demo accounts), unified Auth + Worker / Individual Employer / Bulk Org Employer onboarding gates + Workspace Switcher + `pytest` passing + `npm run build` clean. |
| **Sprint 2** | **5-City Marketplace, Bulk Hiring & Auto-Matching** | Job CRUD (single & bulk campaigns), 20-category dropdown & multi-filter discovery across 5 cities, deterministic 0–100% `MatchingService`, Worker Apply/Withdraw, Employer applicant table with batch Shortlist/Accept/Reject, transactional `vacancies_filled` & auto-`FILLED` state updates. |
| **Sprint 3** | **Contracts, Razorpay Sandbox Escrow, Chat & Reviews** | Auto-generated Engagement digital contracts, Razorpay Test Mode Checkout + HMAC signature check + "Live Payments Coming Soon" legal modal + double-entry `ledger_entries`, job-scoped Chat, mutual 1–5 Reviews on completion, in-app Notifications. |
| **Sprint 4** | **Admin Operations, Verification Queue & Dispute Courtroom** | Protected Admin Dashboard with KPI analytics, ID & Business Verification review queue (Approve/Reject + notes), User/Job moderation, Dispute evidence viewer + Release/Split/Refund atomic ledger execution, Admin Audit Log table. |
| **Sprint 5** | **3D Public Showcase, E2E Suite & Live Production Deploy** | Lazy-loaded React Three Fiber 3D Landing Page + 5-city interactive map/network (with 2D fallback), comprehensive `pytest` + Playwright E2E critical-path tests, one-click Demo Login switcher, live deployment to **Vercel + Render + Neon** with same-origin `/api` rewrite verified. |

---

## 9. Potential Challenges & Architectural Solutions

| Challenge | Engineering Mitigation |
|---|---|
| **Neon Serverless Cold-Start Disconnects** | Use Neon's pooled connection string for runtime with `pool_pre_ping=True`, `pool_recycle=300`, and `sslmode=require`; route Alembic migrations through `DIRECT_DATABASE_URL`. |
| **Vercel ↔ Render Cross-Domain Cookie Blocking** | Configure `vercel.json` rewrites (`/api/:path* → https://<render-service>.onrender.com/api/:path*`) so all browser auth requests remain same-origin. |
| **Bulk Hiring Vacancy Oversubscription** | Wrap acceptance endpoints in an ACID transaction with `SELECT ... FOR UPDATE` on the parent `jobs` row before incrementing `vacancies_filled`. |
| **3D Lag on Budget Android Devices** | Isolate WebGL exclusively to the public landing page, code-split via `React.lazy`, honor `prefers-reduced-motion`, and fall back cleanly to lightweight CSS cards if WebGL is unavailable. |
| **Two-Sided Marketplace Cold Start** | Seed hyperlocal high-frequency categories first (Drivers, Retail, Events, Warehouse, Construction) across defined localities in each launch city rather than diluting supply nationwide. |

---

## 10. Environment Configuration Contract (`.env.example`)

```env
# Runtime Environment
ENVIRONMENT=development
FRONTEND_URL=http://localhost:5173

# Neon PostgreSQL
DATABASE_URL=postgresql://user:password@ep-example-pooler.region.aws.neon.tech/empower_db?sslmode=require
DIRECT_DATABASE_URL=postgresql://user:password@ep-example.region.aws.neon.tech/empower_db?sslmode=require

# Authentication (Single Consolidated Secret)
JWT_SECRET_KEY=replace_with_64_char_cryptographically_random_hex_string
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=120

# Razorpay Test Mode (Optional — falls back to interactive simulator if omitted)
RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxxxx
RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxxxxxxxx

# Cloud Media Storage (Optional in local dev — falls back to /uploads)
CLOUDINARY_URL=cloudinary://api_key:api_secret@cloud_name
```

---

## 11. Future Expansion Possibilities

1. **Multilingual & Voice-First Access:** Telugu, Hindi, Tamil, Kannada, and Marathi interfaces paired with Web Speech API natural-language job search (*"Driving job near Kukatpally for 2 months"*).
2. **Assisted Kiosk Onboarding (Mee Seva / CSC Portal):** Dedicated operator mode allowing authorized local service centers to register low-literacy workers, upload documents, and track job alerts via SMS.
3. **Live RBI-Compliant Payments:** Transitioning the sandbox ledger to regulated split-settlement APIs (Razorpay Route / Cashfree) after formal entity incorporation, KYC, and legal sign-off.
4. **Real-Time WebSockets & Mobile Apps:** Upgrading chat/notifications to WebSockets and shipping a React Native mobile client backed by the exact same FastAPI REST APIs.
5. **Skill Upskilling & Enterprise Workforce Analytics:** Verified micro-certifications for workers and recurring seasonal staffing demand dashboards for large employers.