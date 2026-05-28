// Thin client over the AfekaTA REST API.
// Base URL: VITE_API_BASE if set, else same-origin (dev uses the Vite proxy in vite.config.js).
const BASE = import.meta.env.VITE_API_BASE || "";

async function req(path, options = {}) {
  const res = await fetch(BASE + path, options);
  let body = null;
  const text = await res.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!res.ok) {
    const detail = body && body.detail ? body.detail : `שגיאה ${res.status}`;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return body;
}

const json = (path, method, payload) =>
  req(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

export const api = {
  // system
  health: () => req("/api/health"),
  shareConfig: () => req("/api/share/config"),

  // chat
  chat: (message, session_id) => json("/api/chat", "POST", { message, session_id }),

  // practice question search
  searchQuestions: (query) => json("/api/questions/search", "POST", { query }),
  questionHint: (question_id, question_text) =>
    json("/api/questions/hint", "POST", { question_id, question_text }),
  questionSolution: (question_id, question_text, topic, image_file) =>
    json("/api/questions/solution", "POST", {
      question_id,
      question_text,
      topic: topic || null,
      image_file: image_file || null,
    }),
  reindexTests: () => req("/api/admin/reindex-tests", { method: "POST" }),

  // lecturer
  getTopics: () => req("/api/lecturer/topics"),
  getPolicy: () => req("/api/lecturer/policy"),
  updatePolicy: (patch) => json("/api/lecturer/policy", "PUT", patch),
  listAssignments: () => req("/api/lecturer/assignments"),
  getAssignment: (id) => req(`/api/lecturer/assignments/${id}`),
  deleteAssignment: (id) => req(`/api/lecturer/assignments/${id}`, { method: "DELETE" }),
  addAssignmentText: (title, content) => {
    const body = new URLSearchParams({ title, content });
    return req("/api/lecturer/assignments", { method: "POST", body });
  },
  addAssignmentFile: (title, file) => {
    const body = new FormData();
    body.append("title", title);
    body.append("file", file);
    return req("/api/lecturer/assignments", { method: "POST", body });
  },

  // dashboard
  insights: () => req("/api/dashboard/insights"),
  studentProgress: (sessionId) => req(`/api/dashboard/student/${sessionId}`),
};

export { BASE };
