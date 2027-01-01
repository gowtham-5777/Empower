import { test as base, expect } from "@playwright/test";

const test = base.extend({
  watch: [
    async ({ page }, use) => {
      const errors = [];
      const listen = (p) => {
        p.on("pageerror", (e) => errors.push(e.message));
        p.on("console", (m) => {
          if (m.type() === "error")
            errors.push(m.text() + " " + m.location().url);
        });
      };
      listen(page);
      await use(listen);
      expect(errors).toEqual([]);
    },
    { auto: true },
  ],
});
const button = (p, name) =>
  p.getByRole("button", { name, exact: typeof name === "string" });
const link = (p, name) => p.getByRole("link", { name });
const card = (p, title) => p.locator("article").filter({ hasText: title });
const combo = (p, name) => p.getByRole("combobox", { name, exact: true });
async function login(p, name, path) {
  await p.goto("/login");
  await button(p, name).click();
  await expect(p).toHaveURL("/" + path + "/dashboard");
  expect(
    await p.evaluate(() =>
      performance
        .getEntriesByType("resource")
        .some((r) => r.name.includes("HeroScene3D")),
    ),
  ).toBe(false);
}
async function location(p) {
  await combo(p, "City").selectOption({ label: "Hyderabad" });
  await combo(p, "Locality").selectOption({ index: 1 });
}
async function publish(p, title, bulk = false) {
  await link(p, /^Post a job$/).click();
  await p.getByLabel("Job title").fill(title);
  await p
    .getByLabel("Responsibilities")
    .fill("Drive the morning route across Hyderabad.");
  await location(p);
  await combo(p, "Category").selectOption({ index: 1 });
  await combo(p, "Employment type").selectOption("TEMPORARY");
  await combo(p, "Pay frequency").selectOption("DAILY");
  for (const [label, value] of Object.entries({
    "Minimum pay": "1001",
    "Maximum pay": "1001",
    "Start date": new Date(Date.now() + 864000000).toISOString().slice(0, 10),
    Duration: title === "Weekend driver assignment" ? "3 days" : "One day",
    "Working hours": "8 am to 4 pm",
  }))
    await p.getByLabel(label).fill(value);
  if (bulk) {
    await p.getByLabel("Bulk hiring campaign").check();
    await p.getByLabel("Vacancies").fill("12");
  }
  await button(p, "Publish Live Now").click();
  await expect(card(p, title)).toContainText(bulk ? "12 filled" : "1 filled");
  const track = card(p, title).getByRole("progressbar");
  await expect(track).toHaveCSS("background-color", "rgb(226, 232, 240)");
  await expect(track.locator("div")).toHaveCSS("width", "0px");
}
async function detail(p, title) {
  await p.goto("/worker/jobs");
  await p.getByLabel("Search jobs").fill(title);
  await button(p, "Search").click();
  await button(card(p, title), /View job/).click();
}
test("public network and Hyderabad category discovery", async ({ page: p }) => {
  const response = p.waitForResponse((r) =>
    r.url().endsWith("/api/public/overview"),
  );
  await p.goto("/");
  const { cities } = await (await response).json();
  expect(cities).toHaveLength(5);
  await expect(p.locator(".network .flat")).toBeVisible();
  if (
    await p.evaluate(
      () => !!document.createElement("canvas").getContext("webgl2"),
    )
  )
    await expect(p.locator(".network.ready canvas")).toBeVisible();
  for (const city of cities)
    await expect(p.locator(".network")).toContainText(
      city.name +
        city.open_jobs +
        (city.open_jobs === 1 ? " open job" : " open jobs"),
    );
  await button(p.locator(".network"), /Hyderabad/).click();
  await expect(p.locator("#explore article").first()).toContainText(
    "Hyderabad",
  );
  await p.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => p.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(390);
  await p.emulateMedia({ reducedMotion: "reduce" });
  await expect(p.locator(".network .flat")).toBeVisible();
  await link(p.locator("nav"), "Browse jobs").click();
  await combo(p, "City").selectOption({ label: "Hyderabad" });
  await combo(p, "Category").selectOption({
    label: "Driving & Private Chauffeur",
  });
  await expect(p.locator("article")).toHaveCount(2);
  await expect(p.locator("article")).toContainText([
    "Corporate shuttle drivers",
    "Private driver for three months",
  ]);
  await link(p, "Sign in to apply").first().click();
  await expect(p).toHaveURL("/login");
});

test("bulk campaign, worker onboarding and self-apply guard", async ({
  page: p,
}) => {
  const title = "Morning fleet drivers";
  await login(p, /Organization/, "employer");
  await expect(p.locator(".sidebar")).toHaveCSS(
    "background-color",
    "rgb(30, 41, 59)",
  );
  await expect(p.locator(".primary-button").first()).toHaveCSS(
    "background-color",
    "rgb(245, 158, 11)",
  );
  await publish(p, title, true);
  await expect(card(p, title)).toContainText("Bulk campaign");
  await link(p, /Switch to worker/i).click();
  await location(p);
  await p.getByText("Choose your categories").click();
  await p.getByRole("checkbox", { name: /Driving/ }).check();
  await p.locator("summary").first().click();
  for (const [key, value] of Object.entries({
    full_name: "Ravi Rao",
    skills: "Driving",
    experience_years: "3",
    expected_wage: "900",
    languages: "Hindi",
    last_four: "1234",
  }))
    await p.locator("[name=" + key + "]").fill(value);
  await p.locator("[type=file]").setInputFiles({
    name: "demo.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4 synthetic proof"),
  });
  await button(p, "Open my workspace").click();
  await expect(p).toHaveURL("/worker/dashboard");
  await expect(p.locator(".sidebar")).toHaveCSS(
    "background-color",
    "rgb(39, 36, 84)",
  );
  await expect(p.locator(".workspace")).toHaveCSS("--positive", "#059669");
  await detail(p, title);
  await p.setViewportSize({ width: 390, height: 740 });
  await fits(p);
  await expect(p.getByRole("dialog")).toContainText("You posted this job.");
  await expect(button(p, "Apply")).toHaveCount(0);
  await p.keyboard.press("Escape");
  await button(p, "Open navigation").click();
  await link(p.getByRole("dialog"), "Applications").click();
  await expect(p).toHaveURL("/worker/applications");
  await detail(p, "Private driver for three months");
  await expect(p.getByRole("dialog")).toContainText(
    "Active, unexpired Driving License",
  );
  await link(p, "Go to Verification Center").click();
  await expect(p).toHaveURL("/worker/verification");
});

test("two-party agreement, checkout, ledger, chat, release and reviews", async ({
  page: w,
  browser,
  watch,
}) => {
  const e = await browser.newPage({ baseURL: "http://127.0.0.1:4175" });
  watch(e);
  const title = "Weekend driver assignment";
  const employer = card(e, title),
    worker = card(w, title);
  try {
    await login(e, "Individual Employer", "employer");
    await publish(e, title);
    await login(w, "Verified Worker", "worker");
    await detail(w, title);
    await button(w, "Apply").click();
    await expect(w.getByRole("dialog")).toContainText("Application sent");
    await expect(link(employer, /applicant/)).toBeVisible();
    await button(e, /Notifications,/).click();
    await button(
      e,
      /New application received.*Weekend driver assignment/,
    ).click();
    await expect(e).toHaveURL(/applicants$/);
    await button(e, "Accept").click();
    await expect(e.locator("tbody")).toContainText(/accepted/i);
    await w.goto("/worker/engagements");
    await button(worker, "Sign Work Agreement").click();
    await expect(worker).toContainText("Worker signed");
    await e.goto("/employer/engagements");
    await button(employer, "Sign Work Agreement").click();
    await button(employer, /Fund Escrow/).click();
    await expect(e.getByRole("dialog")).toContainText(
      "Real-money payments and bank settlements are not live",
    );
    await button(e, "Continue to Test Checkout").click();
    await expect(e.getByRole("dialog")).toContainText("Sandbox Checkout");
    await button(e, /Simulate payment/).click();
    await expect(employer).toContainText("Funds Held in Escrow");
    await employer.getByText("Escrow Ledger").click();
    await expect(employer.locator("tbody tr").first()).toBeVisible();
    await expect(employer.locator("tbody")).toContainText("₹1,001.00");
    await expect(employer.locator("tbody")).not.toContainText(
      /100100|100,100|paise/i,
    );
    const totals = await employer
      .locator("tbody tr")
      .evaluateAll((rows) =>
        [2, 3].map((i) =>
          rows.reduce(
            (n, r) => n + Number(r.cells[i].textContent.replace(/\D/g, "")),
            0,
          ),
        ),
      );
    expect(totals).toEqual([100100, 100100]);
    const pin = await employer.locator("output").innerText();
    await button(employer, "Message").click();
    await e
      .getByLabel("Message", { exact: true })
      .fill("Meet at the main gate");
    await button(e, "Send").click();
    await expect(
      e.locator(".bubble").filter({ hasText: "Meet at the main gate" }),
    ).toBeVisible();
    await button(worker, "Message").click();
    await expect(
      w.locator(".bubble").filter({ hasText: "Meet at the main gate" }),
    ).toBeVisible();
    await w.goto("/worker/engagements");
    expect(pin).toMatch(/^\d{4}$/);
    await worker.getByLabel("4-digit arrival PIN").fill(pin);
    await button(worker, "Verify On-Site Arrival").click();
    await expect(worker).toContainText("1 / 3 verified");
    await worker
      .getByLabel("Work date")
      .fill(new Date(Date.now() + 172800000).toISOString().slice(0, 10));
    await button(worker, "Log Daily Attendance").click();
    await expect(worker).toContainText("Logged");
    await e.goto("/employer/engagements");
    await button(employer, "Verify attendance").click();
    await expect(employer).toContainText("2 / 3 verified");
    await button(worker, "Mark Completed").click();
    await expect(worker).toContainText("Completion Requested");
    await e.goto("/employer/engagements");
    await button(employer, /Confirm & Release/).click();
    await expect(employer).toContainText("Released");
    await w.reload();
    for (const [p, box, comment] of [
      [e, employer, "Excellent driving"],
      [w, worker, "Helpful employer"],
    ]) {
      await expect(p.getByRole("dialog")).toContainText(
        "Review your experience",
      );
      await button(p, "5 stars").click();
      for (const dimension of p === e
        ? ["Punctuality", "Work Quality", "Conduct", "Reliability"]
        : ["Payment Promptness", "Workplace Safety", "Requirement Accuracy"])
        await button(p, dimension + " 5").click();
      await p.getByLabel("Public feedback").fill(comment);
      await button(p, "Publish review").click();
      await expect(box).toContainText(comment);
    }
    await expect(worker).toContainText("Excellent driving");
    await w.goto("/worker/dashboard");
    await expect(w.getByText("Silver trust tier")).toBeVisible();
  } finally {
    await e.close();
  }
});

test("private upload, sandbox score and admin proof preview", async ({
  page: p,
}) => {
  await login(p, "Verified Worker", "worker");
  await p.goto("/worker/verification");
  const png = await p.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 640;
    canvas.height = 400;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#daddef";
    ctx.fillRect(0, 0, 640, 400);
    ctx.fillStyle = "#201d52";
    ctx.font = "bold 38px sans-serif";
    ctx.fillText("SYNTHETIC PROOF", 45, 150);
    ctx.fillText("Arjun Kumar", 45, 230);
    return canvas.toDataURL().split(",")[1];
  });
  const file = {
    name: "sample.png",
    mimeType: "image/png",
    buffer: Buffer.from(png, "base64"),
  };
  await p.getByLabel("Document number").fill("ABCPK7890A");
  await p.locator("[name=document_file]").setInputFiles(file);
  await expect(p.getByAltText("Local preview")).toBeVisible();
  await button(p, "Submit for verification").click();
  await expect(card(p, "890A")).toContainText("Confidence 80/100");
  await expect(card(p, "890A")).toContainText("Pending Admin Review");
  await p.getByLabel("Document number").fill("ABCPK7891A");
  await p.locator("[name=selfie_file]").setInputFiles(file);
  await button(p, "Submit for verification").click();
  await expect(card(p, "891A")).toContainText("Auto-Verified");
  await button(p, "Sign out").click();
  await expect(p).toHaveURL("/login");
  await login(p, "Local Dev Admin (Hidden in Production)", "admin");
  await link(p, /^Verifications$/).click();
  const row = p.locator("tr").filter({ hasText: "890A" });
  await row.getByText("Automated Analysis Breakdown").click();
  await expect(row).toContainText("SELFIE_REVIEW");
  await button(row, "View Uploaded Proof").click();
  await expect(p.getByRole("dialog").locator("img")).toHaveJSProperty(
    "naturalWidth",
    640,
  );
  await p.keyboard.press("Escape");
  await button(p.locator(".op-filters"), /approved/i).click();
  const approved = p.locator("tr").filter({ hasText: "891A" });
  await button(approved, "View Selfie").click();
  await expect(p.getByRole("dialog").locator("img")).toHaveJSProperty(
    "naturalWidth",
    640,
  );
});

test("admin KPIs, verification, partial split and audit", async ({
  page: p,
}) => {
  await login(p, "Local Dev Admin (Hidden in Production)", "admin");
  await expect(p.getByText("Jobs by city")).toBeVisible();
  await expect(p.locator(".op-grid a").first()).toContainText(/\d/);
  async function confirm(note) {
    await fits(p);
    await p.locator("dialog textarea").fill(note);
    await button(p, "Confirm decision").click();
    await expect(p.getByRole("dialog")).toHaveCount(0);
  }
  await link(p, /^Verifications$/).click();
  await button(
    p.locator("tr").filter({ hasText: "Renewal needs a clear selfie" }),
    "Approve",
  )
    .first()
    .click();
  await confirm("Synthetic renewal verified");
  await link(p, "Dispute courtroom").click();
  await combo(p, "Resolution").selectOption("PARTIAL_SPLIT");
  await expect(p.locator(".court")).not.toContainText(/100100|100,100|paise/i);
  await expect(p.locator(".court article").last()).toContainText("₹500.50");
  await button(p, "Review decision").click();
  await expect(p.getByRole("dialog")).toContainText("Custom Partial Split");
  await confirm("Partial award after reviewing evidence");
  await link(p, "Activity & Audit").click();
  await button(p, "Admin Governance Log").click();
  for (const action of [
    "Approved Verification",
    "Resolved Dispute (Partial Split)",
  ])
    await expect(p.locator("tbody")).toContainText(action);
  await link(p, "Moderation").click();
  await p.getByPlaceholder("Search users").fill("worker@empower.demo");
  await button(p, "Suspend").click();
  await expect(p.getByRole("dialog")).toContainText(
    "revokes all active sessions",
  );
  await p.keyboard.press("Escape");
  await button(p, "Sign out").click();
  await expect(p).toHaveURL("/login");
  await expect(p.getByText("Signed out safely.")).toBeVisible();
});

async function fits(p) {
  const d = p.getByRole("dialog");
  await expect(d).toBeVisible();
  expect(
    await d.evaluate((el) => {
      const b = el.getBoundingClientRect(),
        body = el.querySelector(".sheet-body");
      return (
        b.left >= 0 &&
        b.right <= innerWidth &&
        b.height <= innerHeight * 0.9 + 1 &&
        body.scrollWidth <= body.clientWidth &&
        el.scrollHeight <= el.clientHeight + 1
      );
    }),
  ).toBe(true);
}
test("live publishing and safe sign out", async ({ page: p }) => {
  await login(p, "Individual Employer", "employer");
  await expect(link(p, "Admin Console")).toHaveCount(0);
  await p.locator(".brand").click();
  const count = p
    .locator(".pubStats div")
    .filter({ hasText: "Open jobs" })
    .locator("b");
  await expect(count).toHaveText(/^\d+$/);
  const before = Number(await count.innerText());
  await link(p.locator("nav"), "Workspace").click();
  await publish(p, "Live count test");
  await p.locator(".brand").click();
  await expect(count).toHaveText(String(before + 1));
  await link(p.locator("nav"), "Workspace").click();
  const response = p.waitForResponse(
    (r) =>
      r.url().endsWith("/api/auth/logout") && r.request().method() === "POST",
  );
  await button(p, "Sign out").click();
  expect((await response).status()).toBe(204);
  await expect(p).toHaveURL("/login");
  await expect(p.getByText("Signed out safely.")).toBeVisible();
  await p.reload();
  await expect(p).toHaveURL("/login");
});

test("urgent safety is pinned in the courtroom", async ({ page: p }) => {
  await login(p, "Verified Worker", "worker");
  await p.goto("/worker/engagements");
  await expect(card(p, "Festival shuttle team")).toBeVisible();
  if (
    await p.getByRole("dialog", { name: "Review your experience" }).isVisible()
  )
    await p.keyboard.press("Escape");
  await button(
    card(p, "Festival shuttle team"),
    "Urgent Safety Report",
  ).click();
  await p.getByLabel(/Describe the incident/).fill("Unsafe pickup location");
  await button(p, "Confirm Urgent Safety Report").click();
  await expect(card(p, "Festival shuttle team")).toContainText(
    "Release frozen",
  );
  await button(p, "Sign out").click();
  await expect(p).toHaveURL("/login");
  await login(p, "Local Dev Admin (Hidden in Production)", "admin");
  await expect(link(p, /Urgent Safety/)).toBeVisible();
  await link(p, "Dispute courtroom").click();
  await expect(p.locator(".court button").first()).toContainText(
    "Urgent Safety",
  );
  await expect(p.locator(".court")).toContainText("Unsafe pickup location");
});

test("activity stream, inspector and governance", async ({ page: p }) => {
  await login(p, "Verified Worker", "worker");
  await p.context().clearCookies();
  await login(p, "Local Dev Admin (Hidden in Production)", "admin");
  await link(p, "Activity & Audit").click();
  await expect(button(p, "Platform Activity Stream")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await p.getByRole("searchbox").fill("worker@empower.demo");
  await combo(p, "Category").selectOption("AUTH");
  const row = p.locator("tbody tr").first();
  await expect(row).toContainText("Signed in.");
  await expect(row).toContainText(/User #\d+/);
  await row.getByText("Details", { exact: true }).click();
  await expect(row.getByText("User Agent")).toBeVisible();
  const download = p.waitForEvent("download");
  await button(p, "Export CSV").click();
  expect((await download).suggestedFilename()).toBe("activity.csv");
  await row.getByRole("link", { name: /worker@empower.demo/ }).click();
  await expect(p.getByRole("heading", { name: /User 360/ })).toBeVisible();
  await expect(p.getByText("Behavioral scorecard").first()).toBeVisible();
  await button(p, "KYC Proofs").click();
  await expect(p.getByText(/Confidence .*\/100/).first()).toBeVisible();
  await button(p, "Marketplace & Escrow").click();
  await expect(p.getByText("Sandbox escrow")).toBeVisible();
  await button(p, "User Activity Timeline").click();
  await expect(p.locator("tbody")).toContainText("Signed in.");
  await link(p, "Activity & Audit").click();
  await button(p, "Admin Governance Log").click();
  await expect(button(p, "Admin Governance Log")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(p.getByRole("combobox", { name: /target/i })).toBeVisible();
});
