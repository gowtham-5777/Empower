import { api } from "./api";
export const review = (id, data) =>
  api.post("/engagements/" + id + "/reviews", data);
export const ratings = (id, role) =>
  api
    .get("/users/" + id + "/reviews", { params: { role } })
    .then((r) => r.data);
