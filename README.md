# UdyogLink — Your 24/7 Industrial Expo

Complete MSME industrial marketplace built with **Django 5.2**, **Bootstrap 5**, **Pillow**, **WhiteNoise**, and an **explainable AI supplier/buyer matching engine** grounded strictly in live database records.

> **Note on Workspace Setup:** No existing Django/Oscar repository was present in `/home/antigravity` when starting, so a clean modular Django 5.2 project was scaffolded inside `/home/antigravity/udyoglink`. Custom domain models were used instead of Django Oscar's single-retail-cart model so B2B bulk pricing, B2C retail pricing, B2D distributor partnerships, multi-role accounts, and digital exhibition stalls work natively without hacks.

## Architecture Diagram

```mermaid
flowchart TD
    Browser["Web / Mobile Browser (Bootstrap 5 + Custom Navy/Orange UI)"]
    URLs["config/urls.py"]
    MKT["apps.marketplace (Landing, Catalog, Stalls, Compare, RFQ, Orders)"]
    ACC["apps.accounts (Multi-Role Auth, User, Company, Factory Gallery)"]
    DASH["apps.dashboard (Seller, Buyer, Wholesaler, Distributor, Service, Admin)"]
    AI["apps.ai_engine (Explainable Scoring, NL Query Parser, Freight Calc)"]
    DB[("SQLite / PostgreSQL")]

    Browser --> URLs
    URLs --> MKT
    URLs --> ACC
    URLs --> DASH
    URLs --> AI
    MKT --> DB
    ACC --> DB
    DASH --> DB
    AI --> DB
```

## Database ER Diagram

```mermaid
erDiagram
    User }o--o{ Role : has
    User ||--o{ Company : owns
    Company ||--o{ CompanyImage : gallery
    Company ||--o| ExhibitionStall : exhibits
    Company ||--o{ Product : lists
    Industry ||--o{ Product : categorizes
    Product ||--o{ ProductImage : images
    User ||--o{ Requirement : posts
    Industry ||--o{ Requirement : tags
    Product ||--o{ Quotation : quotes
    User ||--o{ Quotation : requests
    Company ||--o{ Quotation : receives
    Quotation ||--o| Order : converts
    User ||--o{ Order : places
    Company ||--o{ Order : fulfills
    Company ||--o{ Partnership : distributes
    User ||--o{ Favourite : saves
    User ||--o{ Notification : receives
    Product ||--o{ RecommendationLog : scored
```

## Run Commands

```bash
cd /home/antigravity/udyoglink
source .venv/bin/activate
python manage.py migrate
python manage.py seed_udyoglink
python manage.py runserver 0.0.0.0:8000
```

### Run Automated Tests

```bash
python manage.py test apps.marketplace
```

## Demo Accounts

| Role(s) | Username | Password |
|---|---|---|
| Admin | `admin` | `admin1234` |
| Seller / Manufacturer + Buyer | `sharma_mfg` | `demo1234` |
| Wholesaler + Seller | `patel_bulk` | `demo1234` |
| Service Provider + Seller | `mehta_cnc` | `demo1234` |
| Distributor + Buyer | `apex_dist` | `demo1234` |
| Buyer | `priya_buyer` | `demo1234` |

## Completed Features

- Multi-role accounts (`Buyer`, `Seller / Manufacturer`, `Wholesaler`, `Distributor`, `Service Provider`, `Admin`) with role switching
- Navy / white / orange responsive landing page with realistic industrial photography
- Marketplace supporting **B2B** bulk, **B2C** retail (separate pricing), and **B2D** distribution channels
- Search & multi-facet filtering (industry, channel, type, state, price range, sort)
- Digital Exhibition Stalls & factory gallery
- Side-by-side supplier comparison
- Purchase & state-to-state road freight cost calculator
- Full RFQ lifecycle: buyer requests quote → seller replies → buyer accepts → auto-converts to Order
- Order tracking & seller dispatch status updates
- B2D distributor partnership request & approval workflow
- Open buyer purchase requirements board
- Explainable AI Supplier Finder & Buyer Recommendation engine + grounded JSON AI Assistant modal (zero hallucinated prices)
- Admin Console for business verification, product approval/featuring, and GMV metrics
- Django Admin (`/django-admin/`) registered for all models
- PostgreSQL-ready settings via `POSTGRES_*` env vars

## Future / Unfinished Extensions

- Live payment gateway (Razorpay/UPI checkout) for B2C direct orders
- Email/WhatsApp notification transport (currently in-app notifications)
- Real road-distance API / GST e-invoicing integration
