import { Link } from "react-router-dom";
import BrandLogo from "../components/common/BrandLogo";

const policy = {
  terms: [
    "Terms of Service",
    [
      "Using the pilot",
      "EMPOWER is an adult-only demonstration of local hiring. Use fictional details and synthetic documents. Pilot samples illustrate jobs and cannot receive applications.",
    ],
    [
      "Hiring responsibly",
      "Only list lawful work with accurate duties, hours, location and rates. Never demand deposits, impersonate another person or share someone else’s documents. We may suspend accounts that misuse the pilot.",
    ],
    [
      "Agreements and disputes",
      "Review the scope and fee before signing. Signatures record the participants’ actions in the sandbox. Verification and match scores do not guarantee suitability or safety. Raise disputes from Agreements and supply relevant evidence for review. Never rely on the sandbox to pay for actual work.",
    ],
  ],
  privacy: [
    "Privacy Policy",
    [
      "What we use and why",
      "We use account details and a session cookie to sign you in. Skills, location and availability power job matching. Participants can see relevant profile and agreement details. Messages, reviews, verification outcomes and activity logs support moderation and dispute review.",
    ],
    [
      "Private KYC storage",
      "Use synthetic documents only. Non-Aadhaar proofs may be kept in private storage for verification and authorized review. Automated format and quality checks can refer cases to a human reviewer. The pilot simulates registry checks.",
    ],
    [
      "Aadhaar handling",
      "The Aadhaar offline check has zero retention of raw numbers and proof files. It keeps a keyed fingerprint for duplicate detection, a token and verification metadata. Never put identity numbers in job descriptions, messages or other uploads.",
    ],
    [
      "Your choices",
      "In line with India’s DPDP principles, request access, correction or erasure, withdraw consent or raise a grievance through the pilot organizer who provided access. Include your account email only. Some records may be needed to investigate disputes or meet legal duties. Withdrawing data needed for verification may limit access to verified work.",
    ],
  ],
  "sandbox-policy": [
    "Sandbox & Escrow Policy",
    [
      "Razorpay Test Mode",
      "Checkout uses Razorpay test credentials or a local simulator. Use test data only. Never enter real payment details or send money to unlock an offer.",
    ],
    [
      "Non-custodial escrow",
      "The ledger models a hold, fee, payout and possible refund. EMPOWER takes no custody of money. Balances have no cash value and cannot be withdrawn. A receipt records simulated entries only.",
    ],
    [
      "Release and review",
      "A completion request starts a 48-hour review window. A dispute freezes automatic release. A reviewer may model a refund, payout or split based on the work verified. No bank settlement occurs.",
    ],
  ],
};
export function PublicFooter() {
  return (
    <footer className="trustFooter">
      <Link to="/">
        <BrandLogo variant="dark" size="sm" />
      </Link>
      <Link to="/pricing">Pricing</Link>
      <Link to="/terms">Terms</Link>
      <Link to="/privacy">Privacy</Link>
      <Link to="/sandbox-policy">Sandbox policy</Link>
    </footer>
  );
}
export function Pricing({ standalone = false }) {
  const Title = standalone ? "h1" : "h2";
  return (
    <section className="pricing">
      <small>PILOT RATES · SANDBOX ONLY</small>
      <Title>Transparent Pricing</Title>
      <div className="pubGrid">
        <article>
          <h3>Workers</h3>
          <strong>₹0</strong>
          <p>Register, verify, match and apply for free.</p>
        </article>
        <article>
          <h3>Individual employers</h3>
          <strong>3%–6%</strong>
          <p>Escrow protection fee</p>
          {[
            "Under ₹1,000|6%",
            "₹1,000–₹4,999.99|5%",
            "₹5,000–₹19,999.99|4%",
            "₹20,000+|3%",
          ].map((row) => {
            const [range, rate] = row.split("|");
            return (
              <div key={range}>
                {range}
                <b>{rate}</b>
              </div>
            );
          })}
        </article>
        <article>
          <h3>Organizations · Bulk hiring</h3>
          <strong>Pilot Tier</strong>
          <p>
            Run multi-seat campaigns, maintain standby waitlists and verify
            daily attendance.
          </p>
        </article>
      </div>
      <p>
        The fee comes out of the agreed amount. For a ₹5,000 agreement the
        simulated fee is ₹200 and the worker receives ₹4,800. No real money
        moves.
      </p>
    </section>
  );
}
export function Pillars() {
  return (
    <section>
      <small>HOW THE PILOT WORKS</small>
      <h2>From discovery to release</h2>
      <div className="pillars">
        {[
          ["20+ sectors across 5 cities", "Search by locality, skill and pay."],
          [
            "Hybrid automated KYC",
            "Automated checks flag cases for human review.",
          ],
          [
            "4-digit on-site arrival OTP",
            "Confirm arrival together before work begins.",
          ],
          [
            "48-hour anti-ghosting auto-release + pro-rata splits",
            "Scheduled checks release funds 48 hours after a completion request if nobody disputes it. Reviewers can split funds for partial work.",
          ],
        ].map(([title, copy], i) => (
          <article key={title}>
            <small>0{i + 1}</small>
            <h3>{title}</h3>
            <p>{copy}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
export function TrustPage({ page }) {
  const [title, ...sections] = policy[page] || [];
  return (
    <>
      <main className="policy">
        <nav>
          <Link to="/">
            <BrandLogo size="sm" />
          </Link>
          <Link to="/jobs">Browse jobs →</Link>
        </nav>
        {title ? (
          <section>
            <small>EMPOWER · PILOT</small>
            <h1>{title}</h1>
            {sections.map(([heading, body]) => (
              <div key={heading}>
                <h2>{heading}</h2>
                <p>{body}</p>
              </div>
            ))}
          </section>
        ) : (
          <Pricing standalone />
        )}
      </main>
      <PublicFooter />
    </>
  );
}
