import { useQueryClient, useMutation } from "@tanstack/react-query";
export function useAction(done) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (fn) => fn(),
    onSuccess: async (result) => {
      await Promise.all(
        ["market", "publicOverview", "publicJobs", "admin"].map((key) =>
          client.invalidateQueries({ queryKey: [key] }),
        ),
      );
      done?.(result);
    },
  });
}
