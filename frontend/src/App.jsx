import { Navigate, Route, Routes } from "react-router-dom";
import { useState } from "react";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";

function useToken() {
  const [token, setTokenState] = useState(() => localStorage.getItem("token"));

  const setToken = (value) => {
    if (value) {
      localStorage.setItem("token", value);
    } else {
      localStorage.removeItem("token");
    }
    setTokenState(value);
  };

  return [token, setToken];
}

export default function App() {
  const [token, setToken] = useToken();

  return (
    <Routes>
      <Route
        path="/login"
        element={token ? <Navigate to="/" replace /> : <Login onLogin={setToken} />}
      />
      <Route
        path="/"
        element={token ? <Dashboard token={token} onLogout={() => setToken(null)} /> : <Navigate to="/login" replace />}
      />
    </Routes>
  );
}
