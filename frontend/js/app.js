/* ────────────────────────────────────────────────────────
   app.js  –  AI 비건 브레드 Agent SPA 메인 스크립트
   ──────────────────────────────────────────────────────── */

const API = 'http://localhost:8000';
let charts = {};
let allIngredients = [];
let currentRecipeBlend = {};

// ── Status badge helper ──────────────────────────────────
function statusBadge(status) {
  const map = {
    approved:     ['badge-green',  '✅ 승인'],
    draft:        ['badge-gray',   '📝 초안'],
    testing:      ['badge-amber',  '🧪 테스트'],
    ai_generated: ['badge-blue',   '🤖 AI 생성'],
    completed:    ['badge-green',  '✅ 완료'],
    in_progress:  ['badge-blue',   '⏳ 진행 중'],
    pending:      ['badge-amber',  '📩 대기'],
  };
  const [cls, label] = map[status] || ['badge-gray', status];
  return `<span class="badge ${cls}">${label}</span>`;
}

// ── Toast ─────────────────────────────────────────────────
function showToast(msg, type = 'success') {
  const tc = document.getElementById('toast-container');
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `<span>${type === 'success' ? '✅' : '❌'}</span><span>${msg}</span>`;
  tc.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

// ── Modal helpers ─────────────────────────────────────────
function showModal(id)  { document.getElementById(id).classList.add('show'); }
function closeModal(id) { document.getElementById(id).classList.remove('show'); }
window.addEventListener('click', e => {
  document.querySelectorAll('.modal-backdrop.show').forEach(m => {
    if (e.target === m) m.classList.remove('show');
  });
});

// ── Navigation ─────────────────────────────────────────────
const PAGE_META = {
  dashboard:   { title: '📊 대시보드',         desc: '비건 브레드 AI Agent 종합 현황' },
  optimize:    { title: '⚡ 배합비 최적화',     desc: '규칙 기반 시뮬레이션으로 최적 배합비 탐색' },
  recipe:      { title: '🤖 레시피 Agent',      desc: '목표 영양값 기반 AI 레시피 자동 생성' },
  nutrition:   { title: '🧬 영양성분 분석',     desc: '배합비 기반 영양 계산 및 상관관계 분석' },
  process:     { title: '🏭 제조공정 AI',       desc: '14단계 제조공정 단계별 AI 추천' },
  ingredients: { title: '🥣 원재료 DB',         desc: '비건 브레드 원재료 영양정보 데이터베이스' },
  recipes:     { title: '📋 레시피 목록',       desc: '생성된 레시피 목록 및 상태 관리' },
  clients:     { title: '👥 고객 요청 관리',    desc: '고객사별 맞춤 배합 레시피 요청 관리' },
};

function navigate(page) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));

  document.getElementById(`page-${page}`).classList.add('active');
  document.getElementById(`nav-${page}`)?.classList.add('active');

  const meta = PAGE_META[page] || {};
  document.getElementById('page-title').textContent = meta.title || page;
  document.getElementById('page-desc').textContent  = meta.desc  || '';

  // Lazy load page data
  const loaders = {
    dashboard:   loadDashboard,
    ingredients: loadIngredients,
    recipes:     loadRecipesList,
    clients:     loadClients,
    nutrition:   loadNutritionSelects,
    process:     loadProcessSelects,
  };
  loaders[page]?.();
}

function refreshCurrentPage() {
  const active = document.querySelector('.page.active');
  if (active) navigate(active.id.replace('page-', ''));
}

// ── Server status check ───────────────────────────────────
async function checkServer() {
  try {
    const r = await fetch(`${API}/health`);
    const dot  = document.getElementById('server-dot');
    const text = document.getElementById('server-status-text');
    if (r.ok) {
      dot.style.background = '#10b981';
      dot.style.boxShadow  = '0 0 6px #10b981';
      text.textContent = '서버 연결됨';
    } else throw new Error();
  } catch {
    const dot  = document.getElementById('server-dot');
    const text = document.getElementById('server-status-text');
    dot.style.background = '#ef4444';
    dot.style.boxShadow  = '0 0 6px #ef4444';
    text.textContent = '서버 오프라인';
  }
}

// ══════════════════════════════════════════════════════════
//  DASHBOARD
// ══════════════════════════════════════════════════════════
async function loadDashboard() {
  try {
    const data = await fetch(`${API}/dashboard/stats`).then(r => r.json());
    const s = data.summary;

    document.getElementById('stat-recipes').textContent      = s.total_recipes;
    document.getElementById('stat-approved').textContent     = s.approved_recipes;
    document.getElementById('stat-ingredients').textContent  = s.total_ingredients;
    document.getElementById('stat-clients').textContent      = s.total_clients;
    document.getElementById('stat-experiments').textContent  = s.total_experiments;
    document.getElementById('stat-confidence').textContent   = (s.avg_confidence * 100).toFixed(0) + '%';
    document.getElementById('pending-badge').textContent     = s.pending_clients;

    renderRecentRecipes(data.recent_recipes);
    renderCategoryChart(data.ingredient_categories);
    renderStatusChart(data.recipe_status_dist);
    renderNutritionRadar(data.avg_nutrition);
    await renderLeadTimeChart();
  } catch(e) {
    console.error('Dashboard error:', e);
    showToast('대시보드 데이터 로드 실패', 'error');
  }
}

function renderRecentRecipes(recipes) {
  const tbody = document.getElementById('recent-recipes-body');
  if (!recipes?.length) {
    tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted)">데이터 없음</td></tr>';
    return;
  }
  tbody.innerHTML = recipes.map(r => `
    <tr>
      <td><strong>${r.name}</strong></td>
      <td>${statusBadge(r.status)}</td>
      <td>
        <div class="confidence-bar">
          <div class="confidence-track"><div class="confidence-fill" style="width:${(r.confidence_score||0)*100}%"></div></div>
          <span class="confidence-val">${((r.confidence_score||0)*100).toFixed(0)}%</span>
        </div>
      </td>
      <td><span style="color:var(--amber-400)">${r.predicted_lead_time_days || '-'}일</span></td>
      <td style="color:var(--text-muted)">${(r.created_at||'').slice(0,10)}</td>
    </tr>
  `).join('');
}

function renderCategoryChart(cats) {
  const ctx = document.getElementById('chart-category').getContext('2d');
  if (charts.category) charts.category.destroy();
  const colors = ['#10b981','#34d399','#6ee7b7','#a7f3d0','#6366f1','#818cf8','#a78bfa','#f59e0b','#fbbf24','#f97316'];
  charts.category = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: cats.map(c => c.category),
      datasets: [{ data: cats.map(c => c.cnt), backgroundColor: colors, borderWidth: 2, borderColor: 'rgba(255,255,255,0.05)' }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { position: 'right', labels: { color: '#94a3b8', font: { size: 11 }, padding: 8 } }
      }
    }
  });
}

function renderStatusChart(statuses) {
  const ctx = document.getElementById('chart-status').getContext('2d');
  if (charts.status) charts.status.destroy();
  const colorMap = { approved:'#10b981', draft:'#6b7280', testing:'#f59e0b', ai_generated:'#6366f1', completed:'#34d399' };
  charts.status = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: statuses.map(s => s.status),
      datasets: [{ data: statuses.map(s => s.cnt), backgroundColor: statuses.map(s => colorMap[s.status]||'#6b7280'), borderRadius: 6 }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#94a3b8', font:{size:11} }, grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { ticks: { color: '#94a3b8', font:{size:11} }, grid: { color: 'rgba(255,255,255,0.04)' } }
      }
    }
  });
}

function renderNutritionRadar(avg) {
  const ctx = document.getElementById('chart-nutrition-radar').getContext('2d');
  if (charts.radar) charts.radar.destroy();
  charts.radar = new Chart(ctx, {
    type: 'radar',
    data: {
      labels: ['단백질', '지방', '탄수화물', '식이섬유', '칼로리/10'],
      datasets: [{
        label: '평균 영양 프로파일',
        data: [avg.protein, avg.fat, avg.carbs, avg.fiber, avg.calories/10],
        backgroundColor: 'rgba(16,185,129,0.15)',
        borderColor: '#10b981',
        pointBackgroundColor: '#10b981',
        borderWidth: 2,
      }, {
        label: '권장 기준',
        data: [12, 8, 60, 8, 28],
        backgroundColor: 'rgba(99,102,241,0.1)',
        borderColor: '#6366f1',
        pointBackgroundColor: '#6366f1',
        borderWidth: 2, borderDash: [5,5],
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: '#94a3b8', font:{size:11} } } },
      scales: { r: { ticks: { color:'#475569', backdropColor:'transparent', font:{size:9} }, grid: { color:'rgba(255,255,255,0.06)' }, pointLabels: { color:'#94a3b8', font:{size:11} } } }
    }
  });
}

async function renderLeadTimeChart() {
  const ctx = document.getElementById('chart-leadtime').getContext('2d');
  if (charts.leadtime) charts.leadtime.destroy();
  const data = await fetch(`${API}/dashboard/leadtime-chart`).then(r => r.json());
  charts.leadtime = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.map(d => d.name.length > 12 ? d.name.slice(0,12)+'…' : d.name),
      datasets: [{
        label: '리드타임 (일)',
        data: data.map(d => d.predicted_lead_time_days),
        backgroundColor: 'rgba(251,191,36,0.7)',
        borderColor: '#fbbf24',
        borderRadius: 6, borderWidth: 1,
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: '#94a3b8', font:{size:11} }, grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { ticks: { color: '#94a3b8', font:{size:10} }, grid: { color: 'rgba(255,255,255,0.04)' } }
      }
    }
  });
}

// ══════════════════════════════════════════════════════════
//  OPTIMIZATION
// ══════════════════════════════════════════════════════════
async function runOptimization() {
  const btn = document.getElementById('btn-optimize');
  const loading = document.getElementById('opt-loading');
  btn.disabled = true;
  loading.classList.add('show');
  document.getElementById('opt-empty').style.display = 'none';
  document.getElementById('opt-result-wrap').style.display = 'none';

  try {
    // Simulate progress feedback
    const loadText = document.getElementById('opt-loading-text');
    let step = 0;
    const steps = ['초기 재료 선택 중...', '배합 규칙 적용 중...', '시뮬레이션 실행 중...', '수렴 확인 중...', '결과 정리 중...'];
    const prog = setInterval(() => { loadText.textContent = steps[step++ % steps.length]; }, 600);

    const body = {
      target_protein:  parseFloat(document.getElementById('opt-protein').value),
      target_fat:      parseFloat(document.getElementById('opt-fat').value),
      target_carbs:    parseFloat(document.getElementById('opt-carbs').value),
      target_fiber:    parseFloat(document.getElementById('opt-fiber').value),
      target_calories: parseFloat(document.getElementById('opt-calories').value),
      max_iterations:  parseInt(document.getElementById('opt-iterations').value),
    };

    const result = await fetch(`${API}/agents/optimize`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    }).then(r => r.json());

    clearInterval(prog);
    renderOptResult(result);
    showToast('최적화 완료!');
  } catch(e) {
    showToast('최적화 실패: ' + e.message, 'error');
  } finally {
    btn.disabled = false;
    loading.classList.remove('show');
  }
}

function renderOptResult(result) {
  document.getElementById('opt-result-wrap').style.display = 'block';

  const conf = Math.round((result.confidence_score || 0) * 100);
  document.getElementById('opt-confidence').textContent = conf + '%';
  const circumference = 314;
  const offset = circumference - (circumference * conf / 100);
  document.getElementById('opt-ring').style.strokeDashoffset = offset;

  const statusMap = { converged: ['badge-green','🎯 수렴 완료'], best_found: ['badge-amber','📈 최적값 발견'] };
  const [cls, label] = statusMap[result.status] || ['badge-gray', result.status];
  document.getElementById('opt-status-badge').className = `badge ${cls}`;
  document.getElementById('opt-status-badge').textContent = label;
  document.getElementById('opt-iter-done').textContent = result.iterations_completed;
  document.getElementById('opt-score-val').textContent  = result.optimization_score?.toFixed(4);

  // Blend list
  const list = document.getElementById('opt-blend-list');
  list.innerHTML = result.optimized_blend.map(item => `
    <div class="opt-ingredient-item">
      <span style="font-size:12px;font-weight:600;width:130px">${item.name}</span>
      <span class="badge badge-gray" style="font-size:10px;width:50px">${item.category}</span>
      <div class="opt-ratio-bar">
        <div class="opt-ratio-fill" style="width:${Math.min(item.ratio_percent, 100)}%"></div>
      </div>
      <span class="opt-ratio-pct">${item.ratio_percent.toFixed(1)}%</span>
      <span style="font-size:11px;color:var(--text-muted);width:55px">${item.weight_g}g</span>
    </div>
  `).join('');

  // Nutrition
  const n = result.predicted_nutrition;
  const nutWrap = document.getElementById('opt-nutrition-result');
  nutWrap.innerHTML = renderNutritionBars(n);

  // Lead time
  const lt = result.lead_time;
  if (lt) {
    document.getElementById('opt-leadtime-card').style.display = 'block';
    document.getElementById('opt-leadtime-content').innerHTML = renderLeadTime(lt);
  }
}

// ══════════════════════════════════════════════════════════
//  RECIPE AGENT
// ══════════════════════════════════════════════════════════
async function generateRecipe() {
  const name = document.getElementById('rec-name').value.trim();
  if (!name) { showToast('레시피명을 입력하세요', 'error'); return; }

  const btn = document.getElementById('btn-gen-recipe');
  const loading = document.getElementById('rec-loading');
  btn.disabled = true;
  loading.classList.add('show');

  try {
    const body = {
      name,
      target_protein:  parseFloat(document.getElementById('rec-protein').value),
      target_fat:      parseFloat(document.getElementById('rec-fat').value),
      target_carbs:    parseFloat(document.getElementById('rec-carbs').value),
      target_fiber:    parseFloat(document.getElementById('rec-fiber').value),
      target_calories: parseFloat(document.getElementById('rec-calories').value),
      constraints:     document.getElementById('rec-constraints').value,
      total_weight:    parseFloat(document.getElementById('rec-weight').value),
    };

    const result = await fetch(`${API}/recipes/generate`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    }).then(r => r.json());

    renderRecipeResult(result);
    showToast('레시피 생성 완료! (DB 저장됨)');
  } catch(e) {
    showToast('레시피 생성 실패: ' + e.message, 'error');
  } finally {
    btn.disabled = false;
    loading.classList.remove('show');
  }
}

function renderRecipeResult(result) {
  document.getElementById('rec-result-empty').style.display = 'none';
  document.getElementById('rec-result').style.display = 'block';

  document.getElementById('rec-type-badge').textContent = result.recipe_type || '비건 브레드';
  document.getElementById('rec-saved-badge').style.display = result.recipe_id ? 'inline-flex' : 'none';

  // Ingredients
  const list = document.getElementById('rec-ing-list');
  list.innerHTML = (result.ingredients || []).map(item => `
    <div class="opt-ingredient-item">
      <span style="font-size:12px;font-weight:600;width:140px">${item.name}</span>
      <span class="badge badge-gray" style="font-size:10px;width:55px">${item.category}</span>
      <div class="opt-ratio-bar">
        <div class="opt-ratio-fill" style="width:${Math.min(item.ratio_percent, 100)}%"></div>
      </div>
      <span class="opt-ratio-pct">${item.ratio_percent.toFixed(1)}%</span>
      <span style="font-size:11px;color:var(--text-muted);width:55px">${item.weight_g?.toFixed(0)}g</span>
    </div>
  `).join('');

  // Lead time
  const lt = result.lead_time;
  if (lt) {
    document.getElementById('rec-leadtime-empty').style.display = 'none';
    document.getElementById('rec-leadtime').style.display = 'block';
    document.getElementById('rec-leadtime').innerHTML = renderLeadTime(lt);
  }

  // Notes
  const notesWrap = document.getElementById('rec-notes-wrap');
  notesWrap.style.display = 'grid';
  document.getElementById('rec-process-notes').innerHTML = (result.process_notes||[]).map(n => `<li>${n}</li>`).join('');
  document.getElementById('rec-quality-tips').innerHTML  = (result.quality_tips||[]).map(t => `<li>${t}</li>`).join('');
}

// ══════════════════════════════════════════════════════════
//  NUTRITION ANALYSIS
// ══════════════════════════════════════════════════════════
async function loadNutritionSelects() {
  const sel = document.getElementById('nut-recipe-select');
  const recipes = await fetch(`${API}/recipes`).then(r => r.json());
  sel.innerHTML = '<option value="">레시피 선택...</option>' +
    recipes.map(r => `<option value="${r.id}">${r.name}</option>`).join('');
}

async function loadRecipeForAnalysis() {
  const id = document.getElementById('nut-recipe-select').value;
  if (!id) return;
  const recipe = await fetch(`${API}/recipes/${id}`).then(r => r.json());
  currentRecipeBlend = {};
  const ings = recipe.ingredients || [];

  const wrap = document.getElementById('nut-blend-inputs');
  wrap.innerHTML = ings.map(ing => {
    currentRecipeBlend[ing.ingredient_id] = ing.ratio_percent;
    return `
      <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px">
        <span style="font-size:12px;flex:1;color:var(--text-secondary)">${ing.name}</span>
        <input type="number" value="${ing.ratio_percent.toFixed(1)}" step="0.5" min="0" max="100"
          class="form-input" style="width:80px;padding:5px 8px;font-size:12px"
          onchange="currentRecipeBlend[${ing.ingredient_id}]=parseFloat(this.value)"
          data-ing-id="${ing.ingredient_id}"/>
        <span style="font-size:11px;color:var(--text-muted)">%</span>
      </div>
    `;
  }).join('');
}

async function analyzeNutrition() {
  if (!Object.keys(currentRecipeBlend).length) {
    showToast('먼저 레시피를 선택하세요', 'error'); return;
  }
  const loading = document.getElementById('nut-loading');
  loading.classList.add('show');
  try {
    const body = {
      ingredient_ids: Object.keys(currentRecipeBlend).map(Number),
      ratios: Object.fromEntries(Object.entries(currentRecipeBlend).map(([k,v]) => [parseInt(k), parseFloat(v)])),
    };
    const result = await fetch(`${API}/agents/nutrition/analyze`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    }).then(r => r.json());
    renderNutritionResult(result);
    showToast('영양성분 분석 완료!');
  } catch(e) {
    showToast('분석 실패', 'error');
  } finally {
    loading.classList.remove('show');
  }
}

function renderNutritionResult(result) {
  document.getElementById('nut-score-wrap').style.display = 'none';
  document.getElementById('nut-score-result').style.display = 'block';

  const score = result.nutrition_score || 0;
  document.getElementById('nut-score').textContent = score;
  document.getElementById('nut-grade').textContent = result.grade || '-';

  const circumference = 314;
  const offset = circumference - (circumference * score / 100);
  document.getElementById('nut-ring').style.strokeDashoffset = offset;

  document.getElementById('nut-nutrition-bars').innerHTML = renderNutritionBars(result.calculated_nutrition);

  // Correlations
  const corrWrap = document.getElementById('nut-correlations');
  corrWrap.innerHTML = (result.correlations || []).map(c => `
    <div class="correlation-item correlation-${c.type}">
      <div class="correlation-title">${c.factor}</div>
      <div class="correlation-desc">${c.description}</div>
      <div class="correlation-impact" style="color:${c.type==='warning'?'var(--amber-400)':c.type==='positive'?'var(--green-400)':'var(--blue-400)'}">${c.impact}</div>
    </div>
  `).join('') || '<p style="color:var(--text-muted);font-size:12px">상관관계 없음</p>';

  // Recommendations
  const recWrap = document.getElementById('nut-recommendations');
  recWrap.innerHTML = `<ul style="padding-left:16px;line-height:2.2;font-size:13px;color:var(--text-secondary)">
    ${(result.recommendations||[]).map(r => `<li>${r}</li>`).join('')}
  </ul>`;
}

// ══════════════════════════════════════════════════════════
//  PROCESS
// ══════════════════════════════════════════════════════════
async function loadProcessSelects() {
  const sel = document.getElementById('proc-recipe-select');
  const recipes = await fetch(`${API}/recipes`).then(r => r.json());
  sel.innerHTML = '<option value="">레시피 선택...</option>' +
    recipes.map(r => `<option value="${r.id}">${r.name}</option>`).join('');
}

async function loadProcessRecommendations() {
  const id = document.getElementById('proc-recipe-select').value;
  if (!id) { document.getElementById('proc-empty').style.display='flex'; document.getElementById('proc-grid').style.display='none'; return; }

  try {
    const result = await fetch(`${API}/agents/process/recommend`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ recipe_id: parseInt(id) }),
    }).then(r => r.json());

    renderProcessGrid(result);
  } catch(e) {
    showToast('공정 추천 로드 실패', 'error');
  }
}

function renderProcessGrid(stages) {
  document.getElementById('proc-empty').style.display = 'none';
  const grid = document.getElementById('proc-grid');
  grid.style.display = 'grid';

  const riskIcon = { normal:'🟢', caution:'🟡', critical:'🔴' };
  grid.innerHTML = stages.map(s => `
    <div class="process-card">
      <div class="process-card-header">
        <div class="process-num">${s.stage}</div>
        <div>
          <div class="process-name">${s.name}</div>
          <div style="font-size:10px;color:var(--text-muted);margin-top:2px">
            ${riskIcon[s.risk_level]||'⚪'}
            ${s.standard_conditions?.temperature ? `온도: ${s.standard_conditions.temperature}°C` : ''}
            ${s.standard_conditions?.duration_min ? ` · ${s.standard_conditions.duration_min}분` : ''}
          </div>
        </div>
        <div class="process-icon">${s.icon}</div>
      </div>
      <div style="margin-bottom:8px">
        ${(s.recommendations||[]).slice(0,3).map(r => `<div class="process-rec">${r}</div>`).join('')}
      </div>
      ${(s.alerts||[]).map(a => `<div class="process-alert alert-${a.type}">${a.type==='critical'?'🚨':'⚠️'} ${a.message}</div>`).join('')}
      <div style="display:flex;align-items:center;justify-content:space-between;margin-top:10px">
        <span style="font-size:10px;color:var(--text-muted)">품질 점수</span>
        <span style="font-size:14px;font-weight:800;color:${s.quality_score>=90?'var(--green-400)':'var(--amber-400)'}">${s.quality_score}</span>
      </div>
    </div>
  `).join('');
}

// ══════════════════════════════════════════════════════════
//  INGREDIENTS
// ══════════════════════════════════════════════════════════
async function loadIngredients() {
  const rows = await fetch(`${API}/ingredients`).then(r => r.json());
  allIngredients = rows;

  // Populate category filter
  const cats = [...new Set(rows.map(r => r.category))].filter(Boolean).sort();
  const catSel = document.getElementById('ing-cat-filter');
  catSel.innerHTML = '<option value="">모든 카테고리</option>' + cats.map(c => `<option>${c}</option>`).join('');

  renderIngredientsTable(rows);
}

function filterIngredients() {
  const search = document.getElementById('ing-search').value.toLowerCase();
  const cat    = document.getElementById('ing-cat-filter').value;
  const filtered = allIngredients.filter(i =>
    (!cat || i.category === cat) &&
    (!search || i.name.includes(search) || (i.name_en||'').includes(search))
  );
  renderIngredientsTable(filtered);
}

function renderIngredientsTable(rows) {
  const tbody = document.getElementById('ingredients-body');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;color:var(--text-muted)">데이터 없음</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td><strong>${r.name}</strong><br><span style="font-size:10px;color:var(--text-muted)">${r.name_en||''}</span></td>
      <td><span class="badge badge-gray">${r.category||'-'}</span></td>
      <td style="color:var(--blue-400)">${r.protein.toFixed(1)}g</td>
      <td style="color:var(--amber-400)">${r.fat.toFixed(1)}g</td>
      <td style="color:var(--purple-400)">${r.carbs.toFixed(1)}g</td>
      <td style="color:var(--green-400)">${r.fiber.toFixed(1)}g</td>
      <td style="color:var(--text-secondary)">${r.calories.toFixed(0)}kcal</td>
      <td>${r.vegan_certified ? '<span class="badge badge-green">✅ 비건</span>' : '<span class="badge badge-red">❌</span>'}</td>
    </tr>
  `).join('');
}

async function addIngredient() {
  const body = {
    name:            document.getElementById('add-ing-name').value.trim(),
    name_en:         document.getElementById('add-ing-name-en').value.trim(),
    category:        document.getElementById('add-ing-cat').value,
    allergen:        document.getElementById('add-ing-allergen').value.trim() || null,
    protein:         parseFloat(document.getElementById('add-ing-p').value),
    fat:             parseFloat(document.getElementById('add-ing-f').value),
    carbs:           parseFloat(document.getElementById('add-ing-c').value),
    fiber:           parseFloat(document.getElementById('add-ing-fi').value),
    calories:        parseFloat(document.getElementById('add-ing-cal').value),
    sodium:          parseFloat(document.getElementById('add-ing-na').value),
    cost_per_100g:   parseFloat(document.getElementById('add-ing-cost').value),
    vegan_certified: parseInt(document.getElementById('add-ing-vegan').value),
    sugar: 0, unit: 'g',
  };
  if (!body.name) { showToast('재료명을 입력하세요', 'error'); return; }
  try {
    await fetch(`${API}/ingredients`, {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body),
    });
    closeModal('modal-add-ingredient');
    loadIngredients();
    showToast('재료가 추가되었습니다!');
  } catch { showToast('추가 실패', 'error'); }
}

// ══════════════════════════════════════════════════════════
//  RECIPES LIST
// ══════════════════════════════════════════════════════════
async function loadRecipesList() {
  const status = document.getElementById('rec-status-filter')?.value || '';
  const url = status ? `${API}/recipes?status=${status}` : `${API}/recipes`;
  const rows = await fetch(url).then(r => r.json());

  const tbody = document.getElementById('recipes-body');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:var(--text-muted)">데이터 없음</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td><strong>${r.name}</strong><br><span style="font-size:10px;color:var(--text-muted)">${r.description||''}</span></td>
      <td style="color:var(--blue-400)">${r.target_protein?.toFixed(1)||0}g</td>
      <td style="color:var(--amber-400)">${r.target_fat?.toFixed(1)||0}g</td>
      <td style="color:var(--purple-400)">${r.target_carbs?.toFixed(1)||0}g</td>
      <td style="color:var(--text-secondary)">${r.target_calories?.toFixed(0)||0}kcal</td>
      <td>${statusBadge(r.status)}</td>
      <td>
        <div class="confidence-bar">
          <div class="confidence-track"><div class="confidence-fill" style="width:${(r.confidence_score||0)*100}%"></div></div>
          <span class="confidence-val">${((r.confidence_score||0)*100).toFixed(0)}%</span>
        </div>
      </td>
      <td><span style="color:var(--amber-400)">${r.predicted_lead_time_days||'-'}일</span></td>
      <td style="color:var(--text-muted)">${(r.created_at||'').slice(0,10)}</td>
    </tr>
  `).join('');
}

// ══════════════════════════════════════════════════════════
//  CLIENTS
// ══════════════════════════════════════════════════════════
async function loadClients() {
  const rows = await fetch(`${API}/clients`).then(r => r.json());
  document.getElementById('pending-badge').textContent = rows.filter(r => r.status === 'pending').length;

  const tbody = document.getElementById('clients-body');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:var(--text-muted)">데이터 없음</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td><strong>${r.client_name}</strong></td>
      <td style="font-size:12px;color:var(--text-secondary);max-width:180px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${r.requirements||'-'}</td>
      <td style="color:var(--blue-400)">${r.target_protein?.toFixed(1)||'-'}g</td>
      <td style="color:var(--amber-400)">${r.target_fat?.toFixed(1)||'-'}g</td>
      <td style="color:var(--text-secondary)">${r.target_calories?.toFixed(0)||'-'}kcal</td>
      <td style="font-size:11px;color:var(--text-muted)">${r.constraints||'-'}</td>
      <td>${statusBadge(r.status)}</td>
      <td style="color:var(--text-muted)">${(r.created_at||'').slice(0,10)}</td>
      <td>
        <button class="btn btn-secondary btn-sm" onclick="generateForClient(${r.id}, '${r.client_name}', ${r.target_protein||15}, ${r.target_fat||8}, ${r.target_carbs||55}, ${r.target_fiber||8}, ${r.target_calories||300})">🤖 레시피 생성</button>
      </td>
    </tr>
  `).join('');
}

async function addClientRequest() {
  const body = {
    client_name:     document.getElementById('cl-name').value.trim(),
    requirements:    document.getElementById('cl-req').value.trim(),
    target_protein:  parseFloat(document.getElementById('cl-p').value),
    target_fat:      parseFloat(document.getElementById('cl-f').value),
    target_carbs:    parseFloat(document.getElementById('cl-c').value),
    target_fiber:    parseFloat(document.getElementById('cl-fi').value),
    target_calories: parseFloat(document.getElementById('cl-cal').value),
    constraints:     document.getElementById('cl-constraints').value.trim(),
  };
  if (!body.client_name) { showToast('고객사명을 입력하세요', 'error'); return; }
  try {
    await fetch(`${API}/clients`, {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body),
    });
    closeModal('modal-add-client');
    loadClients();
    showToast('요청이 등록되었습니다!');
  } catch { showToast('등록 실패', 'error'); }
}

function generateForClient(id, name, p, f, c, fi, cal) {
  document.getElementById('rec-name').value = `${name} 맞춤 레시피`;
  document.getElementById('rec-protein').value = p;
  document.getElementById('rec-fat').value = f;
  document.getElementById('rec-carbs').value = c;
  document.getElementById('rec-fiber').value = fi;
  document.getElementById('rec-calories').value = cal;
  navigate('recipe');
}

// ── Quick optimize (modal) ────────────────────────────────
async function quickOptimize() {
  closeModal('modal-optimize');
  document.getElementById('opt-protein').value  = document.getElementById('modal-opt-p').value;
  document.getElementById('opt-fat').value      = document.getElementById('modal-opt-f').value;
  document.getElementById('opt-carbs').value    = document.getElementById('modal-opt-c').value;
  document.getElementById('opt-fiber').value    = document.getElementById('modal-opt-fi').value;
  navigate('optimize');
  await new Promise(r => setTimeout(r, 300));
  runOptimization();
}

// ── Helpers ───────────────────────────────────────────────
function renderNutritionBars(n) {
  const bars = [
    { label:'단백질', key:'protein', max:30,  cls:'',      unit:'g' },
    { label:'지방',   key:'fat',     max:40,  cls:'fat',   unit:'g' },
    { label:'탄수화물',key:'carbs',  max:80,  cls:'carbs', unit:'g' },
    { label:'식이섬유',key:'fiber',  max:20,  cls:'fiber', unit:'g' },
    { label:'칼로리', key:'calories',max:500, cls:'calories', unit:'kcal' },
  ];
  return bars.map(b => {
    const val = n?.[b.key] ?? 0;
    const pct = Math.min(val / b.max * 100, 100);
    return `
      <div class="nutrition-bar-wrap">
        <div class="nutrition-bar-label"><span>${b.label}</span><span style="color:var(--text-primary);font-weight:700">${val} ${b.unit}</span></div>
        <div class="nutrition-bar-track"><div class="nutrition-bar-fill ${b.cls}" style="width:${pct}%"></div></div>
      </div>
    `;
  }).join('');
}

function renderLeadTime(lt) {
  const phases = lt.phases || [];
  return `
    <div style="display:flex;align-items:center;gap:16px;margin-bottom:16px">
      <div style="font-size:36px;font-weight:800;color:var(--amber-400)">${lt.total_days}일</div>
      <div style="font-size:12px;color:var(--text-muted)">예상 개발 리드타임<br><span style="color:var(--text-secondary)">입고부터 최종 승인까지</span></div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px">
      ${phases.map((p,i) => `
        <div style="background:rgba(255,255,255,0.04);border-radius:8px;padding:12px;border:1px solid rgba(255,255,255,0.06)">
          <div style="font-size:10px;color:var(--text-muted);margin-bottom:4px">단계 ${i+1}</div>
          <div style="font-size:12px;font-weight:700;margin-bottom:4px">${p.name}</div>
          <div style="font-size:20px;font-weight:800;color:var(--green-400)">${p.days}일</div>
        </div>
      `).join('')}
    </div>
  `;
}

// ── Init ──────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  checkServer();
  setInterval(checkServer, 30000);
  loadDashboard();
});
