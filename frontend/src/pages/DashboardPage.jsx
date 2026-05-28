import { useEffect, useState } from "react";
import { api } from "../api.js";
import { getSessionId } from "../session.js";
import { Chart, Refresh, Search, Users, Question, Gauge } from "../components/Icons.jsx";

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const [sessionId, setLookupId] = useState(getSessionId() || "");
  const [student, setStudent] = useState(null);
  const [studentError, setStudentError] = useState("");

  useEffect(() => {
    load();
  }, []);

  function load() {
    setError("");
    api.insights().then(setData).catch((e) => setError(e.message));
  }

  async function lookupStudent() {
    setStudentError("");
    setStudent(null);
    if (!sessionId.trim()) return;
    try {
      setStudent(await api.studentProgress(sessionId.trim()));
    } catch (e) {
      setStudentError(e.message);
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>דשבורד קושי</h2>
        <p>תובנות על הנושאים שבהם הסטודנטים מתקשים, ומעקב אישי לפי שיחה.</p>
      </div>

      {error ? (
        <div className="error">שגיאה: {error}</div>
      ) : !data ? (
        <div className="loader">
          <span className="spinner" />
          טוען…
        </div>
      ) : (
        <DashboardBody
          data={data}
          reload={load}
          sessionId={sessionId}
          setLookupId={setLookupId}
          lookupStudent={lookupStudent}
          student={student}
          studentError={studentError}
        />
      )}
    </div>
  );
}

function DashboardBody({ data, reload, sessionId, setLookupId, lookupStudent, student, studentError }) {
  const maxQ = Math.max(1, ...data.by_topic.map((r) => r.questions));

  const KPI = ({ icon, n, l }) => (
    <div className="kpi">
      <div className="kpi-icon">{icon}</div>
      <div className="n">{n}</div>
      <div className="l">{l}</div>
    </div>
  );

  return (
    <>
      <div className="kpis">
        <KPI icon={<Users />} n={data.overview.sessions || 0} l="שיחות" />
        <KPI icon={<Question />} n={data.overview.questions || 0} l="שאלות" />
        <KPI icon={<Gauge />} n={data.overview.avg_difficulty ?? "—"} l="קושי ממוצע" />
      </div>

      <div className="stack">
        <div className="card">
          <div className="row" style={{ marginBottom: 4 }}>
            <h3 style={{ margin: 0 }}>
              <Chart />
              קושי לפי נושא
            </h3>
            <div className="spacer" />
            <button className="btn ghost sm" onClick={reload}>
              <Refresh />
              רענן
            </button>
          </div>
          <table style={{ marginTop: 14 }}>
            <thead>
              <tr>
                <th>נושא</th>
                <th>שאלות</th>
                <th>קושי ממוצע</th>
                <th>קשות</th>
                <th style={{ width: "28%" }}></th>
              </tr>
            </thead>
            <tbody>
              {data.by_topic.length === 0 ? (
                <tr>
                  <td colSpan={5} className="empty">
                    אין נתונים עדיין — שאל/י כמה שאלות בצ'אט
                  </td>
                </tr>
              ) : (
                data.by_topic.map((r) => (
                  <tr key={r.topic}>
                    <td>{r.topic}</td>
                    <td>{r.questions}</td>
                    <td>{r.avg_difficulty}</td>
                    <td>{r.hard_count}</td>
                    <td>
                      <div className="barwrap">
                        <div className="bar" style={{ width: Math.round((r.questions / maxQ) * 100) + "%" }} />
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3>
            <Question />
            שאלות קשות אחרונות
          </h3>
          {data.recent_hard_questions.length === 0 ? (
            <div className="empty">אין שאלות קשות שתועדו</div>
          ) : (
            data.recent_hard_questions.map((h, i) => (
              <div className="hardq" key={i}>
                <span className="chip t">{h.topic || "?"}</span>
                <span>{h.question}</span>
                <span className="chip d" style={{ marginInlineStart: "auto" }}>
                  קושי {h.difficulty}
                </span>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <h3>
            <Search />
            מעקב אישי לסטודנט
          </h3>
          <div className="row">
            <input
              type="text"
              value={sessionId}
              placeholder="מזהה שיחה (session id)"
              onChange={(e) => setLookupId(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && lookupStudent()}
            />
            <button className="btn" onClick={lookupStudent}>
              <Search />
              הצג
            </button>
          </div>
          {studentError && <div className="error" style={{ marginTop: 10 }}>{studentError}</div>}
          {student && (
            <div style={{ marginTop: 16 }}>
              <div className="muted">
                סה"כ שאלות: <b style={{ color: "var(--txt)" }}>{student.total_questions}</b> · נושאים מאתגרים:{" "}
                {student.struggling_topics.length ? student.struggling_topics.join(", ") : "—"}
              </div>
              {student.by_topic.length > 0 && (
                <table style={{ marginTop: 12 }}>
                  <thead>
                    <tr>
                      <th>נושא</th>
                      <th>שאלות</th>
                      <th>קושי ממוצע</th>
                    </tr>
                  </thead>
                  <tbody>
                    {student.by_topic.map((r) => (
                      <tr key={r.topic}>
                        <td>{r.topic}</td>
                        <td>{r.questions}</td>
                        <td>{r.avg_difficulty}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
