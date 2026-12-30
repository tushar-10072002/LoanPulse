# LoanPulse: LoanMaster Loan Management (Project P_019)
Tushar | 2300320130259 | CSE-DS | ABES Engineering College

Loan application, risk assessment, disbursement, repayment tracking and notifications.
Python 3.10 or newer, Django 5.2. SQLite by default, Oracle optional.

## Run (Windows)
Double-click `setup_and_run.bat` (internet is needed the first time).

## Run (manual)
    pip install -r requirements.txt
    python manage.py makemigrations loans
    python manage.py migrate
    python manage.py seed_demo
    python manage.py test loans
    python manage.py runserver

## Demo users (local demo only), password Demo@12345
borrower, officer, risk, finance

## Demo flow
borrower applies -> officer assesses -> risk approves -> finance disburses -> borrower pays.
Reminders: `python manage.py send_reminders`

## Oracle
Install `oracledb`, set DB_ENGINE=oracle, DB_DSN, DB_USER, DB_PASSWORD, then run migrate.

Credit score, KYC and fund transfer are simulated. Use dummy data only.
