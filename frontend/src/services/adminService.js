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

export const getPlatformActivity = (params) => readAdmin("activity", params);
export const getUserInspector = (id) => readAdmin("users/" + id + "/inspector");
export async function exportActivityCsv(params) {
  const { data } = await api.get("/admin/activity/export.csv", {
    params,
    responseType: "blob",
  });
  const anchor = document.createElement("a");
  anchor.href = URL.createObjectURL(data);
  anchor.download = "activity.csv";
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
}
