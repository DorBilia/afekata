// Persists the student's chat session id so difficulty tracking is continuous across reloads.
const KEY = "afekata_session_id";

export const getSessionId = () => localStorage.getItem(KEY) || null;
export const setSessionId = (id) => {
  if (id) localStorage.setItem(KEY, id);
};
export const clearSession = () => localStorage.removeItem(KEY);
