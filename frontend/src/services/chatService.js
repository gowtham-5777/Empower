import { api } from "./api";
const path = (id) => "/conversations/" + id + "/messages";
export const openChat = ({ job_id, worker_id }) =>
  api.post("/conversations", { job_id, worker_id }).then((r) => r.data.id);
export const threads = (role) =>
  api.get("/conversations", { params: { role } }).then((r) => r.data);
export const messages = (id, offset) =>
  api.get(path(id), { params: { offset } }).then((r) => r.data);
export const send = (id, body) => api.post(path(id), { body });
