import {
  createContext,
  useCallback,
  useContext,
  useRef,
  useState,
  useEffect,
} from "react";
import { api, errorMessage } from "../services/api";
const ToastContext = createContext(null);
export const useToast = () => useContext(ToastContext);
const feedback = [
  [/\/apply$/, "Application submitted."],
  [/\/withdraw$/, "Application withdrawn."],
  [/\/sign$/, "Agreement signed."],
  [/\/verify-payment$/, "Payment verified."],
  [/\/messages$/, "Message sent."],
  [/^\/admin\//, "Admin decision saved."],
  [/\/publish$/, "Job published."],
];
export function ToastProvider({ children }) {
  const host = useRef();
  const [items, set] = useState([]);
  useEffect(() => {
    const el = host.current;
    if (items.length) el.showPopover?.();
    else el.hidePopover?.();
  }, [items]);
  const toast = useCallback((message, error = false) => {
    const id = crypto.randomUUID();
    set((old) => [...old.slice(-2), { id, message, error }]);
    setTimeout(() => set((old) => old.filter((i) => i.id !== id)), 3500);
  }, []);
  useEffect(() => {
    const id = api.interceptors.response.use(
      (response) => {
        const { method, url } = response.config;
        if (method !== "get") {
          const text =
            url === "/jobs"
              ? response.data.status === "OPEN"
                ? "Job published."
                : "Draft saved."
              : feedback.find(([match]) => match.test(url))?.[1];
          if (text) toast(text);
        }
        return response;
      },
      (error) => {
        if (
          error.config?.method !== "get" &&
          error.config?.url !== "/auth/logout"
        )
          toast(errorMessage(error), true);
        return Promise.reject(error);
      },
    );
    return () => api.interceptors.response.eject(id);
  }, [toast]);
  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div ref={host} popover="manual" className="toasts" aria-live="polite">
        {items.map((i) => (
          <div key={i.id} className={i.error ? "failure" : ""}>
            {i.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
