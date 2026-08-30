import { NavLink, useNavigate } from "react-router-dom";
import brand from "../config/brand";

function Navbar() {
  const navigate = useNavigate();

  const employeeId =
    localStorage.getItem("fincontrol_employee_id") ||
    "Employee";

  const role =
    localStorage.getItem("fincontrol_role") ||
    "Operations";

  const handleLogout = () => {
    localStorage.removeItem("fincontrol_access_token");
    localStorage.removeItem("fincontrol_employee_id");
    localStorage.removeItem("fincontrol_role");

    navigate("/login", { replace: true });
  };

  const navigationItems = [
    {
      label: "Dashboard",
      path: "/dashboard",
      icon: "⌂",
    },
    {
      label: "Reconciliation",
      path: "/reconciliation",
      icon: "↔",
    },
    {
      label: "Exceptions",
      path: "/exceptions",
      icon: "!",
    },
        {
      label: "Audit",
      path: "/audit",
      icon: "◷",
    },
    {
      label: "Employees",
      path: "/employees",
      icon: "♙",
    },
  ];

  return (
    <aside className="app-sidebar">
      <div className="sidebar-brand">
        <div className="sidebar-brand-mark">
  {brand.shortName}
</div>

        <div className="sidebar-brand-text">
          <p className="sidebar-brand-name">
  {brand.productName}
</p>

          <p className="sidebar-brand-subtitle">
  {brand.companyName.toUpperCase()}
</p>
        </div>
      </div>

      <nav className="sidebar-navigation">
        <p className="sidebar-section-label">
          OPERATIONS
        </p>

        {navigationItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `sidebar-link ${
                isActive ? "active" : ""
              }`
            }
          >
            <span className="sidebar-link-icon">
              {item.icon}
            </span>

            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-employee">
          <p className="sidebar-employee-label">
            SIGNED IN AS
          </p>

          <p className="sidebar-employee-name">
            {employeeId}
          </p>

          <p className="sidebar-employee-role">
            {role.replaceAll("_", " ")}
          </p>
        </div>

        <button
          type="button"
          className="logout-button"
          onClick={handleLogout}
        >
          Sign out
        </button>
      </div>
    </aside>
  );
}

export default Navbar;