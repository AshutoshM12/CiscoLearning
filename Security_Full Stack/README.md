# Employee Management

A Flask employee directory with account registration, sign-in, search, and employee creation. Only registered users with the correct password can access employee records.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000/, create an account, and sign in. No database setup is required to try the app.

## Storage

Employees are stored in SQLite (`employees.db` by default). Set `EMPLOYEE_DATABASE` to change the path. If SQLite cannot be opened at startup, employee records are kept in memory instead.

Accounts use MySQL when available. Create the database and users table using `schema.sql` if you want persistent accounts. Configure `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` as needed. Defaults are `127.0.0.1`, `3306`, `employee_management`, `root`, and an empty password, respectively. Accounts can also be created with `flask --app app:create_app create-user --username admin` when MySQL is available.

When MySQL cannot connect, accounts created through the browser are held in memory. An account created in memory remains available to that running process, but is not saved to MySQL. Existing MySQL accounts cannot be verified while MySQL is unavailable. Accounts and employee records held in memory are **lost when the server restarts** and are not shared across processes. The app displays a notice when either is temporary. Do not rely on this fallback for production data.

## API

`POST /register` and `POST /login` accept JSON containing `username` and `password`. `GET /employees` and `POST /employees` require HTTP Basic authentication using a registered username and password. Employee creation accepts JSON fields `name`, `email`, and `department`.

## Tests

```bash
.venv/bin/python -m unittest -v
```

## Security

Local HTTP is for development only. HTTP Basic authentication encodes credentials but does not encrypt them. Use HTTPS, a production WSGI server, and rate limiting for deployment. Keep credentials out of source control and use a dedicated least-privilege MySQL account. Registration is open to anyone who can reach the application, and all registered accounts have the same access to employee records. The browser keeps credentials in memory until sign-out or refresh. Do not enable Flask debug mode in production.