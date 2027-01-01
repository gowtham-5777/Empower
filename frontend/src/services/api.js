import axios from "axios";
export const api = axios.create({ baseURL: "/api", withCredentials: true });
export function errorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (detail?.message) return detail.message;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(". ");
  return typeof detail === "string"
    ? detail
    : "Unable to reach EMPOWER. Please try again.";
}
