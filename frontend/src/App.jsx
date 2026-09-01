import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import Audit from "./pages/Audit";
import Dashboard from "./pages/Dashboard";
import Employees from "./pages/Employees";
import Exceptions from "./pages/Exceptions";
import Login from "./pages/Login";
import Reconciliation from "./pages/Reconciliation";
import FinControlCinematic from "./components/FinControlCinematic";

function ProtectedRoute({ children }) {
  const token = localStorage.getItem(
    "fincontrol_access_token",
  );

  if (!token) {
    return (
      <Navigate
        to="/login"
        replace
      />
    );
  }

  return children;
}

function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* =========================================
            PUBLIC
        ========================================= */}

        <Route
          path="/"
          element={<FinControlCinematic />}
        />

        <Route
          path="/login"
          element={<Login />}
        />

        {/* =========================================
            PROTECTED EMPLOYEE APPLICATION
        ========================================= */}

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          }
        />

        <Route
          path="/reconciliation"
          element={
            <ProtectedRoute>
              <Reconciliation />
            </ProtectedRoute>
          }
        />

        <Route
          path="/exceptions"
          element={
            <ProtectedRoute>
              <Exceptions />
            </ProtectedRoute>
          }
        />

        <Route
          path="/audit"
          element={
            <ProtectedRoute>
              <Audit />
            </ProtectedRoute>
          }
        />

        <Route
          path="/employees"
          element={
            <ProtectedRoute>
              <Employees />
            </ProtectedRoute>
          }
        />

        {/* =========================================
            UNKNOWN ROUTES
        ========================================= */}

        <Route
          path="*"
          element={
            <Navigate
              to="/login"
              replace
            />
          }
        />

      </Routes>
    </BrowserRouter>
  );
}

export default App;