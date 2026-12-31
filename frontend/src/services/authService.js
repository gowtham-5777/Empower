import { api } from "./api";
export const authenticate = (register, data) =>
  api.post(register ? "/auth/register" : "/auth/login", data);
export const me = () => api.get("/auth/session");
export const logoutSession = () => api.post("/auth/logout");
export const onboard = (mode, data) => api.post("/profiles/" + mode, data);
