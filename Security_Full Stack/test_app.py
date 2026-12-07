import base64
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import pymysql
from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app


class EmployeeApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = {
            "TESTING": True,
            "DATABASE": os.path.join(self.directory.name, "employees.db"),
            "MYSQL_USER": "employee_app",
            "MYSQL_DATABASE": "employee_management",
        }
        self.users = {"admin": {"password_hash": generate_password_hash("test-password")}}
        self.mysql_connection = MagicMock()
        self.cursor = self.mysql_connection.cursor.return_value.__enter__.return_value
        self.cursor.fetchone.side_effect = lambda: self.users.get(
            self.cursor.execute.call_args.args[1][0]
        )
        self.mysql_patch = patch("app.pymysql.connect", return_value=self.mysql_connection)
        self.mysql_connect = self.mysql_patch.start()
        self.addCleanup(self.mysql_patch.stop)
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        credentials = base64.b64encode(b"admin:test-password").decode("ascii")
        self.headers = {"Authorization": f"Basic {credentials}"}
        self.employee = {
            "name": "Alex Smith",
            "email": "alex@example.com",
            "department": "Engineering",
        }

    def tearDown(self):
        self.directory.cleanup()

    def test_home_is_public(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_default_mysql_configuration_uses_root(self):
        with patch.dict(os.environ, {}, clear=True):
            app = create_app({"TESTING": True, "DATABASE": self.config["DATABASE"]})
        self.assertEqual(app.config["MYSQL_HOST"], "127.0.0.1")
        self.assertEqual(app.config["MYSQL_PORT"], 3306)
        self.assertEqual(app.config["MYSQL_DATABASE"], "employee_management")
        self.assertEqual(app.config["MYSQL_USER"], "root")
        self.assertEqual(app.config["MYSQL_PASSWORD"], "")

    def test_both_employee_routes_challenge_unauthenticated_requests(self):
        for method in (self.client.get, self.client.post):
            with self.subTest(method=method.__name__):
                response = method("/employees")
                self.assertEqual(response.status_code, 401)
                self.assertEqual(
                    response.headers["WWW-Authenticate"],
                    'Basic realm="Employees", charset="UTF-8"',
                )
        self.mysql_connect.assert_not_called()

    def test_wrong_credentials_are_rejected(self):
        for credentials in (b"admin:wrong", b"wrong:test-password"):
            with self.subTest(credentials=credentials):
                token = base64.b64encode(credentials).decode("ascii")
                response = self.client.get(
                    "/employees", headers={"Authorization": f"Basic {token}"}
                )
                self.assertEqual(response.status_code, 401)

    def test_employee_creation_listing_and_persistence(self):
        response = self.client.post("/employees", json=self.employee, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json, {"id": 1, **self.employee})
        reopened_client = create_app(self.config).test_client()
        response = reopened_client.get("/employees", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, [{"id": 1, **self.employee}])
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_invalid_employee_is_not_stored(self):
        for body in ({}, [], {**self.employee, "name": " "}, {**self.employee, "email": "invalid"}):
            with self.subTest(body=body):
                response = self.client.post("/employees", json=body, headers=self.headers)
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/employees", headers=self.headers).json, [])

    def test_non_json_body_is_rejected(self):
        response = self.client.post("/employees", data="name=Alex", headers=self.headers)
        self.assertEqual(response.status_code, 415)

    def test_malformed_json_is_rejected(self):
        response = self.client.post(
            "/employees", data="{", content_type="application/json", headers=self.headers
        )
        self.assertEqual(response.status_code, 400)

    def test_missing_mysql_configuration_fails_at_startup(self):
        with self.assertRaises(RuntimeError):
            create_app({**self.config, "MYSQL_USER": ""})

    def test_username_lookup_is_parameterized(self):
        credentials = base64.b64encode(b"' OR 1=1 --:test-password").decode("ascii")
        response = self.client.get(
            "/employees", headers={"Authorization": f"Basic {credentials}"}
        )
        self.assertEqual(response.status_code, 401)
        self.cursor.execute.assert_called_once_with(
            "SELECT password_hash FROM users WHERE username = %s", ("' OR 1=1 --",)
        )

    def test_removed_user_loses_access_on_next_request(self):
        self.assertEqual(self.client.get("/employees", headers=self.headers).status_code, 200)
        self.users.clear()
        self.assertEqual(self.client.get("/employees", headers=self.headers).status_code, 401)

    def test_mysql_failure_denies_unregistered_users(self):
        self.mysql_connect.side_effect = pymysql.OperationalError(2003, "Unavailable")
        for method in (self.client.get, self.client.post):
            with self.subTest(method=method.__name__):
                response = method("/employees", headers=self.headers)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json, {"error": "Authentication required"})
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_registration_and_login_when_mysql_is_unavailable(self):
        self.mysql_connect.side_effect = pymysql.OperationalError(2003, "Unavailable")
        credentials = {"username": "new-user", "password": "new-password"}
        self.assertEqual(self.client.post("/login", json=credentials).status_code, 401)
        response = self.client.post("/register", json=credentials)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json["temporary"])
        self.assertEqual(self.client.post("/register", json=credentials).status_code, 409)
        self.assertEqual(self.client.post("/login", json={**credentials, "password": "wrong"}).status_code, 401)
        self.assertEqual(self.client.post("/login", json=credentials).status_code, 200)
        token = base64.b64encode(b"new-user:new-password").decode("ascii")
        headers = {"Authorization": f"Basic {token}"}
        self.assertEqual(self.client.post("/employees", json=self.employee, headers=headers).status_code, 201)
        self.assertEqual(self.client.get("/employees", headers=headers).json, [{"id": 1, **self.employee}])
        self.assertEqual(create_app(self.config).test_client().post("/login", json=credentials).status_code, 401)

    def test_employee_storage_falls_back_when_sqlite_is_unavailable(self):
        app = create_app({**self.config, "DATABASE": os.path.join(self.directory.name, "missing", "employees.db")})
        client = app.test_client()
        self.assertEqual(client.post("/employees", json=self.employee, headers=self.headers).status_code, 201)
        self.assertEqual(client.get("/employees", headers=self.headers).json, [{"id": 1, **self.employee}])

    def test_registration_validates_credentials(self):
        for credentials in ({}, {"username": "a:b", "password": "secret"}, {"username": "alice", "password": ""}):
            with self.subTest(credentials=credentials):
                self.assertEqual(self.client.post("/register", json=credentials).status_code, 400)

    def test_registration_uses_mysql_and_hashes_password(self):
        response = self.client.post("/register", json={"username": "new-user", "password": "new-password"})
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.json["temporary"])
        query, parameters = self.cursor.execute.call_args.args
        self.assertEqual(query, "INSERT INTO users (username, password_hash) VALUES (%s, %s)")
        self.assertEqual(parameters[0], "new-user")
        self.assertTrue(check_password_hash(parameters[1], "new-password"))

    def test_plaintext_password_in_table_does_not_authenticate(self):
        self.users["admin"]["password_hash"] = "test-password"
        self.assertEqual(self.client.get("/employees", headers=self.headers).status_code, 401)

    def test_create_user_command_stores_password_hash(self):
        result = self.app.test_cli_runner().invoke(
            args=["create-user", "--username", "new-user"],
            input="new-password\nnew-password\n",
        )
        self.assertEqual(result.exit_code, 0, result.output)
        query, parameters = self.cursor.execute.call_args.args
        self.assertEqual(query, "INSERT INTO users (username, password_hash) VALUES (%s, %s)")
        self.assertEqual(parameters[0], "new-user")
        self.assertNotEqual(parameters[1], "new-password")
        self.assertTrue(check_password_hash(parameters[1], "new-password"))

    def test_mysql_connection_is_closed_after_request(self):
        self.client.get("/employees", headers=self.headers)
        self.mysql_connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()