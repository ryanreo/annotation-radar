const state = {
  jobs: [],
  platforms: [],
  shortlist: null,
  meta: null,
  query: "",
  source: "",
  category: "",
  eligibility: "kenya",
  newOnly: false,
  sort: "fit",
  platformFilter: "all",
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function timeAgo(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value).slice(0, 10);
  const seconds = Math.max(0, (Date.now() - date.getTime()) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 30) return `${days}d ago`;
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function kenyaClass(job) {
  if (job.kenya_score >= 100) return "kenya-eligible";
  if (job.kenya_score >= 65) return "kenya-likely";
  if (job.kenya_score >= 42) return "kenya-unclear";
  return "kenya-restricted";
}

function kenyaLabel(job) {
  return job.kenya_label || "Unclear";
}

function categoryLabel(category) {
  return {
    video: "Video",
    image: "Image",
    audio: "Audio / transcription",
    llm: "LLM / AI training",
    general: "General annotation",
    other: "Other",
  }[category] || category || "Other";
}

function platformClass(status) {
  if (["eligible", "yes"].includes(status)) return "kenya-eligible";
  if (status === "likely") return "kenya-likely";
  if (["restricted", "invite", "limited"].includes(status)) return "kenya-restricted";
  return "kenya-unclear";
}

function renderStats() {
  const stats = state.meta?.stats || {};
  const items = [
    [stats.new_kenya ?? 0, "new + Kenya"],
    [stats.kenya ?? 0, "Kenya-eligible"],
    [stats.total ?? state.jobs.length, "jobs tracked"],
    [stats.sources ?? 0, "sources with jobs"],
  ];
  $("#stats").innerHTML = items
    .map(
      ([value, label]) =>
        `<div class="stat"><strong>${esc(value)}</strong><span>${esc(label)}</span></div>`
    )
    .join("");
}

function renderUpdated() {
  const generated = state.meta?.generated_at;
  $("#updated").textContent = generated
    ? `Updated ${timeAgo(generated)} · ${state.jobs.length} jobs`
    : `${state.jobs.length} jobs`;
}

function populateSources() {
  const sources = new Set(state.jobs.map((job) => job.source).filter(Boolean));
  const select = $("#source");
  select.innerHTML =
    `<option value="">All sources</option>` +
    [...sources].sort().map((source) => `<option value="${esc(source)}">${esc(source)}</option>`).join("");
}

function filteredJobs() {
  const query = state.query.trim().toLowerCase();
  let jobs = state.jobs.filter((job) => {
    if (state.source && job.source !== state.source) return false;
    if (state.category && job.category !== state.category) return false;
    if (state.newOnly && !job.is_new) return false;
    if (state.eligibility === "kenya" && job.kenya_score < 65) return false;
    if (state.eligibility === "strict" && job.kenya_score < 100) return false;
    if (query) {
      const haystack = [
        job.title,
        job.company,
        job.location,
        job.description,
        ...(job.tags || []),
      ]
        .join(" ")
        .toLowerCase();
      if (!haystack.includes(query)) return false;
    }
    return true;
  });

  if (state.sort === "fit") {
    jobs.sort((a, b) => b.relevance - a.relevance || b.kenya_score - a.kenya_score);
  } else if (state.sort === "score") {
    jobs.sort((a, b) => b.kenya_score - a.kenya_score || b.relevance - a.relevance);
  } else if (state.sort === "company") {
    jobs.sort((a, b) => (a.company || "").localeCompare(b.company || ""));
  } else {
    jobs.sort((a, b) => {
      const aDate = new Date(a.posted_at || a.first_seen || 0).getTime();
      const bDate = new Date(b.posted_at || b.first_seen || 0).getTime();
      return bDate - aDate || b.relevance - a.relevance;
    });
  }
  return jobs;
}

function jobCard(job) {
  const link = job.apply_url || job.url || job.listing_url;
  const badges = [];
  if (job.is_new) badges.push(`<span class="badge new">New</span>`);
  badges.push(
    `<span class="badge ${kenyaClass(job)}">${esc(kenyaLabel(job))}</span>`
  );
  const meta = [
    job.location ? `📍 ${job.location}` : "",
    job.source ? `◈ ${job.source}` : "",
    job.work_mode ? `⌁ ${job.work_mode.replaceAll("_", " ")}` : "",
    job.salary ? `💰 ${job.salary}` : "",
    job.category ? `▦ ${categoryLabel(job.category)}` : "",
    job.posted_at ? `🕒 ${timeAgo(job.posted_at)}` : "",
  ].filter(Boolean);

  return `
    <article class="job-card">
      <div class="job-top">
        <div>
          <h3 class="job-title">${esc(job.title)}</h3>
          <div class="job-company">${esc(job.company || "Unknown company")}</div>
        </div>
        <div class="badges">${badges.join("")}</div>
      </div>
      <div class="job-meta">${meta
        .map((item) => `<span class="meta-pill">${esc(item)}</span>`)
        .join("")}</div>
      <p class="job-desc">${esc((job.description || "").slice(0, 260))}</p>
      <p class="why">${esc(job.kenya_reason || "Eligibility not clearly stated.")}</p>
      <div class="job-foot">
        <span class="score">Kenya ${esc(job.kenya_score)}/100 · fit ${esc(job.relevance)}/100</span>
        ${
          link
            ? `<a class="apply" href="${esc(link)}" target="_blank" rel="noopener noreferrer">Apply →</a>`
            : `<span class="score">No link</span>`
        }
      </div>
    </article>`;
}

function renderJobs() {
  const jobs = filteredJobs();
  const target = $("#jobs-list");
  if (!jobs.length) {
    target.innerHTML = `<div class="empty">
      <strong>No jobs match these filters.</strong><br />
      Try clearing “New only”, switching eligibility, or running a fresh scan.
    </div>`;
    return;
  }
  target.innerHTML = jobs.map(jobCard).join("");
}

function typeLabel(typeId) {
  const item = (state.shortlist?.taxonomy || []).find((entry) => entry.id === typeId);
  return item?.label || typeId;
}

function kenyaSiteLabel(value) {
  return {
    eligible: "Kenya eligible",
    likely: "Kenya likely",
    unclear: "Verify Kenya",
    restricted: "Restricted",
  }[value] || value || "Verify Kenya";
}

function shortlistCard(site) {
  const types = site.annotation_types || [];
  const chips = types
    .map((typeId) => `<span class="coverage-chip on">${esc(typeLabel(typeId))}</span>`)
    .join("");
  const quality = Number(site.quality) || 0;
  const qualityClass = quality >= 90 ? "quality-high" : quality >= 85 ? "quality-mid" : "quality-low";
  return `
    <article class="shortlist-card">
      <div class="shortlist-top">
        <div class="shortlist-rank">${String(site.rank || 0).padStart(2, "0")}</div>
        <div class="shortlist-title-wrap">
          <h3>${esc(site.name)}</h3>
          <p class="shortlist-type">${esc(site.type)}</p>
        </div>
        <div class="shortlist-quality ${qualityClass}">
          <strong>${esc(quality)}</strong>
          <span>quality</span>
        </div>
      </div>
      <div class="shortlist-badges">
        <span class="badge ${platformClass(site.kenya)}">${esc(kenyaSiteLabel(site.kenya))}</span>
        <span class="badge coverage">${types.length}/6 types</span>
      </div>
      <p class="shortlist-why">${esc(site.why)}</p>
      <div class="coverage-chips">${chips}</div>
      <p class="shortlist-pay">💰 ${esc(site.pay)}</p>
      <p class="shortlist-kenya">${esc(site.kenya_note)}</p>
      ${site.caveat ? `<p class="shortlist-caveat">⚠ ${esc(site.caveat)}</p>` : ""}
      <div class="job-foot">
        <a class="apply" href="${esc(site.apply_url || site.url)}" target="_blank" rel="noopener noreferrer">Open site →</a>
        ${
          site.evidence
            ? `<a class="evidence" href="${esc(site.evidence)}" target="_blank" rel="noopener noreferrer">evidence</a>`
            : ""
        }
      </div>
    </article>`;
}

function renderShortlist() {
  const data = state.shortlist;
  const target = $("#shortlist-list");
  if (!target) return;
  if (!data || !(data.sites || []).length) {
    target.innerHTML = `<div class="empty">No shortlist data yet. Run a scan or <code>reclassify</code>.</div>`;
    return;
  }

  const sites = data.sites || [];
  const taxonomy = data.taxonomy || [];
  const counts = Object.fromEntries(
    taxonomy.map((item) => [
      item.id,
      sites.filter((site) => (site.annotation_types || []).includes(item.id)).length,
    ])
  );

  const copy = $("#shortlist-copy");
  if (copy && data.criteria) copy.textContent = data.criteria;
  const updated = $("#shortlist-updated");
  if (updated) {
    updated.textContent = data.generated_at
      ? `Curated ${data.generated_at} · ${sites.length} sites`
      : `${sites.length} sites`;
  }

  const strip = $("#type-strip");
  if (strip) {
    strip.innerHTML = taxonomy
      .map(
        (item) =>
          `<span class="coverage-chip on">${esc(item.label)} <b>${counts[item.id] || 0}/${sites.length}</b></span>`
      )
      .join("");
  }

  target.innerHTML = sites.map(shortlistCard).join("");
}

function renderPlatforms() {
  const verified = state.meta?.platforms_verified;
  const verifiedLabel = $("#platform-verified");
  if (verifiedLabel) {
    verifiedLabel.textContent = verified
      ? `Curated · Kenya status checked ${new Date(`${verified}T00:00:00`).toLocaleDateString(undefined, {
          day: "numeric",
          month: "short",
          year: "numeric",
        })}`
      : "Curated · verify status before applying";
  }

  let platforms = state.platforms;
  if (state.platformFilter !== "all") {
    platforms = platforms.filter((platform) => {
      if (state.platformFilter === "eligible") {
        return ["eligible", "yes"].includes(platform.kenya);
      }
      return platform.kenya === state.platformFilter;
    });
  }
  const target = $("#platforms-list");
  if (!platforms.length) {
    target.innerHTML = `<div class="empty">No platforms match this filter.</div>`;
    return;
  }
  target.innerHTML = platforms
    .map(
      (platform) => `
      <article class="platform-card">
        <div class="platform-top">
          <h3>${esc(platform.name)}</h3>
          <span class="badge ${platformClass(platform.kenya)}">${esc(platform.kenya)}</span>
        </div>
        <p class="focus">${esc(platform.focus || "")}</p>
        <p class="pay">${esc(platform.pay || "Pay varies")}</p>
        <p class="note">${esc(platform.notes || "")}</p>
        <p class="note"><strong>Kenya:</strong> ${esc(platform.kenya_note || "")}</p>
        <div class="job-foot">
          <a class="apply" href="${esc(platform.url)}" target="_blank" rel="noopener noreferrer">Open platform →</a>
          ${
            platform.evidence
              ? `<a class="evidence" href="${esc(platform.evidence)}" target="_blank" rel="noopener noreferrer">source</a>`
              : ""
          }
        </div>
      </article>`
    )
    .join("");
}

function applyStateToControls() {
  $("#search").value = state.query;
  $("#source").value = state.source;
  $("#category").value = state.category;
  $("#eligibility").value = state.eligibility;
  $("#sort").value = state.sort;
  $("#newOnly").checked = state.newOnly;
}

function resetFilters() {
  state.query = "";
  state.source = "";
  state.category = "";
  state.eligibility = "";
  state.newOnly = false;
  state.sort = "newest";
  applyStateToControls();
  renderJobs();
}

function setPreset(preset) {
  if (preset === "new-kenya") {
    state.newOnly = true;
    state.eligibility = "kenya";
    state.category = "";
    state.sort = "fit";
  } else if (preset === "all") {
    resetFilters();
    return;
  }
  applyStateToControls();
  renderJobs();
}

function bind() {
  $("#search").addEventListener("input", (event) => {
    state.query = event.target.value;
    renderJobs();
  });
  $("#source").addEventListener("change", (event) => {
    state.source = event.target.value;
    renderJobs();
  });
  $("#category").addEventListener("change", (event) => {
    state.category = event.target.value;
    renderJobs();
  });
  $("#eligibility").addEventListener("change", (event) => {
    state.eligibility = event.target.value;
    renderJobs();
  });
  $("#sort").addEventListener("change", (event) => {
    state.sort = event.target.value;
    renderJobs();
  });
  $("#newOnly").addEventListener("change", (event) => {
    state.newOnly = event.target.checked;
    renderJobs();
  });
  $$("[data-preset]").forEach((button) =>
    button.addEventListener("click", () => setPreset(button.dataset.preset))
  );
  $$("[data-chip]").forEach((button) =>
    button.addEventListener("click", () => {
      const chip = button.dataset.chip;
      if (chip === "reset") return resetFilters();
      if (chip === "new-kenya") return setPreset("new-kenya");
      state.category = chip;
      state.newOnly = false;
      state.eligibility = "";
      applyStateToControls();
      renderJobs();
    })
  );
  $$("[data-platform-filter]").forEach((button) =>
    button.addEventListener("click", () => {
      state.platformFilter = button.dataset.platformFilter;
      $$("[data-platform-filter]").forEach((item) => item.classList.toggle("active", item === button));
      renderPlatforms();
    })
  );
}

async function load() {
  try {
    const [jobsResponse, platformsResponse, shortlistResponse] = await Promise.all([
      fetch("data/jobs.json", { cache: "no-store" }),
      fetch("data/platforms.json", { cache: "no-store" }),
      fetch("data/shortlist.json", { cache: "no-store" }),
    ]);
    if (!jobsResponse.ok) throw new Error(`jobs.json: ${jobsResponse.status}`);
    if (!platformsResponse.ok) throw new Error(`platforms.json: ${platformsResponse.status}`);
    if (!shortlistResponse.ok) throw new Error(`shortlist.json: ${shortlistResponse.status}`);
    const jobsData = await jobsResponse.json();
    const platformsData = await platformsResponse.json();
    const shortlistData = await shortlistResponse.json();
    state.jobs = jobsData.jobs || [];
    state.meta = jobsData.meta || platformsData.meta || null;
    state.platforms = platformsData.platforms || [];
    state.shortlist = shortlistData;
    populateSources();
    renderStats();
    renderUpdated();
    renderShortlist();
    renderJobs();
    renderPlatforms();
  } catch (error) {
    $("#jobs-list").innerHTML = `<div class="empty">
      <strong>No dashboard data yet.</strong><br />
      Run <code>python -m annotation_radar scan</code> from the project folder, then refresh.
      <br /><small>${esc(error.message)}</small>
    </div>`;
    $("#updated").textContent = "Data not generated";
  }
}

bind();
applyStateToControls();
load();
