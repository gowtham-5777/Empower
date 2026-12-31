import { api } from "./api";
export const agreements = (role) =>
  api.get("/engagements/my", { params: { role } }).then((r) => r.data);
export const milestone = (id, action, data) =>
  api.post("/engagements/" + id + "/" + action, data);
