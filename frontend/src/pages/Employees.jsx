import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  BriefcaseBusiness,
  CheckCircle2,
  Mail,
  MoreHorizontal,
  Search,
  ShieldCheck,
  UserPlus,
  Users,
  X,
} from "lucide-react";

import Navbar from "../components/Navbar";
import api from "../services/api";

function Employees() {
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(null);

  const [form, setForm] = useState({
    employee_id: "",
    razorpay_employee_id: "",
    full_name: "",
    corporate_email: "",
    role: "operations",
    department: "Finance Operations",
    designation: "",
  });

  const loadEmployees = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/employees/razorpay");
      setEmployees(response.data || []);
    } catch (err) {
      console.error("Employee loading failed:", err);

      if (err.response?.status === 401) {
        setError("Your employee session has expired. Please sign in again.");
      } else if (err.response?.status === 403) {
        setError("You are not authorized to manage employees.");
      } else {
        setError("Unable to load employee records.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
  const loadInitialEmployees = async () => {
    await loadEmployees();
  };

  loadInitialEmployees();
}, []);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    setSubmitting(true);
    setError("");
    setSuccess(null);

    try {
      const response = await api.post(
        "/employees/razorpay",
        form,
      );

      setSuccess({
        message:
          response.data?.message ||
          "Employee provisioned successfully.",
        token: response.data?.invitation_token || "",
      });

      setForm({
        employee_id: "",
        razorpay_employee_id: "",
        full_name: "",
        corporate_email: "",
        role: "operations",
        department: "Finance Operations",
        designation: "",
      });

      await loadEmployees();
    } catch (err) {
      console.error("Employee provisioning failed:", err);

      if (err.response?.status === 401) {
        setError("Your employee session has expired. Please sign in again.");
      } else if (err.response?.status === 403) {
        setError("You are not authorized to provision employees.");
      } else {
        setError(
          err.response?.data?.detail ||
            "Employee provisioning failed.",
        );
      }
    } finally {
      setSubmitting(false);
    }
  };

  const filteredEmployees = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) {
      return employees;
    }

    return employees.filter((employee) =>
      [
        employee.employee_id,
        employee.razorpay_employee_id,
        employee.full_name,
        employee.corporate_email,
        employee.department,
        employee.designation,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase()
        .includes(query),
    );
  }, [employees, search]);

  const operationsCount = employees.filter(
    (employee) =>
      employee.designation
        ?.toLowerCase()
        .includes("operations"),
  ).length;

  const reviewerCount = employees.filter(
    (employee) =>
      employee.designation
        ?.toLowerCase()
        .includes("review"),
  ).length;

  const departmentCount = new Set(
    employees
      .map((employee) => employee.department)
      .filter(Boolean),
  ).size;

  return (
    <div className="app-shell">
      <Navbar />

      <main className="app-main employees-page">
        <header className="employees-header">
          <div>
            <div className="page-eyebrow">
              <Users size={14} />
              EMPLOYEE MANAGEMENT
            </div>

            <h1>Employees</h1>

            <p>
              Manage employee profiles, roles, access, and
              account onboarding from one place.
            </p>
          </div>

          <button
            type="button"
            className="employees-primary-action"
            onClick={() =>
              document
                .getElementById("provision-employee")
                ?.scrollIntoView({
                  behavior: "smooth",
                  block: "center",
                })
            }
          >
            <UserPlus size={18} />
            Provision Employee
          </button>
        </header>

        {error && (
          <div className="employees-alert employees-alert-error">
            <AlertTriangle size={18} />

            <div>
              <strong>Operation failed</strong>
              <span>{error}</span>
            </div>

            <button
              type="button"
              onClick={() => setError("")}
              aria-label="Dismiss"
            >
              <X size={18} />
            </button>
          </div>
        )}

        {success && (
          <div className="employees-alert employees-alert-success">
            <CheckCircle2 size={19} />

            <div>
              <strong>{success.message}</strong>

              {success.token && (
                <>
                  <span>
                    Development invitation token created.
                  </span>

                  <code>{success.token}</code>

                  <small>
                    In production, this token would be
                    delivered through the approved invitation
                    channel.
                  </small>
                </>
              )}
            </div>

            <button
              type="button"
              onClick={() => setSuccess(null)}
              aria-label="Dismiss"
            >
              <X size={18} />
            </button>
          </div>
        )}

        <section className="employee-metrics">
          <div className="employee-metric-card">
            <div className="employee-metric-icon blue">
              <Users size={21} />
            </div>

            <div>
              <span>Total Employees</span>
              <strong>{employees.length}</strong>
              <small>Employee profiles</small>
            </div>
          </div>

          <div className="employee-metric-card">
            <div className="employee-metric-icon green">
              <BriefcaseBusiness size={21} />
            </div>

            <div>
              <span>Operations</span>
              <strong>{operationsCount}</strong>
              <small>Operations staff</small>
            </div>
          </div>

          <div className="employee-metric-card">
            <div className="employee-metric-icon amber">
              <ShieldCheck size={21} />
            </div>

            <div>
              <span>Reviewers</span>
              <strong>{reviewerCount}</strong>
              <small>Review functions</small>
            </div>
          </div>

          <div className="employee-metric-card">
            <div className="employee-metric-icon purple">
              <BriefcaseBusiness size={21} />
            </div>

            <div>
              <span>Departments</span>
              <strong>{departmentCount}</strong>
              <small>Active departments</small>
            </div>
          </div>
        </section>

        <section className="employees-layout">
          <div className="employees-directory panel-card">
            <div className="panel-card-header">
              <div>
                <span className="panel-label">
                  EMPLOYEE DIRECTORY
                </span>

                <h2>FinControl employees</h2>

                <p>
                  {employees.length} employee
                  {employees.length === 1 ? "" : "s"} in the
                  system
                </p>
              </div>

              <div className="employee-search">
                <Search size={17} />

                <input
                  type="text"
                  placeholder="Search employees..."
                  value={search}
                  onChange={(event) =>
                    setSearch(event.target.value)
                  }
                />
              </div>
            </div>

            {loading ? (
              <div className="employees-loading">
                <div className="loading-spinner" />
                <span>Loading employee directory...</span>
              </div>
            ) : filteredEmployees.length === 0 ? (
              <div className="employees-empty">
                <div className="employees-empty-icon">
                  <Users size={27} />
                </div>

                <h3>
                  {employees.length === 0
                    ? "No employees found"
                    : "No matching employees"}
                </h3>

                <p>
                  {employees.length === 0
                    ? "Provision an employee to create the first operational profile."
                    : "Try a different name, employee ID, or department."}
                </p>
              </div>
            ) : (
              <div className="employee-table">
                <div className="employee-table-head">
                  <span>Employee</span>
                  <span>Department</span>
                  <span>Role / Designation</span>
                  <span>Status</span>
                  <span />
                </div>

                {filteredEmployees.map((employee) => (
                  <div
                    className="employee-table-row"
                    key={employee.employee_id}
                  >
                    <div className="employee-identity">
                      <div className="employee-avatar">
                        {employee.full_name
                          ?.slice(0, 2)
                          .toUpperCase() ||
                          "EM"}
                      </div>

                      <div>
                        <strong>
                          {employee.employee_id}
                        </strong>

                        <span>
                          {employee.full_name}
                        </span>

                        <small>
                          {employee.corporate_email}
                        </small>
                      </div>
                    </div>

                    <div className="employee-department">
                      <strong>
                        {employee.department ||
                          "Finance Operations"}
                      </strong>

                      <span>
                        {employee.razorpay_employee_id}
                      </span>
                    </div>

                    <div className="employee-role">
                      <span className="employee-role-pill">
                        {employee.designation ||
                          "Employee"}
                      </span>
                    </div>

                    <div>
                      <span className="employee-status">
                        <span />
                        Active
                      </span>
                    </div>

                    <button
                      type="button"
                      className="employee-more"
                      aria-label="Employee actions"
                    >
                      <MoreHorizontal size={18} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <aside
            id="provision-employee"
            className="provision-card"
          >
            <div className="provision-header">
              <div className="provision-header-icon">
                <UserPlus size={22} />
              </div>

              <div>
                <span className="panel-label">
                  PROVISION NEW EMPLOYEE
                </span>

                <h2>Onboard a new team member</h2>

                <p>
                  Create an employee profile and generate a
                  secure account invitation.
                </p>
              </div>
            </div>

            <form
              className="provision-form"
              onSubmit={handleSubmit}
            >
              <div className="form-field">
                <label htmlFor="employee_id">
                  Employee ID
                </label>

                <input
                  id="employee_id"
                  name="employee_id"
                  value={form.employee_id}
                  onChange={handleChange}
                  placeholder="e.g. RP003"
                  required
                />
              </div>

              <div className="form-field">
                <label htmlFor="razorpay_employee_id">
                  Razorpay Employee ID
                </label>

                <input
                  id="razorpay_employee_id"
                  name="razorpay_employee_id"
                  value={form.razorpay_employee_id}
                  onChange={handleChange}
                  placeholder="e.g. RZP003"
                  required
                />
              </div>

              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="full_name">
                    Full Name
                  </label>

                  <input
                    id="full_name"
                    name="full_name"
                    value={form.full_name}
                    onChange={handleChange}
                    placeholder="Employee name"
                    required
                  />
                </div>

                <div className="form-field">
                  <label htmlFor="corporate_email">
                    Corporate Email
                  </label>

                  <div className="input-with-icon">
                    <Mail size={16} />

                    <input
                      id="corporate_email"
                      name="corporate_email"
                      type="email"
                      value={form.corporate_email}
                      onChange={handleChange}
                      placeholder="employee@razorpay.com"
                      required
                    />
                  </div>
                </div>
              </div>

              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="role">Role</label>

                  <select
                    id="role"
                    name="role"
                    value={form.role}
                    onChange={handleChange}
                  >
                    <option value="operations">
                      Operations
                    </option>
                    <option value="reviewer">
                      Reviewer
                    </option>
                    <option value="senior_reviewer">
                      Senior Reviewer
                    </option>
                  </select>
                </div>

                <div className="form-field">
                  <label htmlFor="department">
                    Department
                  </label>

                  <input
                    id="department"
                    name="department"
                    value={form.department}
                    onChange={handleChange}
                    placeholder="Finance Operations"
                    required
                  />
                </div>
              </div>

              <div className="form-field">
                <label htmlFor="designation">
                  Designation
                </label>

                <input
                  id="designation"
                  name="designation"
                  value={form.designation}
                  onChange={handleChange}
                  placeholder="e.g. Finance Operations Associate"
                />
              </div>

              <button
                type="submit"
                className="provision-submit"
                disabled={submitting}
              >
                {submitting ? (
                  <>
                    <span className="button-spinner" />
                    Provisioning...
                  </>
                ) : (
                  <>
                    <UserPlus size={18} />
                    Provision Employee
                  </>
                )}
              </button>
            </form>

            <div className="provision-security">
              <ShieldCheck size={17} />

              <div>
                <strong>Controlled onboarding</strong>

                <p>
                  Employee accounts are created through
                  authorized provisioning and invitation
                  flows.
                </p>
              </div>
            </div>
          </aside>
        </section>
      </main>
    </div>
  );
}

export default Employees;
