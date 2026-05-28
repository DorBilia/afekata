import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { getSessionId, setSessionId } from "../session.js";
import { Cap, Send, File } from "../components/Icons.jsx";

const EXAMPLES = [
  "מה ההבדל בין מחסנית לתור?",
  "מה הסיבוכיות של חיפוש בעץ חיפוש בינארי מאוזן?",
  "איך פותרים התנגשויות בטבלת גיבוב?",
  "הסבר על מיון מהיר (quicksort) והסיבוכיות שלו",
];

const WELCOME = {
  role: "bot",
  text: "שלום! אני AfekaTA 👋 שאל/י אותי כל דבר על חומר הקורס — כל תשובה תכלול הפניות מדויקות למקור.",
};

export default function ChatPage() {
  const [messages, setMessages] = useState([WELCOME]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [sid, setSid] = useState(getSessionId());
  const logRef = useRef(null);

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [messages]);

  async function send(text) {
    const q = (text ?? input).trim();
    if (!q || sending) return;
    setInput("");
    setSending(true);
    setMessages((m) => [...m, { role: "user", text: q }, { role: "bot", pending: true }]);

    try {
      const r = await api.chat(q, sid);
      if (r.session_id && r.session_id !== sid) {
        setSid(r.session_id);
        setSessionId(r.session_id);
      }
      setMessages((m) => {
        const next = m.slice(0, -1);
        next.push({
          role: "bot",
          text: r.answer,
          topic: r.topic,
          difficulty: r.difficulty,
          outOfScope: r.out_of_scope,
          references: r.references || [],
        });
        return next;
      });
    } catch (e) {
      setMessages((m) => {
        const next = m.slice(0, -1);
        next.push({ role: "bot", text: "שגיאה: " + e.message, error: true });
        return next;
      });
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>צ'אט סטודנט</h2>
        <p>שאל/י על חומר הקורס — התשובות מבוססות על חומרי הקורס עם הפניות מדויקות.</p>
      </div>

      <div className="chat">
        <div className="chatlog" ref={logRef}>
          {messages.map((m, i) => (
            <div key={i} className={"turn " + m.role}>
              <div className={"avatar " + m.role}>
                {m.role === "bot" ? <Cap /> : "את"}
              </div>
              <div>
                <div
                  className={
                    "bubble" +
                    (m.outOfScope ? " scope" : "") +
                    (m.error ? " err" : "")
                  }
                >
                  {m.pending ? (
                    <div className="typing">
                      <span />
                      <span />
                      <span />
                    </div>
                  ) : (
                    m.text
                  )}
                </div>

                {m.role === "bot" && !m.pending && (m.topic || m.difficulty || m.outOfScope) && (
                  <div className="meta">
                    {m.topic && <span className="chip t">📚 {m.topic}</span>}
                    {m.difficulty != null && (
                      <span className="chip d">קושי {m.difficulty}/5</span>
                    )}
                    {m.outOfScope && <span className="chip s">מעבר לחומר שנלמד</span>}
                  </div>
                )}

                {m.references && m.references.length > 0 && (
                  <div className="refs">
                    <div className="refs-title">מקורות</div>
                    {m.references.map((ref) => (
                      <div className="ref" key={ref.n}>
                        <File />
                        <span className="ref-file">{ref.source_file}</span>
                        <span className="ref-meta">
                          · עמ' {ref.page} · {ref.topic}
                        </span>
                        <span className="ref-score">{Math.round(ref.score * 100)}%</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="composer-wrap">
          <div className="composer">
            <input
              type="text"
              value={input}
              placeholder="שאל/י שאלה על החומר…"
              autoComplete="off"
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && send()}
            />
            <button className="btn" onClick={() => send()} disabled={sending}>
              <Send />
              שלח
            </button>
          </div>

          <div className="examples">
            {EXAMPLES.map((ex) => (
              <span key={ex} onClick={() => send(ex)}>
                {ex}
              </span>
            ))}
          </div>

          {sid && (
            <div className="sid-note">
              מזהה שיחה: <code>{sid}</code>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
