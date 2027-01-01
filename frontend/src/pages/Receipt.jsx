import { useState } from "react";
import { createPortal } from "react-dom";
import { useQuery } from "@tanstack/react-query";
import { audit } from "../services/escrowService";
import { Modal } from "../components/common/UI";
import BrandLogo from "../components/common/BrandLogo";
import {
  formatDate,
  formatINR as money,
  formatEnumLabel as label,
} from "../utils/format";

function Agreement({ e, entries }) {
  const t = e.contract_terms_json;
  const totals = (type) =>
    entries.reduce(
      (sum, row) =>
        sum +
        (row.entry_type === type ? Math.round(Number(row.amount) * 100) : 0),
      0,
    ) / 100;
  return (
    <section className="agreement">
      <BrandLogo variant="print" />
      <h2>Digital Work Agreement #{e.id}</h2>
      <p>
        Employer #{e.employer_id} · Worker #{e.worker_id} · {label(e.status)}
      </p>
      <h3>
        {t.title} · {e.job.location}
      </h3>
      <p>{t.description}</p>
      <p>
        {formatDate(t.start_date)} · {t.duration_text} · {t.working_hours} ·{" "}
        {label(t.pay_frequency)}
      </p>
      <p>
        Employer signed {formatDate(e.employer_signed_at)}
        <br />
        Worker signed {formatDate(e.worker_signed_at)}
        {e.start_otp_verified_at && (
          <>
            <br />
            Arrival OTP verified {formatDate(e.start_otp_verified_at)}
          </>
        )}
      </p>
      <h3>
        Escrow receipt ·{" "}
        {e.escrow ? label(e.escrow.status) : "Awaiting funding"}
      </h3>
      <p>
        Agreed {money(e.agreed_amount)} · Fee ({Number(e.platform_fee_pct)}%){" "}
        {money(e.platform_fee_amount)} · Expected net{" "}
        {money(e.net_worker_amount)}
        <br />
        Released to worker {money(e.released_worker_amount)}
      </p>
      {entries.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Account</th>
              <th>Debit</th>
              <th>Credit</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((r) => (
              <tr key={r.id}>
                <td>
                  {label(r.account_bucket)}
                  <br />
                  <small>
                    {r.note} · {formatDate(r.created_at)}
                  </small>
                </td>
                {["DEBIT", "CREDIT"].map((type) => (
                  <td key={type}>
                    {r.entry_type === type ? money(r.amount) : "—"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th>Total</th>
              <th>{money(totals("DEBIT"))}</th>
              <th>{money(totals("CREDIT"))}</th>
            </tr>
          </tfoot>
        </table>
      )}
      <footer>Sandbox / Non-Custodial Demo Receipt</footer>
    </section>
  );
}
export default function Receipt({ item }) {
  const [open, toggle] = useState(false);
  const ledger = useQuery({
    queryKey: ["market", "ledger", item.id, item.escrow?.status],
    queryFn: () => audit(item.id),
    enabled: open && !!item.escrow,
  });
  const content = (
    <Agreement e={item} entries={ledger.data?.ledger_entries ?? []} />
  );
  return (
    <>
      <button onClick={() => toggle(true)}>Print / Save PDF</button>
      {open && (
        <Modal
          title="Agreement & receipt"
          close={() => toggle(false)}
          style={{ width: "min(94vw,760px)" }}
        >
          {item.escrow && ledger.isError ? (
            <button onClick={() => ledger.refetch()}>
              Retry loading ledger
            </button>
          ) : item.escrow && (ledger.isPending || ledger.isFetching) ? (
            <p>Loading ledger…</p>
          ) : (
            <>
              {content}
              <button className="primary-button" onClick={() => window.print()}>
                Print / Save PDF
              </button>
              {createPortal(
                <div className="printCopy">{content}</div>,
                document.body,
              )}
            </>
          )}
        </Modal>
      )}
    </>
  );
}
