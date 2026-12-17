const I18N = {
  ar: {
    subtitle: "غرفة تحكم فريق الإنتاج الذكي V1.0",
    grp_mgmt: "الإدارة",
    grp_prod: "الإنتاج",
    grp_ops: "التشغيل",
    pg_executive: "لوحة القيادة التنفيذية",
    pg_ai_team: "فريق الوكلاء العشرة",
    pg_director: "مساحة المخرج",
    pg_projects: "المشاريع",
    pg_storyboard: "اللوحة القصصية",
    pg_scene_manager: "إدارة المشاهد",
    pg_character: "استوديو الشخصيات",
    pg_animation: "استوديو التحريك",
    pg_environment: "استوديو البيئات",
    pg_cinematography: "التصوير والكاميرا",
    pg_vfx: "استوديو المؤثرات VFX",
    pg_render_farm: "مزرعة الرندر",
    pg_video_editor: "محرر الفيديو",
    pg_qc: "فحص الجودة QC",
    pg_assets: "مكتبة الأصول",
    pg_models: "مدير النماذج",
    pg_skills: "مكتبة المهارات",
    pg_engines: "تكاملات المحركات",
    pg_evolution: "مركز التطوير الذاتي",
    pg_health: "صحة النظام والموارد",
    pg_logs: "السجلات والتدقيق",
    pg_settings: "الإعدادات",
    btn_create_prod: "+ إنشاء إنتاج",
    modal_create_title: "إنشاء إنتاج جديد (Create Production)",
    lbl_title: "عنوان الإنتاج",
    lbl_brief: "الملخص الإبداعي",
    lbl_stage_mode: "وضع المرحلة",
    btn_cancel: "إلغاء",
    btn_submit_create: "إنشاء الإنتاج",
  },
  en: {
    subtitle: "AI Production Team Control Room V1.0",
    grp_mgmt: "Management",
    grp_prod: "Production",
    grp_ops: "Operations",
    pg_executive: "Executive Dashboard",
    pg_ai_team: "AI Team (10 Agents)",
    pg_director: "Director Workspace",
    pg_projects: "Projects",
    pg_storyboard: "Storyboard",
    pg_scene_manager: "Scene Manager",
    pg_character: "Character Studio",
    pg_animation: "Animation Studio",
    pg_environment: "Environment Studio",
    pg_cinematography: "Cinematography",
    pg_vfx: "VFX Studio",
    pg_render_farm: "Render Farm",
    pg_video_editor: "Video Editor",
    pg_qc: "Quality Control",
    pg_assets: "Asset Library",
    pg_models: "Model Manager",
    pg_skills: "Skills Library",
    pg_engines: "Engine Integrations",
    pg_evolution: "Evolution Center",
    pg_health: "System Health",
    pg_logs: "Logs",
    pg_settings: "Settings",
    btn_create_prod: "+ Create Production",
    modal_create_title: "Create New Production",
    lbl_title: "Production Title",
    lbl_brief: "Creative Brief",
    lbl_stage_mode: "Stage Mode",
    btn_cancel: "Cancel",
    btn_submit_create: "Create Production",
  },
};

const state = {
  lang: localStorage.getItem("row_lang") || "ar",
  page: localStorage.getItem("row_page") || "executive",
  selectedProjectId: localStorage.getItem("row_project_id") || null,
  overview: null,
  productions: [],
  models: [],
  engines: null,
  skills: [],
  evolution: null,
  assets: [],
  quality: { reports: [], repair_tickets: [] },
  logs: [],
};

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function fileUrl(p) {
  return p ? `/api/file?path=${encodeURIComponent(p)}` : "";
}

function statusBadge(st) {
  const s = String(st || "idle").toLowerCase();
  if (["completed", "approved", "functional", "passed", "pass", "running", "healthy", "ready_for_review"].includes(s)) {
    return `<span class="badge badge-ok">${esc(st)}</span>`;
  }
  if (["partial", "paused", "queued", "pending", "deferred", "pending_owner_review", "installed untested", "created"].includes(s)) {
    return `<span class="badge badge-warn">${esc(st)}</span>`;
  }
  if (["failed", "rejected", "blocked", "needs_review", "stopped", "fail"].includes(s)) {
    return `<span class="badge badge-err">${esc(st)}</span>`;
  }
  return `<span class="badge badge-muted">${esc(st)}</span>`;
}

function showToast(msg) {
  const el = document.getElementById("toast-bar");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.add("hidden"), 4500);
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === "ar" ? "rtl" : "ltr";
  document.getElementById("lang-toggle").textContent = state.lang === "ar" ? "EN" : "عربي";
  const dict = I18N[state.lang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  const activeNav = document.querySelector(`.nav-item[data-page="${state.page}"]`);
  if (activeNav) document.getElementById("page-title").textContent = activeNav.textContent;
}

async function loadAllData() {
  const [ov, prods, models, engines, skills, evol, assets, quality, logs] = await Promise.all([
    api("/api/overview"),
    api("/api/productions"),
    api("/api/models"),
    api("/api/engines"),
    api("/api/skills"),
    api("/api/evolution"),
    api("/api/assets"),
    api("/api/quality"),
    api("/api/logs?limit=150"),
  ]);
  state.overview = ov;
  state.productions = prods.productions || [];
  state.models = models.models || [];
  state.engines = engines;
  state.skills = skills.skills || [];
  state.evolution = evol;
  state.assets = assets.assets || [];
  state.quality = quality;
  state.logs = logs.events || [];

  if (!state.selectedProjectId && state.productions.length) {
    state.selectedProjectId = state.productions[0].project_id;
  }
  const modeSel = document.getElementById("resource-mode-select");
  if (ov.resources?.active_mode) modeSel.value = ov.resources.active_mode;

  renderTelemetryPills(ov.resources);
  renderCurrentPage();
}

function renderTelemetryPills(res) {
  if (!res) return;
  const gpu = res.gpu || {};
  const pills = [
    `RAM <strong>${res.ram_load_pct}%</strong> (${Math.round(res.ram_free_mb)}MB free)`,
    gpu.available
      ? `GPU <strong>${Math.round(gpu.vram_used_mb)}/${Math.round(gpu.vram_total_mb)}MB</strong> (${gpu.temperature_c}°C)`
      : `GPU <strong>N/A</strong>`,
    `Disk <strong>${res.disk_free_gb}GB</strong>`,
  ];
  document.getElementById("telemetry-pills").innerHTML = pills.map((p) => `<div class="pill">${p}</div>`).join("");
}

function activeProduction() {
  return state.productions.find((p) => p.project_id === state.selectedProjectId) || state.productions[0] || null;
}

async function runAction(projectId, action, payload = {}) {
  try {
    const out = await api(`/api/productions/${encodeURIComponent(projectId)}/${action}`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showToast(`${action.toUpperCase()} executed on ${projectId}`);
    await loadAllData();
    return out;
  } catch (err) {
    showToast(`Action ${action} error: ${err.message}`);
  }
}

function renderProductionControls(prod) {
  if (!prod) return `<div class="notice-box">لا يوجد مشروع إنتاج نشط بعد — استخدم "+ إنشاء إنتاج" لبدء إنتاج جديد.</div>`;
  const pid = esc(prod.project_id);
  const firstTask = (prod.tasks || [])[0]?.task_id || "";
  return `
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <div>
          <h3 style="margin:0">${esc(prod.title)} <span style="color:var(--muted);font-size:12px">(${pid})</span></h3>
          <div class="kpi-sub">Mode: ${esc(prod.stage_mode)} | Status: ${statusBadge(prod.status)} | Owner Approval: ${statusBadge(prod.human_approval_status)}</div>
        </div>
        <select onchange="selectProject(this.value)" class="select-compact">
          ${state.productions.map((p) => `<option value="${esc(p.project_id)}" ${p.project_id === prod.project_id ? "selected" : ""}>${esc(p.project_id)} — ${esc(p.status)}</option>`).join("")}
        </select>
      </div>
      <div class="controls-row">
        <button class="btn-primary" data-ctl="start" onclick="runAction('${pid}','start')">Start</button>
        <button class="btn-outline" data-ctl="pause" onclick="runAction('${pid}','pause')">Pause</button>
        <button class="btn-outline" data-ctl="resume" onclick="runAction('${pid}','resume')">Resume</button>
        <button class="btn-danger" data-ctl="stop" onclick="runAction('${pid}','stop')">Stop</button>
        <button class="btn-outline" data-ctl="retry" onclick="runAction('${pid}','retry')">Retry</button>
        <button class="btn-outline" data-ctl="review" onclick="runAction('${pid}','review')">Review</button>
        <button class="btn-ok" data-ctl="approve" onclick="runAction('${pid}','approve',{reviewer:'owner',notes:'Approved via Control Room'})">Approve</button>
        <button class="btn-danger" data-ctl="reject" onclick="runAction('${pid}','reject',{reason:'Requested creative revision via Control Room'})">Reject</button>
        <button class="btn-outline" data-ctl="regenerate" onclick="runAction('${pid}','regenerate',{task_id:'${esc(firstTask)}'})">Regenerate</button>
        <button class="btn-primary" data-ctl="export" onclick="runAction('${pid}','export')">Export</button>
      </div>
    </div>
  `;
}

window.selectProject = (pid) => {
  state.selectedProjectId = pid;
  localStorage.setItem("row_project_id", pid);
  renderCurrentPage();
};
window.runAction = runAction;

function renderAgentCard(a) {
  const name = state.lang === "ar" ? `${a.name_ar} (${a.name_en})` : `${a.name_en} (${a.name_ar})`;
  return `
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:start;gap:8px">
        <div>
          <h3 style="margin:0">${esc(name)}</h3>
          <div class="kpi-sub">v${esc(a.version)} · ${esc(a.resource_class)} · Test: ${esc(a.repeatable_test_id)}</div>
        </div>
        ${statusBadge(a.live_status)}
      </div>
      <p style="font-size:12.5px;color:var(--muted);margin:8px 0">${esc(a.specialty)}</p>
      <div class="progress-bar"><div class="progress-fill" style="width:${a.progress_pct}%"></div></div>
      <div style="font-size:12px;display:grid;grid-template-columns:1fr 1fr;gap:4px">
        <div>Task: <strong>${esc(a.current_task_id || "—")}</strong></div>
        <div>Progress: <strong>${a.progress_pct}%</strong></div>
        <div>Model: <strong>${esc(a.model_active || "—")}</strong></div>
        <div>Tool: <strong>${esc(a.tool_last_used || a.allowed_tools.join(", "))}</strong></div>
        <div>Completed: <strong>${a.completed_tasks}</strong></div>
        <div>Duration: <strong>${a.last_duration_sec}s</strong></div>
      </div>
      ${a.last_error ? `<div class="notice-box" style="margin-top:8px">Error: ${esc(a.last_error.message || JSON.stringify(a.last_error))}</div>` : ""}
    </div>
  `;
}

function renderCurrentPage() {
  const root = document.getElementById("page-content");
  const ov = state.overview;
  if (!ov) return;
  const prod = activeProduction();
  const shared = prod?.shared_memory || {};
  const tasks = prod?.tasks || [];

  switch (state.page) {
    case "executive": {
      const c = ov.counts;
      root.innerHTML = `
        <div class="grid-4">
          <div class="card"><div class="kpi-sub">AI Agents</div><div class="kpi-val">${c.agents}</div><div class="kpi-sub">All schema-validated</div></div>
          <div class="card"><div class="kpi-sub">Tasks Completed</div><div class="kpi-val">${c.tasks_completed} / ${c.tasks_total}</div><div class="kpi-sub">Running: ${c.tasks_running} · Review: ${c.tasks_needs_review}</div></div>
          <div class="card"><div class="kpi-sub">Versioned Assets</div><div class="kpi-val">${c.assets}</div><div class="kpi-sub">SHA256 tracked</div></div>
          <div class="card"><div class="kpi-sub">Effective Resource Mode</div><div class="kpi-val">${esc(ov.effective_profile?.name)}</div><div class="kpi-sub">Active: ${esc(ov.resources?.active_mode)}</div></div>
        </div>
        ${renderProductionControls(prod)}
        <div class="card">
          <h2>سير مهام الإنتاج النشط (Active Production Pipeline)</h2>
          <table>
            <thead><tr><th>Task ID</th><th>Agent</th><th>Shot</th><th>Status</th><th>Attempt</th><th>Tool</th><th>Duration</th></tr></thead>
            <tbody>
              ${tasks.map((t) => `<tr><td>${esc(t.task_id)}</td><td>${esc(t.agent_id)}</td><td>${esc(t.shot_id)}</td><td>${statusBadge(t.status)}</td><td>${t.attempt}</td><td>${esc(t.tool_used || "—")}</td><td>${t.duration_sec}s</td></tr>`).join("") || `<tr><td colspan="7">No tasks yet</td></tr>`}
            </tbody>
          </table>
        </div>
      `;
      break;
    }

    case "ai-team":
      root.innerHTML = `<div class="grid-2">${(ov.agents || []).map(renderAgentCard).join("")}</div>`;
      break;

    case "director": {
      const sl = shared.shotlist;
      root.innerHTML = `
        ${renderProductionControls(prod)}
        <div class="card">
          <h2>مساحة المخرج — السيناريو وقواعد الاستمرارية</h2>
          ${sl ? `
            <p><strong>${esc(sl.title)}</strong> — ${sl.target_spec.width}x${sl.target_spec.height} @ ${sl.target_spec.fps}fps (${sl.target_spec.total_frames} frames, ${sl.target_spec.duration_sec}s)</p>
            <ul>${(sl.continuity_rules || []).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
            <h3>الأصول الناقصة الموثقة بوضوح (Missing Assets)</h3>
            <ul>${(sl.missing_assets || []).map((m) => `<li><strong>${esc(m.name)}:</strong> ${esc(m.role)}</li>`).join("")}</ul>
          ` : `<div class="notice-box">لم يتم تشغيل AI Director بعد على هذا المشروع.</div>`}
        </div>
      `;
      break;
    }

    case "projects":
      root.innerHTML = `
        ${renderProductionControls(prod)}
        <div class="card">
          <h2>جميع المشاريع المخزّنة في قاعدة SQLite</h2>
          <table>
            <thead><tr><th>Project ID</th><th>Title</th><th>Mode</th><th>Status</th><th>Owner Approval</th><th>Created</th></tr></thead>
            <tbody>
              ${state.productions.map((p) => `<tr><td><button class="btn-ghost" onclick="selectProject('${esc(p.project_id)}')">${esc(p.project_id)}</button></td><td>${esc(p.title)}</td><td>${esc(p.stage_mode)}</td><td>${statusBadge(p.status)}</td><td>${statusBadge(p.human_approval_status)}</td><td>${esc(p.created_at)}</td></tr>`).join("")}
            </tbody>
          </table>
        </div>
      `;
      break;

    case "storyboard": {
      const dirTask = tasks.find((t) => t.agent_id === "ai-director");
      const sbPath = dirTask?.outputs?.storyboard_path;
      const shots = shared.shotlist?.shots || [];
      root.innerHTML = `
        <div class="card">
          <h2>اللوحة القصصية للقطات الست (Storyboard & Shot List)</h2>
          ${sbPath ? `<img class="media-img" src="${fileUrl(sbPath)}" alt="Storyboard" />` : `<div class="notice-box">Storyboard pending AI Director execution.</div>`}
        </div>
        <div class="card">
          <table>
            <thead><tr><th>Shot</th><th>Frames</th><th>Duration</th><th>Arabic Direction</th><th>Camera</th><th>Assigned Agents</th></tr></thead>
            <tbody>
              ${shots.map((s) => `<tr><td><strong>${esc(s.shot_id)}</strong></td><td>${s.frame_start}–${s.frame_end}</td><td>${s.duration_sec}s</td><td>${esc(s.title_ar)}</td><td>${esc(s.camera)}</td><td>${esc((s.assigned_agents || []).join(", "))}</td></tr>`).join("")}
            </tbody>
          </table>
        </div>
      `;
      break;
    }

    case "scene-manager": {
      const master = shared.master_blend;
      const env = shared.environment_blend;
      const charW = shared.character_workcopy;
      const anim = shared.animated_blend;
      root.innerHTML = `
        <div class="card">
          <h2>إدارة المشاهد القابلة لإعادة الفتح (Reopenable DCC Scenes)</h2>
          <table>
            <thead><tr><th>Scene Role</th><th>Editable Path</th><th>Status</th></tr></thead>
            <tbody>
              <tr><td>ROW-07 Character Workcopy</td><td><code>${esc(charW || "Not generated yet")}</code></td><td>${charW ? statusBadge("COMPLETED") : statusBadge("PENDING")}</td></tr>
              <tr><td>ROW-07 Animated Rig (720f)</td><td><code>${esc(anim || "Not generated yet")}</code></td><td>${anim ? statusBadge("COMPLETED") : statusBadge("PENDING")}</td></tr>
              <tr><td>Sunset Futuristic City Environment</td><td><code>${esc(env || "Not generated yet")}</code></td><td>${env ? statusBadge("COMPLETED") : statusBadge("PENDING")}</td></tr>
              <tr><td>Master 6-Camera Assembly Scene</td><td><code>${esc(master || "Not generated yet")}</code></td><td>${master ? statusBadge("COMPLETED") : statusBadge("PENDING")}</td></tr>
            </tbody>
          </table>
        </div>
      `;
      break;
    }

    case "character-studio": {
      const t = tasks.find((x) => x.agent_id === "ai-character-artist");
      const rep = shared.character_report;
      root.innerHTML = `
        <div class="grid-2">
          <div class="card">
            <h2>صور المقارنة المرجعية لـ ROW-07</h2>
            ${t?.outputs?.reference_sheet ? `<img class="media-img" src="${fileUrl(t.outputs.reference_sheet)}" alt="ROW-07 Reference Sheet" />` : `<div class="notice-box">Pending AI Character Artist output.</div>`}
          </div>
          <div class="card">
            <h2>تقرير سلامة المجسم والهيكل</h2>
            ${rep ? `<pre class="code-block">${esc(JSON.stringify(rep, null, 2))}</pre>` : `<div class="notice-box">No character integrity report yet.</div>`}
          </div>
        </div>
      `;
      break;
    }

    case "animation-studio": {
      const t = tasks.find((x) => x.agent_id === "ai-animation-engineer");
      root.innerHTML = `
        <div class="card">
          <h2>قياسات التحريك، انزلاق القدم، تداخل الأطراف ومراجعة العينين</h2>
          ${t?.outputs && Object.keys(t.outputs).length ? `<pre class="code-block">${esc(JSON.stringify(t.outputs, null, 2))}</pre>` : `<div class="notice-box">Pending AI Animation Engineer output.</div>`}
        </div>
      `;
      break;
    }

    case "environment-studio": {
      const t = tasks.find((x) => x.agent_id === "ai-environment-artist");
      root.innerHTML = `
        <div class="grid-2">
          <div class="card">
            <h2>مدينة المستقبل عند الغروب (Sunset Futuristic City)</h2>
            ${t?.outputs?.preview_png ? `<img class="media-img" src="${fileUrl(t.outputs.preview_png)}" alt="Sunset City" />` : `<div class="notice-box">Pending AI Environment Artist output.</div>`}
          </div>
          <div class="card">
            <h2>قائمة الأصول واستهلاك الذاكرة</h2>
            ${t?.outputs && Object.keys(t.outputs).length ? `<pre class="code-block">${esc(JSON.stringify(t.outputs, null, 2))}</pre>` : `<div class="notice-box">No environment report yet.</div>`}
          </div>
        </div>
      `;
      break;
    }

    case "cinematography": {
      const t = tasks.find((x) => x.agent_id === "ai-cinematographer");
      const cams = shared.cinematography_vfx_report?.cameras || [];
      root.innerHTML = `
        <div class="card">
          <h2>معاينات استمرارية الضوء واتجاه الكاميرا للقطات الست</h2>
          ${t?.outputs?.continuity_sheet ? `<img class="media-img" src="${fileUrl(t.outputs.continuity_sheet)}" alt="Continuity Sheet" />` : `<div class="notice-box">Pending AI Cinematographer output.</div>`}
        </div>
        <div class="card">
          <h2>مسارات الكاميرا المحفوظة</h2>
          <table>
            <thead><tr><th>Shot</th><th>Frames</th><th>Camera</th><th>Lens</th><th>Movement</th></tr></thead>
            <tbody>${cams.map((c) => `<tr><td>${esc(c.shot_id)}</td><td>${c.frames[0]}–${c.frames[1]}</td><td>${esc(c.camera)}</td><td>${c.lens_mm}mm</td><td>${esc(c.movement)}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;
    }

    case "vfx-studio": {
      const t = tasks.find((x) => x.agent_id === "ai-vfx-artist");
      root.innerHTML = `
        <div class="card">
          <h2>اللقطة الخامسة (Shot 05) — مقارنة قبل الدمج وبعده</h2>
          ${t?.outputs?.comparison_png ? `<img class="media-img" src="${fileUrl(t.outputs.comparison_png)}" alt="VFX Before After" />` : `<div class="notice-box">Pending AI VFX Artist comparison.</div>`}
          ${t?.outputs && Object.keys(t.outputs).length ? `<pre class="code-block" style="margin-top:12px">${esc(JSON.stringify(t.outputs, null, 2))}</pre>` : ""}
        </div>
      `;
      break;
    }

    case "render-farm": {
      const rp = shared.render_proof;
      root.innerHTML = `
        <div class="card">
          <h2>مزرعة الرندر — إثبات الاستئناف دون تكرار الإطارات السليمة</h2>
          ${rp ? `<pre class="code-block">${esc(JSON.stringify(rp, null, 2))}</pre>` : `<div class="notice-box">No render proof recorded yet.</div>`}
        </div>
      `;
      break;
    }

    case "video-editor": {
      const t = tasks.find((x) => x.agent_id === "ai-video-editor");
      const mp4 = shared.final_mp4 || t?.outputs?.horizontal_16x9_mp4;
      root.innerHTML = `
        <div class="card">
          <h2>محرر الفيديو — النسخة النهائية للمراجعة (MP4 H.264/AAC)</h2>
          ${mp4 ? `<video class="media-img" controls src="${fileUrl(mp4)}"></video>` : `<div class="notice-box">Final MP4 not exported yet.</div>`}
          ${t?.outputs && Object.keys(t.outputs).length ? `<pre class="code-block" style="margin-top:12px">${esc(JSON.stringify(t.outputs, null, 2))}</pre>` : ""}
        </div>
      `;
      break;
    }

    case "quality-control": {
      const mqc = shared.master_qc;
      root.innerHTML = `
        <div class="notice-box">فصل صارم: الفحوص الآلية (FFprobe / FFmpeg decode / OpenCV) مستقلة عن الاعتماد الإبداعي البشري للمالك.</div>
        <div class="card">
          <h2>صور مستخرجة من جميع اللقطات بعد الترميز</h2>
          ${mqc?.contact_sheet ? `<img class="media-img" src="${fileUrl(mqc.contact_sheet)}" alt="Decoded Contact Sheet" />` : `<div class="notice-box">No decoded contact sheet yet.</div>`}
        </div>
        <div class="card">
          <h2>تقارير اللقطات وتذاكر الإصلاح</h2>
          <table>
            <thead><tr><th>Report</th><th>Shot</th><th>Frames</th><th>Automated</th><th>Human Approval</th><th>Metrics</th></tr></thead>
            <tbody>${(state.quality.reports || []).map((r) => `<tr><td>${esc(r.report_id)}</td><td>${esc(r.shot_id)}</td><td>${r.frame_range.start}–${r.frame_range.end}</td><td>${statusBadge(r.automated_status)}</td><td>${statusBadge(r.human_approval_status)}</td><td><code>${esc(JSON.stringify(r.metrics))}</code></td></tr>`).join("")}</tbody>
          </table>
          <h3 style="margin-top:14px">تذاكر الإصلاح (Repair Tickets)</h3>
          <pre class="code-block">${esc(JSON.stringify(state.quality.repair_tickets || [], null, 2))}</pre>
        </div>
      `;
      break;
    }

    case "asset-library":
      root.innerHTML = `
        <div class="card">
          <h2>مكتبة الأصول بإصداراتها وبصماتها (Versioned SHA256 Assets)</h2>
          <table>
            <thead><tr><th>Version ID</th><th>Project</th><th>Kind</th><th>Agent</th><th>SHA256</th><th>Path</th></tr></thead>
            <tbody>${state.assets.map((a) => `<tr><td><strong>${esc(a.asset_version_id)}</strong></td><td>${esc(a.project_id)}</td><td>${esc(a.kind)}</td><td>${esc(a.created_by_agent)}</td><td><code>${esc(a.sha256.slice(0, 14))}…</code></td><td><code>${esc(a.path)}</code></td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;

    case "model-manager":
      root.innerHTML = `
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <h2>مدير النماذج (Local-First Model Router — 13 Capabilities)</h2>
            <button class="btn-outline" onclick="unloadModels()">Unload Unused Models</button>
          </div>
          <table>
            <thead><tr><th>Model</th><th>Capability</th><th>Status</th><th>VRAM (MB)</th><th>License & Honest Availability</th></tr></thead>
            <tbody>${state.models.map((m) => `<tr><td><strong>${esc(m.name)}</strong></td><td><code>${esc(m.capability)}</code></td><td>${statusBadge(m.status)}</td><td>${m.estimated_vram_mb}</td><td>${esc(m.license)}<br><span class="kpi-sub">${esc(m.notes)}</span></td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;

    case "skills-library":
      root.innerHTML = `
        <div class="card">
          <h2>مكتبة المهارات المفحوصة (${state.skills.length})</h2>
          <table>
            <thead><tr><th>Skill ID</th><th>Source</th><th>Description</th></tr></thead>
            <tbody>${state.skills.map((s) => `<tr><td><strong>${esc(s.skill_id)}</strong></td><td>${esc(s.source)}</td><td>${esc(s.description)}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;

    case "engine-integrations": {
      const engs = state.engines?.engines || [];
      root.innerHTML = `
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <h2>تكاملات المحركات والبرمجيات (${engs.length})</h2>
            <button class="btn-outline" onclick="reprobeEngines()">Re-run Live Probes</button>
          </div>
          <table>
            <thead><tr><th>Engine</th><th>Group</th><th>Status</th><th>Version</th><th>Result / Blocker</th></tr></thead>
            <tbody>${engs.map((e) => `<tr><td><strong>${esc(e.name)}</strong></td><td>${esc(e.group)}</td><td>${statusBadge(e.status)}</td><td>${esc(e.version || "—")}</td><td>${esc(e.result)}${e.blocker ? `<div class="kpi-sub" style="color:#fca5a5">Blocker: ${esc(e.blocker)}</div>` : ""}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;
    }

    case "evolution-center":
      root.innerHTML = `
        <div class="notice-box">${esc(state.evolution?.learning_mode_note || "Solution Retrieval Only — NOT Neural Model Retraining")}</div>
        <div class="card">
          <h2>ROW Production Evolution Engine</h2>
          <table>
            <thead><tr><th>ID</th><th>Type</th><th>Category</th><th>Status</th><th>Summary</th></tr></thead>
            <tbody>${(state.evolution?.records || []).map((r) => `<tr><td><code>${esc(r.record_id)}</code></td><td>${esc(r.record_type)}</td><td>${esc(r.category)}</td><td>${statusBadge(r.status)}</td><td>${esc(r.summary)}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;

    case "system-health":
      root.innerHTML = `
        <div class="grid-2">
          <div class="card">
            <h2>مراقبة موارد الجهاز الحيّة</h2>
            <pre class="code-block">${esc(JSON.stringify(ov.resources, null, 2))}</pre>
          </div>
          <div class="card">
            <h2>ملفات أوضاع الموارد (ECO / BALANCED / PERFORMANCE / CINEMATIC / AUTO)</h2>
            <pre class="code-block">${esc(JSON.stringify(ov.resource_profiles, null, 2))}</pre>
          </div>
        </div>
      `;
      break;

    case "logs":
      root.innerHTML = `
        <div class="card">
          <h2>سجل الأحداث والتدقيق الدائم (Audit & Event Stream)</h2>
          <table>
            <thead><tr><th>Time</th><th>Event</th><th>Project</th><th>Agent</th><th>Details</th></tr></thead>
            <tbody>${state.logs.map((ev) => `<tr><td>${esc(ev.timestamp)}</td><td><code>${esc(ev.event_type)}</code></td><td>${esc(ev.project_id || "—")}</td><td>${esc(ev.agent_id || "—")}</td><td><code>${esc(JSON.stringify(ev.payload).slice(0, 140))}</code></td></tr>`).join("")}</tbody>
          </table>
        </div>
      `;
      break;

    case "settings":
      root.innerHTML = `
        <div class="card">
          <h2>إعدادات غرفة التحكم والربط المحلي</h2>
          <p>Binding: <code>127.0.0.1:8820</code> (Loopback Only — Isolated from ROW MOTION 8808 and ROW GEN Production 8810).</p>
          <p>Shared Heavy GPU Lock: <code>${esc(ov.resources?.heavy_lock_path)}</code></p>
          <p>Auto-Retry Policy: Maximum <strong>2 automatic retries</strong> before escalating to human review.</p>
          <p>Commercial & Creative Gate: Automatic builds produce <strong>review editions</strong> without granting human approval.</p>
        </div>
      `;
      break;
  }
}

window.unloadModels = async () => {
  const res = await api("/api/models/unload", { method: "POST" });
  showToast(`Evicted unused models: ${res.evicted.length}`);
  await loadAllData();
};

window.reprobeEngines = async () => {
  showToast("Running live engine probes...");
  await api("/api/engines/probe", { method: "POST" });
  await loadAllData();
};

// Navigation bindings
document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.page = btn.getAttribute("data-page");
    localStorage.setItem("row_page", state.page);
    document.getElementById("page-title").textContent = btn.textContent;
    document.getElementById("sidebar").classList.remove("open");
    renderCurrentPage();
  });
});

document.getElementById("lang-toggle").addEventListener("click", () => {
  state.lang = state.lang === "ar" ? "en" : "ar";
  localStorage.setItem("row_lang", state.lang);
  applyLanguage();
  renderCurrentPage();
});

document.getElementById("menu-toggle").addEventListener("click", () => {
  document.getElementById("sidebar").classList.toggle("open");
});

document.getElementById("resource-mode-select").addEventListener("change", async (e) => {
  await api("/api/resources/mode", { method: "POST", body: JSON.stringify({ mode: e.target.value }) });
  showToast(`Resource profile switched to ${e.target.value}`);
  await loadAllData();
});

// Create Production Modal
const modal = document.getElementById("create-modal");
document.getElementById("btn-open-create").addEventListener("click", () => modal.classList.remove("hidden"));
document.getElementById("close-create-modal").addEventListener("click", () => modal.classList.add("hidden"));
document.getElementById("cancel-create-modal").addEventListener("click", () => modal.classList.add("hidden"));
document.getElementById("create-prod-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const res = await api("/api/productions", {
      method: "POST",
      body: JSON.stringify({
        title: document.getElementById("inp-title").value,
        brief: document.getElementById("inp-brief").value,
        stage_mode: document.getElementById("inp-stage-mode").value,
      }),
    });
    modal.classList.add("hidden");
    state.selectedProjectId = res.project.project_id;
    localStorage.setItem("row_project_id", state.selectedProjectId);
    showToast(`Created production ${res.project.project_id}`);
    await loadAllData();
  } catch (err) {
    showToast(`Create failed: ${err.message}`);
  }
});

// Restore saved page tab
const savedNav = document.querySelector(`.nav-item[data-page="${state.page}"]`);
if (savedNav) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
  savedNav.classList.add("active");
}
applyLanguage();
loadAllData();

// Live SSE stream
try {
  const es = new EventSource("/api/events/stream");
  es.onmessage = () => { loadAllData().catch(() => {}); };
  es.onerror = () => {
    const b = document.getElementById("sse-badge");
    b.textContent = "POLL";
    b.className = "badge badge-warn";
  };
} catch (_) {}
setInterval(() => loadAllData().catch(() => {}), 8000);
