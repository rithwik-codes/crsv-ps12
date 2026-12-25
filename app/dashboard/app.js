"use strict";
const $ = (id) => document.getElementById(id);
const icons = {
  transfer: "M3 7h17m-4-4 4 4-4 4M21 17H4m4-4-4 4 4 4",
  database:
    "M4 6C4 1 20 1 20 6S4 11 4 6V18C4 23 20 23 20 18V6M4 12C4 17 20 17 20 12",
  chart: "M4 3V21H21M8 16V11M13 16V5M18 16V8",
  key: "M14 10a5 5 0 1 0-4-4 5 5 0 0 0 4 4Zm-3-1-9 9v4h4v-3h3v-3l5-6",
  refresh: "M20 10a8 8 0 1 0-1 7M20 4V10H14",
  book: "M12 6Q7 3 3 5v14q4-2 9 1 5-3 9-1V5q-4-2-9 1v14",
  shield: "M12 2 3 6v5q0 7 9 11 9-4 9-11V6ZM8 12l3 3 5-6",
  bolt: "M14 2 4 14h7l-1 8 10-12h-7Z",
  ban: "M5 5l14 14M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
  arrow: "M4 12h16m-6-6 6 6-6 6",
};
document.querySelectorAll("[data-icon]").forEach((i) => {
  i.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[i.dataset.icon]}"/></svg>`;
});
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const status = (value, cl = value) =>
  `<span class="badge ${esc(cl)}">${esc(value)}</span>`;
const ids = (list) => esc(list?.join(", ") || "none");
const when = (date) => (date ? new Date(date).toLocaleString() : "—");
const val = (id) => $(id).value.trim();
const empty = (title, hint) =>
  `<div class="empty"><h3>${esc(title)}</h3><p class="hint">${esc(hint)}</p></div>`;
let token = "",
  data,
  currentReport,
  pending,
  firstLoad = true,
  seq = 0;
const titles = {
  lab: "Lesson transfer",
  memory: "Shared memory",
  evaluation: "Paired evaluation",
};
function page() {
  const id = Object.hasOwn(titles, location.hash.slice(1))
    ? location.hash.slice(1)
    : "lab";
  for (const tab in titles) {
    $(tab).hidden = tab !== id;
    const a = document.querySelector(`nav a[href="#${tab}"]`);
    if (tab === id) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  $("title").textContent = titles[id];
  window.scrollTo(0, 0);
}
function message(msg = "") {
  $("notice").hidden = !msg;
  $("notice").textContent = msg;
  if (msg) $("notice").scrollIntoView({ block: "nearest" });
}
async function request(path, body) {
  const options =
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Teacher-Token": token,
          },
          body: JSON.stringify(body),
        };
  const res = await fetch(path, {
    ...options,
    cache: "no-store",
    redirect: "error",
  });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401) {
      token = "";
      $("operator").querySelector("span").textContent = "Unlock";
    }
    throw Error(
      typeof json.detail === "string"
        ? json.detail
        : `Request failed (${res.status}). Check your input and server.`,
    );
  }
  return json;
}
function unlock(action) {
  pending = action;
  $("authError").textContent = "";
  $("code").value = "";
  $("unlock").showModal();
  $("code").focus();
}
$("operator").onclick = () => {
  if (token) {
    token = "";
    sessionId = undefined;
    $("recall").hidden = true;
    $("operator").querySelector("span").textContent = "Unlock";
  } else unlock(null);
};
$("cancel").onclick = () => $("unlock").close();
$("codeForm").onsubmit = async (e) => {
  e.preventDefault();
  token = val("code");
  $("connect").disabled = true;
  try {
    await request("/access", {});
    $("code").value = "";
    $("unlock").close();
    $("operator").querySelector("span").textContent = "Lock";
    const next = pending;
    pending = null;
    if (next) await next();
  } catch (err) {
    $("authError").textContent = err.message;
    token = "";
  } finally {
    $("connect").disabled = false;
  }
};
async function action(button, work, auth = true) {
  if (auth && !token) {
    unlock(() => action(button, work));
    return;
  }
  message();
  const original = button.innerHTML;
  button.disabled = true;
  button.textContent = "Working…";
  try {
    await work();
  } catch (e) {
    message(e.message);
  } finally {
    button.disabled = false;
    button.innerHTML = original;
  }
}
const postForm = (id, work) => {
  $(id).onsubmit = (e) => {
    e.preventDefault();
    action(e.submitter || $(id).querySelector("button"), work);
  };
};
function clearGrades() {
  $("grades").innerHTML = ["OFF", "ON"]
    .map(
      (a) =>
        `<div class="result ${a.toLowerCase()}"><div class="gradeTop">Memory ${a}<span class="score">— / 2</span></div></div>`,
    )
    .join("");
}
function invalidate() {
  clearGrades();
  $("coldResult").textContent = "";
}
$("compareForm").oninput = clearGrades;
$("joinForm").oninput = () => ($("coldResult").textContent = "");
$("original").onchange = () => {
  $("graderField").hidden = val("original") !== "incorrect";
};
$("rule").oninput = () => {
  $("policyState").textContent = "Unsaved";
  $("policyState").className = "badge pending";
};
function renderLab() {
  const policy = data.policies.find((p) => p.status === "approved");
  if (firstLoad) {
    $("rule").value = policy?.rule_text || data.suggested_policy;
    firstLoad = false;
  }
  const saved = policy && val("rule") === policy.rule_text;
  $("policyState").textContent = saved ? `P${policy.id} · Active` : "Unsaved";
  $("policyState").className = "badge " + (saved ? "ok" : "pending");
  const good = data.lessons.find((r) => r.status === "approved"),
    bad = data.lessons.find((r) => r.status === "rejected");
  let proof = good
    ? `<div class="proof"><div class="line"><strong>L${good.id} · ${esc(good.source.agent)} / ${esc(good.source.question_id)}</strong>${status("Approved", "ok")}</div>
 <div class="formula">${esc(good.rule_from)} → ${esc(good.rule_to)}</div>
 <p class="meta">${esc(good.example.problem)} = ${esc(good.example.correct)} · Confidence ${good.confidence.toFixed(2)}</p></div>`
    : empty(
        "No approved lesson yet",
        "Submit a correction to check the identity and its evidence.",
      );
  const waiting = data.lessons.find((r) => r.status === "pending");
  if (waiting)
    proof =
      `<div class="row"><strong>L${waiting.id}</strong>${status("pending")}<span>Hidden from tutors until verified</span></div>` +
      (good ? proof : "");
  if (bad)
    proof += `<div class="alert"><strong>L${bad.id} rejected</strong> · ${esc(bad.reject_reason)}<br><code>${esc(bad.rule_from)} → ${esc(bad.rule_to)}</code></div>`;
  $("verification").innerHTML = proof;
  $("compareNote").textContent =
    data.mode === "offline"
      ? "Offline reference uses the same two-point rule in both arms. No Gemini calls."
      : "Same Gemini model and prompt. Only retrieved context changes. Cited IDs are model-reported.";
}
function renderLedger() {
  $("counts").innerHTML = ["approved", "rejected", "pending", "retired"]
    .map(
      (k) =>
        `<div class="counter">${status(k)}<strong>${data.counts[k] || 0}</strong></div>`,
    )
    .join("");
  const lessons = data.lessons.filter(
    (r) => !val("statusFilter") || r.status === val("statusFilter"),
  );
  $("ledger").innerHTML =
    lessons
      .map(
        (
          r,
        ) => `<details><summary><strong>L${r.id}</strong>${status(r.status)}<code>${esc(r.rule_from)} → ${esc(r.rule_to)}</code><span class="meta">${esc(r.source.agent)} / ${esc(r.source.question_id)}</span></summary>
 <div class="body"><p>${esc(r.rule_text)}</p><p>Evidence &nbsp; <code>${esc(r.example.problem)}</code> &nbsp;·&nbsp; wrong <code>${esc(r.example.wrong)}</code> &nbsp;·&nbsp; corrected <code>${esc(r.example.correct)}</code></p>
 <p class="meta">Origin ${esc(r.origin)} · ${ids(r.topic_tags)} · created ${when(r.created_at)} · verified ${when(r.verified_at)}${r.retired_at ? " · retired " + when(r.retired_at) : ""}</p>
 ${r.reject_reason ? `<div class="alert">${esc(r.reject_reason)}</div>` : ""}
 ${r.status === "approved" ? `<div class="line"><span class="meta">Confidence ${r.confidence.toFixed(2)} · helpful ${r.times_helped} of ${r.times_used} feedback events</span><button class="small soft danger" data-retire="${r.id}">Retire lesson</button></div>` : ""}
 ${r.status === "pending" ? `<button class="soft" data-verify="${r.id}">Verify candidate</button>` : ""}</div></details>`,
      )
      .join("") ||
    empty(
      "No matching lessons",
      "Return to the transfer lab to publish a candidate.",
    );
  $("policies").innerHTML =
    data.policies
      .map(
        (p) =>
          `<div class="row"><strong>P${p.id}</strong>${status(p.status)}<p>${esc(p.rule_text)}</p><span class="meta">${when(p.created_at)}</span></div>`,
      )
      .join("") ||
    empty("No teacher policy", "Save the rubric in the transfer lab.");
}
$("ledger").onclick = (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const id = b.dataset.retire || b.dataset.verify;
  if (
    b.dataset.retire &&
    !confirm(`Retire L${id}? Future lookups will exclude it.`)
  )
    return;
  action(b, async () => {
    const decision = await request(
      `/lessons/${id}/${b.dataset.retire ? "retire" : "verify"}`,
      {},
    );
    $("learnNote").textContent = b.dataset.retire
      ? `L${id} · retired`
      : `L${id} · pending → ${decision.status} · verified by SymPy`;
    invalidate();
    await sync();
  });
};
$("statusFilter").onchange = renderLedger;
function result(r, index) {
  const on = index === 1,
    arm = on ? "ON" : "OFF";
  if (r.status === "rejected")
    return `<div class="result bad"><strong>Memory ${arm} failed</strong><p>${esc(r.reason.message)}</p></div>`;
  const v = r.value;
  return `<div class="result ${on ? "on" : "off"}"><div class="gradeTop">Memory ${arm}<span class="score">${v.score} / 2</span></div>
 <p>${status(v.is_correct ? "Correct result" : "Incorrect result", v.is_correct ? "ok" : "bad")}</p>
 <p>Correct answer <strong class="formula">${esc(v.correct_answer)}</strong></p><p>${esc(v.explanation)}</p>
 <div class="meta">Retrieved ${ids(v.retrieved_ids)}<br>Cited ${ids(v.used_lesson_ids)} · ${v.latency_ms} ms</div></div>`;
}
postForm("policyForm", async () => {
  if (data.mode === "offline" && val("rule") !== data.suggested_policy)
    throw Error(
      "The offline reference supports only the original two-point rubric. Reload to restore it.",
    );
  await request("/policy", { rule_text: val("rule") });
  invalidate();
  await sync();
});
$("pause").onchange = () => {
  $("learn").querySelector("span").textContent = $("pause").checked
    ? "Publish candidate"
    : "Learn & verify";
};
postForm("learnForm", async () => {
  const f = {
    question_id: `lesson-${Date.now().toString(36)}-${++seq}`,
    problem: val("problem"),
    student_answer: val("wrong"),
    corrected_answer: val("correct"),
    original_grade: val("original"),
    teacher_correction: val("verdict"),
  };
  if (f.original_grade === "incorrect")
    f.original_grader_answer = val("graderError");
  const r = await request(
    $("pause").checked ? "/learn?pause=true" : "/learn",
    f,
  );
  $("learnNote").textContent =
    r.status === "pending"
      ? `L${r.id} · pending. Open Shared memory to verify the candidate.`
      : r.receipt
        ? `L${r.id} · ${r.receipt.status} → ${r.status} · ${r.origin} extraction`
        : `Abstained · ${r.reason}. No lesson was published.`;
  invalidate();
  await sync();
});
$("reject").onclick = () =>
  action($("reject"), async () => {
    const r = await request("/lessons", {
      topic_tags: ["distributive-property", "negative-sign"],
      rule_text:
        "Multiply the outside number, including its sign, by every term inside the brackets.",
      rule_from: "a*(b*x+c)",
      rule_to: "a*b*x - a*c",
      example: { problem: "-2*(x-3)", wrong: "-2*x-6", correct: "-2*x+6" },
      source: { agent: "review", question_id: "false-sign" },
    });
    await request(`/lessons/${r.id}/verify`, {});
    await sync();
  });
postForm("compareForm", async () => {
  const q = { question: val("question"), student_answer: val("answer") };
  clearGrades();
  const both = await Promise.allSettled(
    [false, true].map((memory_enabled) =>
      request("/grade", { ...q, memory_enabled }),
    ),
  );
  if (val("question") === q.question && val("answer") === q.student_answer)
    $("grades").innerHTML = both.map(result).join("");
});
let sessionId;
async function lookup(revisit) {
  const q = val("coldQuestion");
  const r = await request(
    revisit ? "/recall" : "/join",
    revisit ? { session_id: sessionId, question: q } : { question: q },
  );
  sessionId = r.session_id;
  $("recall").hidden = false;
  if (q !== val("coldQuestion")) return;
  const lesson = r.memory.find((m) => m.rule_from);
  $("coldResult").innerHTML =
    `<div class="proof"><strong>Retrieved ${ids(r.retrieved_ids)}</strong> · ${r.latency_ms} ms
  <p class="meta">${r.prior_lookups} previous lookups · previously seen ${ids(r.seen_again)} · ${r.feedback_received} corrections · ${lesson ? `${lesson.relevance} matched tags · confidence ${lesson.confidence.toFixed(2)}` : "No relevant algebra lesson"}</p>
  ${lesson ? `<code class="formula">${esc(lesson.rule_from)} → ${esc(lesson.rule_to)}</code>` : ""}</div>`;
}
postForm("joinForm", () => lookup(false));
$("recall").onclick = () => action($("recall"), () => lookup(true));
function metric(title, values, summary, latency = false) {
  const ratio = (n) =>
    latency
      ? n == null
        ? "—"
        : n + " ms"
      : summary.pairs
        ? `${n}/${summary.pairs}`
        : "—";
  return `<div class="metric"><div class="metricHead"><h3>${title}</h3></div><div class="numbers">
 ${["off", "on"].map((k) => `<div><span class="cap">${k}</span><strong>${ratio(values[k])}</strong></div>`).join("")}</div>
 <div class="hint">${latency ? `${summary.failed_pairs} failed pairs · ${summary.pairs} complete` : `${values.improved.length} improved · ${values.tied} tied · ${values.worse.length} worse`}</div></div>`;
}
function showRows() {
  const filter = val("runFilter");
  const rows = currentReport.rows.filter((r) => {
    if (filter === "fail")
      return (
        r.on.error ||
        r.off.error ||
        !r.on.math_ok ||
        !r.off.math_ok ||
        !r.on.rubric_ok ||
        !r.off.rubric_ok
      );
    return !filter || Number(filter) === r.run;
  });
  const cell = (o) =>
    o.error
      ? status("Failed", "bad") + " " + esc(o.error)
      : `${status(o.is_correct ? "Correct" : "Incorrect", o.math_ok ? "ok" : "bad")} ${status(o.score + "/2", o.rubric_ok ? "ok" : "bad")}`;
  const times = (o) => o.latency_ms ?? "—";
  $("caseList").innerHTML =
    rows
      .map(
        (
          r,
        ) => `<tr class="${r.on.error || r.off.error ? "fail" : ""}"><td><strong>${esc(r.id)} #${r.run}</strong><br><span class="meta">${esc(r.order.join(" → "))}</span></td>
 <td><code>${esc(r.question)}</code><br><code>${esc(r.answer)}</code></td><td>${r.expected_correct ? "Correct" : "Incorrect"} · ${r.expected_score}/2</td><td>${cell(r.off)}</td><td>${cell(r.on)}</td>
 <td>${ids(r.on.retrieved)}<br><span class="meta">Cited ${ids(r.on.used)}</span></td><td>${times(r.off)} / ${times(r.on)}</td></tr>`,
      )
      .join("") ||
    '<tr><td colspan="7">No failed or mismatched pairs in this filter.</td></tr>';
}
$("trial").onclick = () =>
  action($("trial"), async () => {
    $("trialNotice").textContent =
      "Running paired checks against this database…";
    try {
      const run = await request("/evaluation/offline", {});
      await renderReport();
      $("trialNotice").textContent =
        `This session · ${run.summary.pairs} complete pairs · ${run.summary.failed_pairs} failed · ${when(run.finished_utc)}`;
    } catch (e) {
      $("trialNotice").textContent =
        "No new result verified. Previous report shown below.";
      throw e;
    }
  });
async function renderReport() {
  const { report: r, archived } = await request("/evaluation");
  if (!r) {
    currentReport = undefined;
    $("results").innerHTML = empty(
      "No trial in this mode",
      "Run the trial command in a second terminal, then refresh this page.",
    );
    return;
  }
  if (currentReport?.finished_utc === r.finished_utc && $("runFilter")) return;
  currentReport = r;
  const s = r.summary;
  $("results").innerHTML =
    `<div class="callout"><strong>${archived ? "Bundled trial" : "Latest saved trial"} · ${esc(r.model)}</strong> &nbsp; ${r.unique_cases} cases across ${r.unique_expressions} expressions × ${r.repeats} repeats · ${when(r.finished_utc)}
 <br>${r.mode === "offline" ? "Deterministic check only. Both arms know the scoring rule. These checks do not measure Gemini accuracy." : "Same model and prompt in both arms. Memory ON includes the algebra lesson and teacher policy."} Trial IDs belong to the saved run.</div>
 <div class="metrics">${metric("Math accuracy", s.math_ok, s)}${metric("Rubric accuracy", s.rubric_ok, s)}${metric("Median latency", s.median_ms, s, true)}</div>
 <article><div class="heading"><h2>Paired results</h2><select id="runFilter" aria-label="Filter trial results"><option value="">All pairs</option><option value="fail">Failures &amp; errors</option>
 ${Array.from({ length: r.repeats }, (_, i) => `<option value="${i + 1}">Repeat ${i + 1}</option>`).join("")}</select></div>
 <p class="hint">Green matches the expected label, including a correctly identified wrong answer. Red marks a mismatch or failed request. Failed pairs are excluded from both arms.</p>
 <div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>Problem / work</th><th>Expected</th><th>Memory OFF</th><th>Memory ON</th><th>ON retrieval</th><th>OFF / ON ms</th></tr></thead><tbody id="caseList"></tbody></table></div></article>`;
  $("runFilter").onchange = showRows;
  showRows();
}
async function sync() {
  try {
    data = await request("/memory");
  } catch (e) {
    $("db").textContent = "Disconnected";
    $("db").className = "";
    throw e;
  }
  $("trialBar").hidden = data.mode !== "offline";
  $("db").textContent = "PostgreSQL";
  $("db").className = "ready";
  $("mode").className = "badge " + data.mode;
  $("mode").textContent =
    data.mode === "offline" ? "Offline demo · mock AI" : "Live · " + data.model;
  renderLab();
  renderLedger();
}
async function refresh() {
  await sync();
  await renderReport();
}
$("refresh").onclick = () =>
  action(
    $("refresh"),
    async () => {
      invalidate();
      await refresh();
    },
    false,
  );
window.addEventListener("hashchange", () => {
  page();
  if (location.hash === "#evaluation")
    renderReport().catch((e) => message(e.message));
});
page();
clearGrades();
refresh().catch((e) => message(e.message));
