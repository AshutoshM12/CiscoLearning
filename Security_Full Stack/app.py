import os
import sqlite3
from functools import wraps

import click
import pymysql
from flask import Flask, g, jsonify, render_template, request
from werkzeug.security import check_password_hash, generate_password_hash


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get("EMPLOYEE_DATABASE", "employees.db"),
        MYSQL_HOST=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        MYSQL_PORT=int(os.environ.get("MYSQL_PORT", "3306")),
        MYSQL_DATABASE=os.environ.get("MYSQL_DATABASE", "employee_management"),
        MYSQL_USER=os.environ.get("MYSQL_USER", "root"),
        MYSQL_PASSWORD=os.environ.get("MYSQL_PASSWORD", ""),
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if config:
        app.config.update(config)
    if not app.config["MYSQL_USER"] or not app.config["MYSQL_DATABASE"]:
        raise RuntimeError("Set MYSQL_USER and MYSQL_DATABASE before starting.")
    memory_users = {}
    memory_employees = []

    def mysql_database():
        if "mysql_database" not in g:
            g.mysql_database = pymysql.connect(
                host=app.config["MYSQL_HOST"],
                port=app.config["MYSQL_PORT"],
                user=app.config["MYSQL_USER"],
                password=app.config["MYSQL_PASSWORD"],
                database=app.config["MYSQL_DATABASE"],
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
                connect_timeout=5,
                read_timeout=5,
                write_timeout=5,
            )
        return g.mysql_database

    def database():
        if "database" not in g:
            g.database = sqlite3.connect(app.config["DATABASE"])
            g.database.row_factory = sqlite3.Row
        return g.database

    @app.teardown_appcontext
    def close_database(error):
        connection = g.pop("database", None)
        if connection is not None:
            connection.close()
        mysql_connection = g.pop("mysql_database", None)
        if mysql_connection is not None:
            mysql_connection.close()

    try:
        with app.app_context():
            database().execute(
                "CREATE TABLE IF NOT EXISTS employees ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "name TEXT NOT NULL, email TEXT NOT NULL, department TEXT NOT NULL)"
            )
            database().commit()
        employee_database_available = True
    except sqlite3.Error:
        app.logger.warning("Employee database unavailable; using in-memory storage")
        employee_database_available = False

    def find_user(username):
        try:
            with mysql_database().cursor() as cursor:
                cursor.execute(
                    "SELECT password_hash FROM users WHERE username = %s",
                    (username,),
                )
                user = cursor.fetchone()
            if user:
                return user
        except (pymysql.OperationalError, pymysql.InterfaceError):
            app.logger.warning("Authentication database unavailable; using in-memory accounts")
        return memory_users.get(username)

    def valid_credentials(username, password):
        if not username or not password:
            return False
        user = find_user(username)
        if user:
            try:
                return check_password_hash(user["password_hash"], password)
            except (ValueError, TypeError):
                pass
        return False

    def require_authentication(view):
        @wraps(view)
        def authenticated_view(*args, **kwargs):
            auth = request.authorization
            authenticated = bool(
                auth and auth.type.lower() == "basic"
                and valid_credentials(auth.username, auth.password)
            )
            if not authenticated:
                response = jsonify(error="Authentication required")
                response.status_code = 401
                response.headers["WWW-Authenticate"] = (
                    'Basic realm="Employees", charset="UTF-8"'
                )
                return response
            return view(*args, **kwargs)

        return authenticated_view

    @app.errorhandler(pymysql.MySQLError)
    def authentication_database_unavailable(error):
        app.logger.error("Authentication database unavailable")
        return jsonify(error="Authentication service unavailable"), 503

    @app.cli.command("create-user")
    @click.option("--username", required=True)
    @click.password_option()
    def create_user(username, password):
        if not username or len(username) > 255 or not password:
            raise click.ClickException("A username (at most 255 characters) and password are required.")
        try:
            with mysql_database().cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, generate_password_hash(password)),
                )
        except pymysql.IntegrityError:
            raise click.ClickException("That username already exists.") from None
        except pymysql.MySQLError:
            raise click.ClickException("Cannot create user. Check MySQL connection and table setup.") from None
        click.echo("User created.")

    @app.after_request
    def security_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.post("/register")
    def register():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Request body must be a JSON object"), 400
        username, password = data.get("username"), data.get("password")
        if (not isinstance(username, str) or not username.strip() or
                len(username.strip()) > 255 or ":" in username or
                not isinstance(password, str) or not password or len(password) > 255):
            return jsonify(error="Enter a valid username and password"), 400
        username = username.strip()
        if username in memory_users:
            return jsonify(error="That username already exists"), 409
        password_hash = generate_password_hash(password)
        try:
            with mysql_database().cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, password_hash),
                )
        except pymysql.IntegrityError:
            return jsonify(error="That username already exists"), 409
        except (pymysql.OperationalError, pymysql.InterfaceError):
            memory_users[username] = {"password_hash": password_hash}
            return jsonify(message="Account created", temporary=True), 201
        return jsonify(message="Account created", temporary=False), 201

    @app.post("/login")
    def login():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("username"), str) or not isinstance(data.get("password"), str):
            return jsonify(error="Enter your username and password"), 400
        if not valid_credentials(data["username"], data["password"]):
            return jsonify(error="Invalid username or password"), 401
        return jsonify(
            message="Signed in",
            temporary_account=data["username"] in memory_users,
            temporary_employees=not employee_database_available,
        )

    @app.get("/employees")
    @require_authentication
    def get_employees():
        if not employee_database_available:
            return jsonify(memory_employees)
        employees = database().execute(
            "SELECT id, name, email, department FROM employees ORDER BY id"
        ).fetchall()
        return jsonify([dict(employee) for employee in employees])

    @app.post("/employees")
    @require_authentication
    def post_employee():
        if not request.is_json:
            return jsonify(error="Content-Type must be application/json"), 415
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Request body must be a JSON object"), 400
        employee = {}
        for field in ("name", "email", "department"):
            value = data.get(field)
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > 255:
                return jsonify(error=f"{field} must be a non-empty string of at most 255 characters"), 400
            employee[field] = value.strip()
        if "@" not in employee["email"] or any(
            character.isspace() for character in employee["email"]
        ):
            return jsonify(error="email must be a valid email address"), 400
        if not employee_database_available:
            result = {"id": len(memory_employees) + 1, **employee}
            memory_employees.append(result)
            return jsonify(result), 201
        connection = database()
        cursor = connection.execute(
            "INSERT INTO employees (name, email, department) VALUES (?, ?, ?)",
            (employee["name"], employee["email"], employee["department"]),
        )
        connection.commit()
        return jsonify(id=cursor.lastrowid, **employee), 201

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))