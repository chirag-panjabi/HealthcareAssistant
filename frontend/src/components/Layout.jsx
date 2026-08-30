import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const TABS = [
  { to: "/documents", label: "Documents", num: "01" },
  { to: "/understand", label: "Health Assistant", num: "02" },
  { to: "/reminders", label: "Reminders", num: "03" },
  { to: "/emergency", label: "Emergency", num: "04", isEmergency: true },
  { to: "/education", label: "Health Education", num: "05" },
  { to: "/profile", label: "Profile", num: "06" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">H</div>
          <div className="brand-name">Chart</div>
        </div>

        <nav className="tab-nav">
          {TABS.map((tab) => {
            const isActive = location.pathname.startsWith(tab.to);
            return (
              <NavLink
                key={tab.to}
                to={tab.to}
                className={`tab-link${isActive ? " active" : ""}${tab.isEmergency ? " emergency-tab" : ""}`}
              >
                <span className="tab-num">{tab.num}</span>
                {tab.label}
                {tab.isEmergency && <span className="emergency-badge-dot">108</span>}
              </NavLink>
            );
          })}
        </nav>

        <div className="sidebar-sos-box">
          <NavLink to="/emergency" className="sos-quick-dial-btn">
            <span className="sos-pulse-ring"></span>
            <span className="sos-icon">🚨</span>
            <div className="sos-text-content">
              <strong>Emergency 108</strong>
              <small>Hotlines & Nearest PHC</small>
            </div>
          </NavLink>
        </div>

        <div className="sidebar-foot">
          <div className="user-chip">
            {user ? `${user.first_name || user.username}` : "..."}
          </div>
          <button className="link-button" onClick={logout}>
            Log out
          </button>
        </div>
      </aside>

      <main className="main-area">
        <Outlet />
      </main>
    </div>
  );
}
