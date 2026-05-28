import { useEffect, useState } from "react";
import { api, BASE } from "../api.js";
import { File, Question, Refresh, Search } from "../components/Icons.jsx";

const EXAMPLES = [
  "עץ בינארי",
  "טבלת גיבוב",
  "BFS",
  "מיון במקום",
  "עץ AVL",
];

export default function QuestionSearchPage() {
  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [indexReady, setIndexReady] = useState(null);
  const [hint, setHint] = useState(null);
  const [hintLoading, setHintLoading] = useState(false);
  const [solution, setSolution] = useState(null);
  const [solutionLoading, setSolutionLoading] = useState(false);
  const [reindexing, setReindexing] = useState(false);

  async function refreshHealth() {
    const h = await api.health();
    setIndexReady(h.test_index_ready);
    return h;
  }

  useEffect(() => {
    refreshHealth().catch(() => setIndexReady(false));
  }, []);

  async function rebuildIndex() {
    setReindexing(true);
    setError(null);
    try {
      await api.reindexTests();
      await refreshHealth();
    } catch (e) {
      setError(e.message);
    } finally {
      setReindexing(false);
    }
  }

  async function search(text) {
    const q = (text ?? query).trim();
    if (!q || searching) return;
    setQuery(q);
    setSearching(true);
    setError(null);
    setResult(null);
    setHint(null);
    setSolution(null);

    try {
      const r = await api.searchQuestions(q);
      setResult(r);
    } catch (e) {
      setError(e.message);
    } finally {
      setSearching(false);
    }
  }

  async function loadHint() {
    if (!result?.found || !result.question_id || hintLoading) return;
    setHintLoading(true);
    try {
      const r = await api.questionHint(result.question_id, result.question_text);
      setHint(r.hint);
    } catch (e) {
      setHint("שגיאה בטעינת הרמז: " + e.message);
    } finally {
      setHintLoading(false);
    }
  }

  async function loadSolution() {
    if (!result?.found || !result.question_id || solutionLoading) return;
    setSolutionLoading(true);
    try {
      const r = await api.questionSolution(
        result.question_id,
        result.question_text,
        result.topic,
        result.image_file
      );
      if (r.found) {
        setSolution(r);
      } else {
        setSolution({ error: r.message || "לא נמצא פתרון רשמי." });
      }
    } catch (e) {
      setSolution({ error: e.message });
    } finally {
      setSolutionLoading(false);
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>חיפוש שאלות מבחן</h2>
        <p>
          חפשו לפי נושא — התוצאה תוצג כתמונת שאלה (אם הועלו תמונות לתיקיית questions).
          רמז או פתרון רשמי בלחיצת כפתור.
        </p>
      </div>

      {indexReady === false && (
        <div className="card" style={{ marginBottom: 16 }}>
          <p style={{ margin: "0 0 12px", color: "var(--warn)" }}>
            אינדקס שאלות המבחן עדיין לא מוכן. לאחר הוספת קבצים יש לבנות אינדקס (פעם אחת לכל
            שינוי).
          </p>
          <p style={{ margin: "0 0 12px", color: "var(--txt-dim)", fontSize: "0.92rem" }}>
            שאלות כתמונה: <code>2025א/questions/18.png</code> (+ אופציונלי{" "}
            <code>18.txt</code> למילות חיפוש).
            <br />
            פתרונות: <code>_solutions/&lt;מבחן&gt;/</code>
          </p>
          <button
            type="button"
            className="btn sm"
            onClick={rebuildIndex}
            disabled={reindexing}
          >
            <Refresh />
            {reindexing ? "בונה אינדקס…" : "בנה אינדקס מבחנים"}
          </button>
        </div>
      )}

      <div className="chat question-search-chat">
        <div className="composer-wrap question-search-composer">
          <div className="composer">
            <input
              type="text"
              value={query}
              placeholder="חפשו נושא… (עברית או אנגלית)"
              autoComplete="off"
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && search()}
            />
            <button className="btn" onClick={() => search()} disabled={searching}>
              <Search />
              חפש
            </button>
          </div>

          <div className="examples">
            {EXAMPLES.map((ex) => (
              <span key={ex} onClick={() => search(ex)}>
                {ex}
              </span>
            ))}
          </div>
        </div>

        <div className="question-search-body">
        {searching && (
          <div className="card">
            <div className="typing">
              <span />
              <span />
              <span />
            </div>
          </div>
        )}

        {error && (
          <div className="card">
            <p className="err-text" style={{ margin: 0 }}>
              {error}
            </p>
          </div>
        )}

        {result && !searching && (
          <div className="card">
            {result.found ? (
              <>
                <h3>
                  <Question /> שאלת תרגול
                </h3>
                {result.image_url && (
                  <div className="question-image-wrap">
                    <img
                      src={BASE + result.image_url}
                      alt={result.question_title || "שאלת מבחן"}
                    />
                  </div>
                )}

                {result.display_mode === "text" && result.is_multiple_choice && (
                  <span className="chip t" style={{ marginBottom: 8, display: "inline-block" }}>
                    שאלת אמריקאית
                  </span>
                )}

                {result.display_mode === "text" && result.question_text && (
                  <div
                    className="bubble"
                    style={{ marginBottom: 12, whiteSpace: "pre-wrap" }}
                  >
                    {result.question_text}
                  </div>
                )}

                {result.display_mode === "image" && result.question_title && (
                  <p style={{ margin: "0 0 12px", color: "var(--txt-dim)", fontSize: "0.92rem" }}>
                    {result.question_title}
                  </p>
                )}

                <div className="refs" style={{ marginBottom: 12 }}>
                  <div className="ref">
                    <File />
                    <span className="ref-file">{result.source_file}</span>
                    <span className="ref-meta">
                      {result.display_mode === "image" ? "תמונת שאלה · " : ""}
                      {result.page != null && <>עמ&apos; {result.page} · </>}
                      {result.topic}
                    </span>
                    {result.score != null && (
                      <span className="ref-score">
                        {Math.round(result.score * 100)}%
                      </span>
                    )}
                  </div>
                </div>

                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button
                    className="btn ghost sm"
                    type="button"
                    onClick={loadHint}
                    disabled={hintLoading}
                  >
                    {hintLoading ? "טוען רמז…" : "רמז"}
                  </button>
                  <button
                    className="btn ghost sm"
                    type="button"
                    onClick={loadSolution}
                    disabled={solutionLoading}
                  >
                    {solutionLoading ? "טוען פתרון…" : "פתרון"}
                  </button>
                </div>

                {hint && (
                  <div
                    className="bubble scope"
                    style={{ marginTop: 12, fontSize: "0.95rem", whiteSpace: "pre-wrap" }}
                  >
                    <strong>רמז: </strong>
                    {hint}
                  </div>
                )}

                {solution && (
                  <div
                    className="bubble"
                    style={{
                      marginTop: 12,
                      fontSize: "0.95rem",
                      whiteSpace: "pre-wrap",
                      borderColor: "var(--success)",
                    }}
                  >
                    {solution.error ? (
                      <span style={{ color: "var(--warn)" }}>{solution.error}</span>
                    ) : (
                      <>
                        <strong>פתרון רשמי: </strong>
                        {solution.solution_text}
                        {solution.source_file && (
                          <div
                            className="refs"
                            style={{ marginTop: 10, marginBottom: 0 }}
                          >
                            <div className="ref">
                              <File />
                              <span className="ref-file">{solution.source_file}</span>
                              {solution.page != null && (
                                <span className="ref-meta">
                                  · עמ&apos; {solution.page}
                                </span>
                              )}
                            </div>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                )}
              </>
            ) : (
              <p style={{ margin: 0 }}>{result.message || "לא נמצאה שאלה מתאימה."}</p>
            )}
          </div>
        )}

        {!result && !searching && !error && (
          <div className="card" style={{ opacity: 0.85 }}>
            <p style={{ margin: 0, color: "var(--txt-dim)" }}>
              הזינו מילת מפתח או בחרו דוגמה למעלה כדי למצוא שאלת מבחן לתרגול.
            </p>
          </div>
        )}
        </div>
      </div>
    </div>
  );
}
