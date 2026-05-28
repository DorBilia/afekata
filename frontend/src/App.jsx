import { useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api.js";
import { Cap, Chat, Question, Sliders, Chart, Share } from "./components/Icons.jsx";
import ChatPage from "./pages/ChatPage.jsx";
import QuestionSearchPage from "./pages/QuestionSearchPage.jsx";
import LecturerPage from "./pages/LecturerPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import SharePage from "./pages/SharePage.jsx";

const TABS = [
  { to: "/chat", label: "צ'אט סטודנט", Icon: Chat },
  { to: "/questions", label: "שאלות מבחן", Icon: Question },
  { to: "/lecturer", label: "מרצה", Icon: Sliders },
  { to: "/dashboard", label: "דשבורד", Icon: Chart },
  { to: "/share", label: "שיתוף", Icon: Share },
];

export default function App() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(false);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealthError(true));
  }, []);

  let statusText = "מתחבר…";
  let ok = false;
  if (healthError) {
    statusText = "השרת לא זמין";
  } else if (health) {
    ok = health.index_ready;
    const testPart =
      health.test_index_ready && health.test_chunks
        ? ` · ${health.test_chunks.toLocaleString()} שאלות מבחן`
        : "";
    statusText = health.index_ready
      ? `${health.chunks.toLocaleString()} קטעי חומר${testPart}`
      : "האינדקס לא מוכן";
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">
            <Cap />
          </div>
          <div>
            <div className="name">AfekaTA</div>
            <div className="tag">עוזר הוראה · מבני נתונים</div>
          </div>
        </div>

        <nav className="nav">
          {TABS.map(({ to, label, Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => "nav-item" + (isActive ? " active" : "")}
            >
              <Icon />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="status-card">
            <span className={"dot" + (ok ? " ok" : "")} />
            {statusText}
          </div>
        </div>
      </aside>

      <main className="main">
        <Routes>
          <Route path="/" element={<Navigate to="/chat" replace />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/questions" element={<QuestionSearchPage />} />
          <Route path="/lecturer" element={<LecturerPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/share" element={<SharePage />} />
          <Route path="*" element={<Navigate to="/chat" replace />} />
        </Routes>
      </main>
    </div>
  );
}
