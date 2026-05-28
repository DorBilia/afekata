import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Share, Copy, Check, Book } from "../components/Icons.jsx";

export default function SharePage() {
  const [config, setConfig] = useState(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const shareLink = window.location.origin + "/chat";

  useEffect(() => {
    api.shareConfig().then(setConfig).catch((e) => setError(e.message));
  }, []);

  function copy() {
    navigator.clipboard.writeText(shareLink).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  return (
    <div className="page">
      <div className="page-head">
        <h2>שיתוף הבוט</h2>
        <p>שתף/י את הבוט עם הסטודנטים בקישור אחד.</p>
      </div>

      {error ? (
        <div className="error">שגיאה: {error}</div>
      ) : !config ? (
        <div className="loader">
          <span className="spinner" />
          טוען…
        </div>
      ) : (
        <div className="grid2">
          <div className="card">
            <h3>
              <Share />
              שיתוף עם סטודנטים
            </h3>
            <p className="muted" style={{ lineHeight: 1.7 }}>
              שלח/י לסטודנטים את הקישור לצ'אט. כל סטודנט מקבל מזהה שיחה משלו, וכל
              התשובות כוללות הפניות מדויקות לחומר.
            </p>
            <label>קישור לשיתוף</label>
            <div className="codebox">{shareLink}</div>
            <div className="row" style={{ marginTop: 14 }}>
              <button className="btn" onClick={copy}>
                {copied ? <Check /> : <Copy />}
                {copied ? "הועתק" : "העתק קישור"}
              </button>
            </div>
          </div>

          <div className="card">
            <h3>
              <Book />
              תצוגה מקדימה
            </h3>
            <div className="kv">
              <div className="k">שם</div>
              <div className="v">{config.name}</div>
            </div>
            <div className="kv">
              <div className="k">קורס</div>
              <div className="v">{config.course}</div>
            </div>
            <div className="kv">
              <div className="k">הודעת פתיחה</div>
              <div className="v" style={{ lineHeight: 1.6 }}>{config.welcome}</div>
            </div>
            <div className="kv">
              <div className="k">נושאים זמינים ({config.topics?.length || 0})</div>
              <div className="examples" style={{ marginTop: 8 }}>
                {(config.topics || []).map((t) => (
                  <span key={t} style={{ cursor: "default" }}>
                    {t}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
