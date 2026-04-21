import { useNavigate } from "react-router-dom";
import { setAuthenticated } from "./ProtectedRoute";

export default function Navbar() {
  const navigate = useNavigate();

  function handleLogout() {
    setAuthenticated(false);
    navigate("/", { replace: true });
  }

  return (
    <header className="topbar">
      <h1 className="topbar-title">Stock Market Prediction</h1>
      <button type="button" className="btn btn-ghost" onClick={handleLogout}>
        Log out
      </button>
    </header>
  );
}
