import { api } from "./api";
export const apply = (id, cover_note) =>
  api.post("/jobs/" + id + "/apply", { cover_note });
export const mine = async () => (await api.get("/applications/my")).data;
export const withdraw = (id) => api.post("/applications/" + id + "/withdraw");
export const decide = (id, status) =>
  api.patch("/applications/" + id, { status });
export const bulk = (id, application_ids, action) =>
  api.post("/jobs/" + id + "/applications/bulk-action", {
    application_ids,
    action,
  });
