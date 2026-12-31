import { api } from "./api";
export const alerts = () => api.get("/notifications").then((r) => r.data);
export const read = (id) =>
  id
    ? api.patch("/notifications/" + id + "/read")
    : api.post("/notifications/read-all");
