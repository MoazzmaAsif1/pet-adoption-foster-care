# Pet Adoption & Foster Care System (ADBMS)

A full-stack web application for browsing pets, managing adoption and foster care requests, and demonstrating Advanced Database Management Systems (ADBMS) concepts using **Flask**, **MongoDB**, and **HTML/CSS/JavaScript**.

## Key Features & ADBMS Concepts
- **Schema Validation:** Strict MongoDB `$jsonSchema` validation on `users` and `pets` collections (`setup_database.py`).
- **Indexing & Query Optimization:** Unique index on user `email`, single-field and compound indexes on `pets`, and execution plan analysis (`explain` with `executionStats`).
- **Aggregation Pipeline:** Real-time status breakdown (`Available`, `Adopted`, `Fostered`) for the admin dashboard.
- **Concurrency Control:** Atomic updates (`find_one_and_update`) to prevent race conditions during reservations.
- **Pagination & Projection:** Filtered pet listings with page/limit pagination and field projection.
- **Transactions & Rollback:** Multi-collection session transaction and rollback demonstration.
- **Large Dataset Seeding:** Script (`seed.py`) to populate up to 10,000 pet records for performance testing.

## Project Structure
- `app.py` — Flask REST API backend (add your Flask entry file)
- `setup_database.py` — MongoDB schema validation, indexes, aggregation, concurrency, and transaction setup
- `seed.py` — Seeds sample/large dataset into `pets`
- `create_admin.py` — CLI script to create or promote an admin user
- `index.html`, `login.html`, `signup.html`, `pets.html`, `app.js`, `style.css` — Frontend UI and client logic
- `requirements.txt` — Python dependencies

## How to Run Locally
1. Create and activate a virtual environment, then install dependencies:
   ```bash
   pip install -r requirements.txt