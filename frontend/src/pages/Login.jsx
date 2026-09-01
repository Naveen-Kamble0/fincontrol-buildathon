import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { authApi } from "../services/api";

import "./Login.css";

function Login() {
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogin = async (event) => {
    event.preventDefault();

    setError("");

    if (!username.trim() || !password) {
      setError(
        "Username and password are required.",
      );

      return;
    }

    setLoading(true);

    try {
      const response = await authApi.login(
        username.trim(),
        password,
      );

      const {
        access_token,
        employee_id,
        role,
      } = response.data;

      localStorage.setItem(
        "fincontrol_access_token",
        access_token,
      );

      localStorage.setItem(
        "fincontrol_employee_id",
        employee_id,
      );

      localStorage.setItem(
        "fincontrol_role",
        role,
      );

      setPassword("");

      navigate("/dashboard", {
        replace: true,
      });
    } catch (err) {
      if (err.response?.data?.detail) {
        setError(
          err.response.data.detail,
        );
      } else {
        setError(
          "Unable to connect to the FinControl AI backend.",
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="login-page">
      <section className="login-shell">

        {/* =================================================
            BRAND PANEL
        ================================================= */}

        <div className="brand-panel">
          <div className="brand-mark">
            FN
          </div>

          <p className="brand-label">
            FINNOVA CAPITAL
          </p>

          <h1>
            FinControl AI
          </h1>

          <p className="brand-description">
            Financial operations control for
            secure, deterministic reconciliation
            and exception management.
          </p>

          <div className="security-note">
            <span className="security-dot" />

            <span>
              Secure employee operations
            </span>
          </div>
        </div>


        {/* =================================================
            LOGIN PANEL
        ================================================= */}

        <div className="login-panel">

          <div className="login-header">
            <p className="eyebrow">
              EMPLOYEE PORTAL
            </p>

            <h2>
              Welcome back
            </h2>

            <p>
              Sign in to access FinControl AI
              operations.
            </p>
          </div>


          {/* =================================================
              LOGIN FORM
          ================================================= */}

          <form
            className="login-form"
            onSubmit={handleLogin}
          >

            <label htmlFor="username">
              Username
            </label>

            <input
              id="username"
              type="text"
              value={username}
              onChange={(event) =>
                setUsername(
                  event.target.value,
                )
              }
              placeholder="Enter your username"
              autoComplete="username"
              disabled={loading}
            />


            <label htmlFor="password">
              Password
            </label>

            <div className="password-input-wrapper">

              <input
                id="password"
                type={
                  showPassword
                    ? "text"
                    : "password"
                }
                value={password}
                onChange={(event) =>
                  setPassword(
                    event.target.value,
                  )
                }
                placeholder="Enter your password"
                autoComplete="current-password"
                disabled={loading}
              />

              <button
                type="button"
                className="password-toggle"
                onClick={() =>
                  setShowPassword(
                    (current) =>
                      !current,
                  )
                }
                disabled={loading}
                aria-label={
                  showPassword
                    ? "Hide password"
                    : "Show password"
                }
              >
                {showPassword ? (
                  <EyeOff size={18} />
                ) : (
                  <Eye size={18} />
                )}
              </button>

            </div>


            {/* ERROR MESSAGE */}

            {error && (
              <div
                className="error-message"
                role="alert"
              >
                {error}
              </div>
            )}


            {/* SIGN IN BUTTON */}

            <button
              type="submit"
              className="login-button"
              disabled={loading}
            >
              {loading
                ? "Signing in..."
                : "Sign in"}
            </button>

          </form>


          {/* =================================================
              FOOTER
          ================================================= */}

          <div className="login-footer">
            <span>
              FinNova Capital
            </span>

            <span>
              FinControl AI
            </span>
          </div>

        </div>

      </section>
    </main>
  );
}

export default Login;