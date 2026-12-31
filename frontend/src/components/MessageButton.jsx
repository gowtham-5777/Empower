import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { openChat } from "../services/chatService";
import { errorMessage } from "../services/api";
export default function MessageButton({ item, role }) {
  const navigate = useNavigate();
  const action = useMutation({
    mutationFn: openChat,
    onSuccess: (id) => navigate("/" + role + "/messages?thread=" + id),
  });
  return (
    <>
      {!["WITHDRAWN", "REJECTED"].includes(item.status) && (
        <button disabled={action.isPending} onClick={() => action.mutate(item)}>
          Message
        </button>
      )}
      {action.error && <small role="alert">{errorMessage(action.error)}</small>}
    </>
  );
}
