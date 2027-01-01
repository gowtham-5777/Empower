import { prepareProof } from "./prepareProof";
import { api } from "./api";
import { useQuery } from "@tanstack/react-query";

export const useReadiness = (enabled = true) =>
  useQuery({
    queryKey: ["readiness"],
    enabled,
    queryFn: async () => (await api.get("/profiles/worker/readiness")).data,
  });
export const history = async () => (await api.get("/verifications/my")).data;
export async function submit(data) {
  try {
    return (await api.post("/verifications/submit", await prepareProof(data)))
      .data;
  } finally {
    data.delete("document_number");
    data.delete("document_file");
    data.delete("selfie_file");
  }
}
export async function updateWorker(data) {
  const { data: profile } = await api.get("/profiles/worker");
  const fields = [
    "full_name",
    "city_id",
    "locality_id",
    "primary_category_ids",
    "skills",
    "experience_years",
    "expected_wage",
    "wage_unit",
    "availability_status",
    "bio",
    "languages",
  ];
  const form = new FormData();
  form.set(
    "data",
    JSON.stringify({
      ...Object.fromEntries(fields.map((k) => [k, profile[k]])),
      ...data,
    }),
  );
  return api.put("/profiles/worker", form);
}
