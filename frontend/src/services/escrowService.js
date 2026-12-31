import { api } from "./api";
const path = (id) => "/engagements/" + id + "/escrow";
export const audit = (id) => api.get(path(id)).then((r) => r.data);
export const order = (id) =>
  api.post(path(id) + "/create-order").then((r) => r.data);
export const verify = (id, data) =>
  api.post(path(id) + "/verify-payment", data);

export async function checkout(o) {
  if (!window.Razorpay)
    await new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.onload = resolve;
      script.onerror = () => reject(new Error("Could not load test checkout."));
      document.head.appendChild(script);
    });
  return new Promise((resolve, reject) => {
    const widget = new window.Razorpay({
      key: o.key_id,
      order_id: o.order_id,
      amount: o.amount_paise,
      currency: "INR",
      name: "EMPOWER",
      description: "SANDBOX / RAZORPAY TEST MODE",
      handler: resolve,
      modal: { ondismiss: () => resolve(null) },
    });
    widget.on("payment.failed", () =>
      reject(new Error("Test payment failed.")),
    );
    widget.open();
  });
}
