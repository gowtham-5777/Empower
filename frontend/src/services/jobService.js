import { api } from "./api";
export const jobs = async (path = "", params) =>
  (await api.get("/jobs" + path, { params })).data;
export const saveJob = (id, data) =>
  id ? api.patch("/jobs/" + id, data) : api.post("/jobs", data);
export const transition = (id, action) =>
  api.post("/jobs/" + id + "/" + action);
