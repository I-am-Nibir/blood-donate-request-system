# Blood Donate & Request System

A Django web application where users can register as blood donors, create blood
requests, and find suitable donors based on blood group and location.

**Find a donor. Save a life.**

## Features

- **Authentication** — register, login, logout (Django built-in auth). Registration
  collects full name, email, phone number, blood group, location, and optional
  date of birth; profile page shows and updates this information, including an
  optional profile picture (media files).
- **Donor Profile (CRUD)** — create, view, update (including availability:
  Available / Not Available), and delete your own donor profile with name, blood
  group, phone, location, last donation date, and short description.
- **Blood Requests (CRUD)** — create, view, edit, delete, and update the status
  (Pending / Fulfilled / Cancelled) of your own requests: patient name, blood
  group required, hospital name and location, required date, number of bags,
  contact number, reason/description, and priority.
- **Donor Search** — filter donors by blood group, location, and availability,
  plus free-text search by name/location, with pagination.
- **Blood Request Listing** — filter active/all requests by blood group,
  location, and status, with pagination.
- **Details pages** — full donor details (including which groups they can donate
  to) and full request details (including compatible donor groups and available
  compatible donors).
- **Home page** — welcome section, quick actions (Find Blood Donor, Request
  Blood, Become a Donor, View Blood Requests), platform statistics, and recent
  active requests.
- **User dashboard** — my requests/pending counts, my donor profile, donors by
  blood group statistics, and recent requests.
- **Validation** — required fields, Bangladeshi mobile number format, positive
  number of bags (1–20), required date not in the past for new requests, last
  donation date not in the future, blood group from predefined choices.
- **Ownership protection** — users can only edit/delete/status-update their own
  donor profile and blood requests (other users' records return 404).
- **Bonus features implemented** — multi-filter donor search, pagination, profile
  picture upload, blood group compatibility information, Django messages,
  customized admin dashboard, responsive Bootstrap 5 design (vendored locally, so
  it works offline), blood request priority, and a statistics dashboard.
- Template inheritance (`base.html`), static files, media files, Django ORM,
  ModelForms, and URL routing throughout.

## Tech Stack

- Python, Django 5, SQLite
- HTML, Bootstrap 5 (vendored in `static/vendor/`), custom CSS, vanilla JavaScript

## Project Structure

```
blood-donate-request-system/
├── config/                  # Project settings, root URLs, WSGI/ASGI
├── blood/                   # Main app
│   ├── models.py            # UserProfile, DonorProfile, BloodRequest
│   ├── forms.py             # Register, profile, donor, request forms + validation
│   ├── views.py             # Home, dashboard, donor/request CRUD, search/filter
│   ├── urls.py
│   ├── admin.py             # Customized admin
│   ├── tests.py             # 20 tests
│   ├── migrations/
│   └── management/commands/seed_demo.py
├── templates/               # base.html + blood/ + registration/ templates
├── static/                  # css/, js/, vendor/ (Bootstrap)
├── screenshots/             # Genuine screenshots of the running app
├── manage.py
└── requirements.txt
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # optional demo donors + requests
python manage.py runserver
```

Open http://127.0.0.1:8000/

### Demo account (local only, created by `seed_demo`)

- Username: `arif`
- Password: `Demo@12345`

The seed creates 8 donors across all blood groups/locations and 5 blood
requests. Other demo users (`sarah`, `nusrat`, `tanvir`, `farhana`, …) use the
same password.

### Admin

```bash
python manage.py createsuperuser
```

Then visit http://127.0.0.1:8000/admin/ — donor availability and request
status/priority can be edited inline, with search and filters.

## Tests

```bash
python manage.py test blood
```

20 tests cover registration/profile, login/logout, login-required pages, donor
CRUD and ownership, blood request CRUD/status/ownership, form validation,
donor search/filter, request filtering, detail pages, and home/dashboard
statistics.

## Screenshots

See the `screenshots/` folder: home, donor search, donor list, donor details,
request list, request details, login, register, dashboard, profile, my
requests, create request, and mobile home.

## Notes

- One donor profile per user account (edit/delete it from the dashboard).
- Phone numbers are validated as Bangladeshi mobile numbers
  (e.g. `01712345678` or `+8801712345678`).
- Email notifications and a donor response system (optional bonuses) are not
  implemented.
