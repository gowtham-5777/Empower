import { api } from "./api";
export const readAdmin = async (path, params) =>
  (await api.get("/admin/" + path, { params })).data;
export const decide = ({ path, body }) =>
  api.request({
    method: /^(users|jobs)\//.test(path) ? "patch" : "post",
    url: "/admin/" + path,
    data: body,
  });
export const respond = (id, body) =>
  api.post("/disputes/" + id + "/respond", body);
