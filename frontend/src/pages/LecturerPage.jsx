import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Sliders, Plus, Trash, Check, Upload, File } from "../components/Icons.jsx";

const SOURCES = [
  { value: "material", label: "חומרי הקורס (מצגות)" },
  { value: "book", label: "ספר הקורס" },
  { value: "recording", label: "הקלטות" },
];

export default function LecturerPage() {
  const [topics, setTopics] = useState([]);
  const [policy, setPolicy] = useState(null);
  const [polSaved, setPolSaved] = useState("");
  const [polError, setPolError] = useState("");

  const [assignments, setAssignments] = useState([]);
  const [aTitle, setATitle] = useState("");
  const [aContent, setAContent] = useState("");
  const [aFile, setAFile] = useState(null);
  const [aMsg, setAMsg] = useState("");
  const [aError, setAError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.getTopics().then((t) => setTopics(t.topics || []));
    api.getPolicy().then(setPolicy);
    refreshAssignments();
  }, []);

  function refreshAssignments() {
    api.listAssignments().then(setAssignments);
  }

  function toggleTopic(topic) {
    setPolicy((p) => {
      const set = new Set(p.allowed_topics);
      set.has(topic) ? set.delete(topic) : set.add(topic);
      return { ...p, allowed_topics: [...set] };
    });
  }

  async function savePolicy() {
    setPolError("");
    try {
      const updated = await api.updatePolicy({
        allow_final_answers: policy.allow_final_answers,
        source_preference: policy.source_preference,
        allowed_topics: policy.allowed_topics,
        custom_instructions: policy.custom_instructions || "",
      });
      setPolicy(updated);
      setPolSaved("נשמר");
      setTimeout(() => setPolSaved(""), 2000);
    } catch (e) {
      setPolError(e.message);
    }
  }

  async function addAssignment() {
    setAError("");
    if (!aTitle.trim()) return setAError("יש להזין כותרת");
    if (!aContent.trim() && !aFile) return setAError("יש להזין תוכן טקסט או לבחור קובץ");
    setBusy(true);
    try {
      if (aFile) await api.addAssignmentFile(aTitle.trim(), aFile);
      else await api.addAssignmentText(aTitle.trim(), aContent.trim());
      setATitle("");
      setAContent("");
      setAFile(null);
      setAMsg("נוסף");
      setTimeout(() => setAMsg(""), 2000);
      refreshAssignments();
    } catch (e) {
      setAError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function removeAssignment(id) {
    if (!confirm("למחוק את המטלה?")) return;
    await api.deleteAssignment(id);
    refreshAssignments();
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>פאנל מרצה</h2>
        <p>הגדר/י את חוקי הבוט והעלה/י מטלות שהבוט יתבסס עליהן.</p>
      </div>

      {!policy ? (
        <div className="loader">
          <span className="spinner" />
          טוען…
        </div>
      ) : (
        <div className="grid2">
          {/* policy */}
          <div className="card">
            <h3>
              <Sliders />
              חוקי המרצה
            </h3>

            <div className="switch">
              <label htmlFor="allowFinal">לאפשר מתן תשובות סופיות למטלות</label>
              <input
                className="toggle"
                type="checkbox"
                id="allowFinal"
                checked={policy.allow_final_answers}
                onChange={(e) => setPolicy({ ...policy, allow_final_answers: e.target.checked })}
              />
            </div>

            <label>מקור התבססות</label>
            <select
              value={policy.source_preference}
              onChange={(e) => setPolicy({ ...policy, source_preference: e.target.value })}
            >
              {SOURCES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>

            <label>היקף החומר שנלמד (סמן/י נושאים מותרים — ריק = הכל)</label>
            <div className="topics">
              {topics.length === 0 && <div className="faint" style={{ padding: 8 }}>אין נושאים זמינים</div>}
              {topics.map((tp) => (
                <label className="topic-row" key={tp}>
                  <input
                    type="checkbox"
                    checked={policy.allowed_topics.includes(tp)}
                    onChange={() => toggleTopic(tp)}
                  />
                  {tp}
                </label>
              ))}
            </div>

            <label>הנחיות חופשיות לבוט</label>
            <textarea
              value={policy.custom_instructions || ""}
              placeholder="למשל: עודד חשיבה על סיבוכיות זמן ומקום."
              onChange={(e) => setPolicy({ ...policy, custom_instructions: e.target.value })}
            />

            <div className="row" style={{ marginTop: 18 }}>
              <button className="btn" onClick={savePolicy}>
                <Check />
                שמור חוקים
              </button>
              {polSaved && (
                <span className="saved">
                  <Check style={{ width: 15, height: 15, verticalAlign: "-2px" }} /> {polSaved}
                </span>
              )}
              {polError && <span className="error">{polError}</span>}
            </div>
          </div>

          {/* assignments */}
          <div className="card">
            <h3>
              <Upload />
              העלאת מטלה
            </h3>

            <label>כותרת</label>
            <input
              type="text"
              value={aTitle}
              placeholder="מטלה 3 — עצים"
              onChange={(e) => setATitle(e.target.value)}
            />

            <label>תוכן המטלה (טקסט)</label>
            <textarea
              value={aContent}
              placeholder="שאלה 1: ..."
              disabled={!!aFile}
              onChange={(e) => setAContent(e.target.value)}
            />

            <label>או העלאת קובץ (PDF / DOCX / PPTX)</label>
            <input
              type="file"
              accept=".pdf,.docx,.pptx"
              onChange={(e) => setAFile(e.target.files[0] || null)}
            />
            {aFile && (
              <div className="row" style={{ marginTop: 8 }}>
                <span className="muted">נבחר: {aFile.name}</span>
                <button className="btn ghost sm" onClick={() => setAFile(null)}>
                  נקה
                </button>
              </div>
            )}

            <div className="row" style={{ marginTop: 18 }}>
              <button className="btn" onClick={addAssignment} disabled={busy}>
                {busy ? <span className="spinner" /> : <Plus />}
                {busy ? "מעלה…" : "הוסף מטלה"}
              </button>
              {aMsg && (
                <span className="saved">
                  <Check style={{ width: 15, height: 15, verticalAlign: "-2px" }} /> {aMsg}
                </span>
              )}
              {aError && <span className="error">{aError}</span>}
            </div>

            <h3 style={{ marginTop: 26 }}>
              <File />
              מטלות קיימות
            </h3>
            {assignments.length === 0 ? (
              <div className="empty">אין מטלות עדיין</div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>כותרת</th>
                    <th>קובץ</th>
                    <th>תווים</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {assignments.map((a) => (
                    <tr key={a.id}>
                      <td>{a.title}</td>
                      <td className="muted">{a.filename || "טקסט"}</td>
                      <td className="muted">{a.content_len}</td>
                      <td style={{ textAlign: "left" }}>
                        <button className="btn danger" onClick={() => removeAssignment(a.id)}>
                          <Trash style={{ width: 15, height: 15 }} />
                          מחק
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
