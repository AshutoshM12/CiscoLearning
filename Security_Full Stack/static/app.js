const byId = (id) => document.getElementById(id);
const authForm = byId("auth-form");
const employeeForm = byId("employee-form");
const dialog = byId("employee-dialog");
let mode = "login";
let authorization = "";
let employees = [];

function showIcons() {
  if (window.lucide) window.lucide.createIcons();
}

function setMode(nextMode) {
  mode = nextMode;
  const signingIn = mode === "login";
  byId("login-tab").classList.toggle("active", signingIn);
  byId("register-tab").classList.toggle("active", !signingIn);
  byId("login-tab").setAttribute("aria-selected", signingIn);
  byId("register-tab").setAttribute("aria-selected", !signingIn);
  byId("auth-heading").textContent = signingIn ? "Good to see you." : "Let's get started.";
  byId("auth-copy").textContent = signingIn ? "Sign in to your account to access your directory." : "Create an account to access your directory.";
  byId("auth-submit").innerHTML = `${signingIn ? "Sign in" : "Create account"} <i data-lucide="arrow-right"></i>`;
  byId("password").autocomplete = signingIn ? "current-password" : "new-password";
  byId("auth-message").textContent = "";
  showIcons();
}

async function requestJson(path, options = {}) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data;
}

function basicCredentials(username, password) {
  const bytes = new TextEncoder().encode(`${username}:${password}`);
  return `Basic ${btoa(Array.from(bytes, (byte) => String.fromCharCode(byte)).join(""))}`;
}

function renderEmployees() {
  const search = byId("search").value.trim().toLowerCase();
  const filtered = employees.filter((employee) => [employee.name, employee.email, employee.department].some((value) => value.toLowerCase().includes(search)));
  const list = byId("employee-list");
  list.replaceChildren();
  for (const employee of filtered) {
    const row = document.createElement("tr");
    const nameCell = document.createElement("td");
    const person = document.createElement("div");
    person.className = "person";
    const avatar = document.createElement("span");
    avatar.className = "avatar";
    avatar.textContent = employee.name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
    const name = document.createElement("span");
    name.className = "person-name";
    name.textContent = employee.name;
    person.append(avatar, name);
    nameCell.append(person);
    const email = document.createElement("td");
    email.textContent = employee.email;
    const department = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = "department";
    badge.textContent = employee.department;
    department.append(badge);
    row.append(nameCell, email, department);
    list.append(row);
  }
  byId("employee-count").textContent = employees.length;
  byId("empty-state").classList.toggle("hidden", filtered.length > 0);
  byId("empty-title").textContent = search ? "No matching people" : "No people here yet";
  byId("empty-copy").textContent = search ? "Try a different search term." : "Add your first employee to start building your directory.";
}

async function loadEmployees() {
  employees = await requestJson("/employees", { headers: { Authorization: authorization } });
  renderEmployees();
}

byId("login-tab").addEventListener("click", () => setMode("login"));
byId("register-tab").addEventListener("click", () => setMode("register"));
authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const username = byId("username").value.trim();
  const password = byId("password").value;
  byId("auth-message").textContent = "";
  byId("auth-submit").disabled = true;
  try {
    const result = await requestJson(`/${mode}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username, password }) });
    if (mode === "register") {
      setMode("login");
      byId("password").value = "";
      byId("auth-message").textContent = result.temporary ? "Account created for this session. Sign in below." : "Account created. Sign in below.";
      byId("password").focus();
    } else {
      authorization = basicCredentials(username, password);
      await loadEmployees();
      byId("auth-view").classList.add("hidden");
      byId("directory-view").classList.remove("hidden");
      byId("sign-out").classList.remove("hidden");
      byId("password").value = "";
      const notice = byId("storage-notice");
      const temporary = [];
      if (result.temporary_account) temporary.push("Your account");
      if (result.temporary_employees) temporary.push("employee records");
      notice.classList.toggle("hidden", !temporary.length);
      notice.querySelector("span").textContent = `${temporary.join(" and ")} ${temporary.length === 1 && result.temporary_account ? "is" : "are"} temporary and will be lost when the server restarts.`;
    }
  } catch (error) {
    authorization = "";
    byId("auth-message").textContent = error.message || "Unable to connect. Please try again.";
  } finally {
    byId("auth-submit").disabled = false;
  }
});

byId("sign-out").addEventListener("click", () => {
  authorization = "";
  employees = [];
  byId("search").value = "";
  byId("directory-view").classList.add("hidden");
  byId("sign-out").classList.add("hidden");
  byId("auth-view").classList.remove("hidden");
  setMode("login");
});
byId("search").addEventListener("input", renderEmployees);
byId("open-add").addEventListener("click", () => { employeeForm.reset(); byId("employee-message").textContent = ""; dialog.showModal(); });
byId("close-add").addEventListener("click", () => dialog.close());
byId("cancel-add").addEventListener("click", () => dialog.close());
employeeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(employeeForm));
  const submit = employeeForm.querySelector('[type="submit"]');
  submit.disabled = true;
  byId("employee-message").textContent = "";
  try {
    await requestJson("/employees", { method: "POST", headers: { Authorization: authorization, "Content-Type": "application/json" }, body: JSON.stringify(data) });
    await loadEmployees();
    dialog.close();
  } catch (error) {
    byId("employee-message").textContent = error.message || "Unable to connect. Please try again.";
  } finally {
    submit.disabled = false;
  }
});
showIcons();