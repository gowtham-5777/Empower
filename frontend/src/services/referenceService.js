import { api } from "./api";
import { useQuery } from "@tanstack/react-query";
function useList(name, city) {
  return useQuery({
    queryKey: [name, city],
    queryFn: async () =>
      (await api.get("/reference/" + name, { params: { city_id: city } })).data,
    enabled: name !== "localities" || !!city,
  });
}
export function useReferences(city) {
  return {
    cities: useList("cities"),
    localities: useList("localities", city),
    categories: useList("categories"),
  };
}
