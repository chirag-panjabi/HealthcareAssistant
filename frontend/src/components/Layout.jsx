import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const TABS = [
  { to: "/documents", label: "Documents", num: "01" },
  { to: "/understand", label: "Health Assistant", num: "02" },
  { to: "/profile", label: "Profile", num: "03" },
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
                className={`tab-link${isActive ? " active" : ""}`}
              >
                <span className="tab-num">{tab.num}</span>
                {tab.label}
              </NavLink>
            );
          })}
        </nav>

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
