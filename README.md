# Shaik's Products: E-commerce Web Store

**Live demo:** https://ecommerce-webstore.onrender.com/
*Hosted on a free plan, so the first visit after a quiet period can take up to a minute to load.*

A full stack e-commerce web app built with **Python (FastAPI)** and plain **HTML, CSS and JavaScript**. Customers can browse and search products, add them to a cart, create an account and place orders. An admin page lets the store owner manage products and see all orders.

## Screenshots

![Store page](screenshots/store.png)
![Admin page](screenshots/admin.png)

## Features

- Product catalogue with images, categories, search and a category filter
- Shopping cart that is kept in the browser between visits
- Signup and login with hashed passwords (bcrypt) and token-based sessions (JWT)
- Checkout that requires login, checks stock and reduces it when an order is placed
- Order history for each logged-in user
- Admin page to add products, edit name, description, price, stock, category and image, and view all customers' orders
- Admin rights are checked on the server, not just hidden in the page

## Tech stack

| Part | Technology |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite (local), PostgreSQL on Neon (live) |
| Authentication | bcrypt, PyJWT |
| Frontend | HTML, CSS, vanilla JavaScript |
| Hosting | Render (app), Neon (PostgreSQL database) |

## API overview

| Method | Endpoint | Access |
| --- | --- | --- |
| GET | `/api/products` | Public |
| GET | `/api/products/{id}` | Public |
| POST | `/api/signup` | Public |
| POST | `/api/login` | Public |
| POST | `/api/orders` | Logged-in users |
| GET | `/api/my-orders` | Logged-in users |
| POST | `/api/products` | Admin |
| PUT | `/api/products/{id}` | Admin |
| GET | `/api/admin/orders` | Admin |

Interactive API docs are available at `/docs` when the app is running.

## Run it locally

You need Python 3.10 or newer.

```
git clone https://github.com/Jubershaik878/Ecommerce-Webstore.git
cd Ecommerce-Webstore
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

On Mac or Linux, use `source venv/bin/activate` instead of `venv\Scripts\activate`.

Open http://127.0.0.1:8000 for the store. The database file is created automatically on first run, with sample products.


### Becoming the admin

1. Create an account on the store page.
2. Set an `ADMIN_EMAIL` environment variable to the email you used (or change the default value of `ADMIN_EMAIL` in `main.py`).
3. Log out and log in again. An **Admin** link appears at the top.


### Optional settings

- `SECRET_KEY`: your own long random text. Without it, the app uses a development-only default, which is not safe for a real deployment.
- `DATABASE_URL`: a PostgreSQL connection string. Without it, the app uses a local SQLite file.
- `ADMIN_EMAIL`: the email address of the admin account.

## Project structure

```
main.py            FastAPI app: models, API routes, authentication
requirements.txt   Python dependencies
frontend/
  index.html       Store page
  app.js           Products, cart, login, orders
  admin.html       Admin page
  admin.js         Product and order management
  style.css        Styles
  images/          Product images
```

## What I learned

- How a website's pages, server and database work together
- How login works, including storing passwords securely
- Giving the store owner extra permissions that normal customers don't have
- Putting a project online with a hosted database, and keeping private settings out of the code

## Planned improvements

- Upload product images from the admin page
- Payment integration (test mode)