/**
 * Global state: the logged-in customer (persisted to localStorage so the
 * session survives reloads), last search results, tags given this session,
 * and the "who inspired this look" handle captured during a Shop Anything
 * flow.
 *
 * The customer's phone number is real (verified via OTP at login), which is
 * what makes the self-tag anti-gaming check meaningful — a buyer can't credit
 * their own creator account.
 */
import { createContext, useContext, useState, useCallback, useEffect } from "react";

const UserContext = createContext(null);
const STORAGE_KEY = "sa_user";

function loadStoredUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function UserProvider({ children }) {
  const [user, setUser] = useState(loadStoredUser); // { id, name, phone } | null
  const [searchResults, setSearchResults] = useState([]);
  const [detections, setDetections] = useState([]);
  const [tagsGiven, setTagsGiven] = useState(0);
  const [inspirationHandle, setInspirationHandle] = useState(null);

  useEffect(() => {
    if (user) localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
    else localStorage.removeItem(STORAGE_KEY);
  }, [user]);

  // Login gate guarantees `user` is set before the app renders, so this just
  // returns the current user (kept for the pages that await it).
  const ensureUser = useCallback(async () => user, [user]);

  const logout = useCallback(() => setUser(null), []);

  const value = {
    user,
    setUser,
    logout,
    ensureUser,
    searchResults,
    setSearchResults,
    detections,
    setDetections,
    tagsGiven,
    incrementTagsGiven: () => setTagsGiven((n) => n + 1),
    inspirationHandle,
    setInspirationHandle,
  };

  return <UserContext.Provider value={value}>{children}</UserContext.Provider>;
}

export function useUserStore() {
  const ctx = useContext(UserContext);
  if (!ctx) throw new Error("useUserStore must be used inside UserProvider");
  return ctx;
}
