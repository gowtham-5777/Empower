import { useToast } from "./ToastContext";
import { useState, createContext, useContext } from "react";
import { useQueryClient, useQuery } from "@tanstack/react-query";
import { useNavigate, Navigate } from "react-router-dom";
import { logoutSession, me } from "../services/authService";
import { errorMessage } from "../services/api";
const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);
export const workspacePath = (user, mode) =>
  user?.[mode + "_profile"]?.onboarding_completed
    ? "/" + mode + "/dashboard"
    : "/onboarding/" + mode;

export function AuthProvider({ children }) {
  const client = useQueryClient(),
    navigate = useNavigate(),
    toast = useToast();
  const [busy, setBusy] = useState(false);
  async function logout() {
    if (busy) return;
    setBusy(true);
    const request = logoutSession();
    client.clear();
    client.setQueryData(["me"], null);
    navigate("/login", { replace: true });
    try {
      await request;
      toast("Signed out safely.");
    } catch (e) {
      if (e.response?.status === 401) toast("Signed out safely.");
      else
        toast(
          "Could not end the server session. Reconnect and sign out again.",
          true,
        );
    } finally {
      setBusy(false);
    }
  }
  const query = useQuery({
    queryKey: ["me"],
    enabled: !busy,
    queryFn: async () => {
      try {
        return (await me()).data;
      } catch (error) {
        if (error.response?.status === 401) return null;
        throw error;
      }
    },
  });
  return (
    <AuthContext.Provider
      value={{
        user: busy ? null : query.data,
        logout,
        signingOut: busy,
        loading: query.isPending,
        error: query.error,
        retry: query.refetch,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function Protected({ children }) {
  const { user, loading, error, retry } = useAuth();
  if (loading)
    return (
      <div className="page-message" role="status">
        Opening your workspace…
      </div>
    );
  if (error)
    return (
      <div className="page-message">
        <p>{errorMessage(error)}</p>
        <button onClick={() => retry()}>Try again</button>
      </div>
    );
  return user ? children : <Navigate to="/login" replace />;
}
