// 비상탈출 지휘 시뮬레이션
// 위에서 내려다본 기체·객실(B777급, 출구 8개)에서 착륙 전 점검 → 충격 대비 → 출구 판단 → 탈출 지휘를 직접 해 보고,
// 결과(탈출 시간·부상자·판단별 평가)를 받는다. 수치는 교육용으로 단순화한 모델이며 실제 인증 시험과 다르다.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);

  // ---------- 객실 모형 (단위: 모형 좌표, 길이 L · 폭 W, y=0이 왼쪽(L) 벽) ----------
  const L = 96, W = 24;
  const AISLES = [8, 16];
  const SEAT_Y = [3, 5.4, 10, 12, 14, 18.6, 21];
  const BLOCKS = [[12, 26], [36, 54], [64, 86]];
  const ROW_GAP = 2.3;
  const EXIT_X = [6, 31, 59, 91];
  const PAX = 140;
  const UNBELTED = 6;
  const CHECK_SECS = 15;
  const BRACE_SECS = 6;
  const COCKPIT_AUTO = 90; // 아무도 판단하지 않으면 정지 90초 뒤 조종실이 탈출 지시 (실제 사고의 지연과 비슷)

  const HAZARD_INFO = {
    clear: { look: "창밖 이상 없음 · 지면이 보이고 불이나 연기가 없습니다.", label: "이상 없음" },
    fire: { look: "창밖에 불꽃과 짙은 검은 연기! 이 출구를 열면 화염과 연기가 들어옵니다.", label: "외부 화재" },
    debris: { look: "창밖에 날카로운 동체 파편과 잔해가 쌓여 있어 슬라이드를 펼칠 공간이 없습니다.", label: "외부 잔해" },
    slideIn: { look: "창밖 이상 없음 · 지면이 보이고 불이나 연기가 없습니다.", label: "슬라이드 기내 팽창" },
    jammed: { look: "창밖 이상 없음. 다만 출구 주변 벽면이 충격으로 찌그러져 보입니다.", label: "문 변형" },
  };

  const SCENARIOS = [
    {
      id: "A", name: "우측 후방 화재 · 슬라이드 이상",
      brief: "활주로 직전 방파제에 꼬리가 부딪힌 뒤 기체가 회전하며 멈춘 상황입니다. 우측 엔진 쪽에서 불이 났고, 앞쪽 슬라이드 하나는 충격으로 고장 났습니다.",
      hazards: { R3: "fire", R4: "fire", R1: "slideIn" }, fire: true,
    },
    {
      id: "B", name: "좌측 날개 화재 · 문 변형",
      brief: "경착륙으로 좌측 주날개가 손상되어 연료가 새고 불이 붙었습니다. 앞쪽 왼편 문은 동체 변형으로 열리지 않을 수 있습니다.",
      hazards: { L2: "fire", L3: "fire", L1: "jammed", R4: "slideIn" }, fire: true,
    },
    {
      id: "C", name: "활주로 이탈 · 후방 동체 손상",
      brief: "활주로를 벗어나 잔해 지대에서 멈췄습니다. 꼬리 쪽 동체가 크게 손상되었고 왼쪽 중간 부근에서 연기가 납니다.",
      hazards: { L4: "debris", R4: "debris", L3: "fire", R2: "slideIn" }, fire: true,
    },
  ];

  const BRACE_OPTS = [
    { text: "일어나서 조종실에 인터폰으로 상황을 묻는다", ok: false, why: "이동 중 충격을 받으면 승무원이 가장 먼저 다칩니다." },
    { text: "자신의 Brace 자세를 취하고 \"머리 숙여! 자세 낮춰!\"를 외친다", ok: true, why: "승무원 본인이 먼저 착석·Brace 해야 이후 탈출을 지휘할 수 있습니다." },
    { text: "기내방송으로 승객을 안심시킨다", ok: false, why: "방송할 시간이 없으며 충격 대비가 우선입니다." },
    { text: "바로 탈출할 수 있도록 출구 핸들을 잡는다", ok: false, why: "기체가 완전히 멈추기 전에 출구를 조작하면 안 됩니다." },
  ];

  // ---------- 난수 ----------
  let seed = 1;
  function rnd() { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  const between = (a, b) => a + rnd() * (b - a);

  // ---------- 소리 (Web Audio 합성 · 사람 목소리나 기계 음성은 쓰지 않음) ----------
  let actx = null, master = null, NB = null;
  function audio() {
    try {
      if (!actx) {
        actx = new (window.AudioContext || window.webkitAudioContext)();
        master = actx.createGain(); master.gain.value = S.sound ? 0.9 : 0; master.connect(actx.destination);
        NB = actx.createBuffer(1, actx.sampleRate * 3, actx.sampleRate);
        const d = NB.getChannelData(0); let b = 0;
        for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; b = (b + 0.02 * w) / 1.02; d[i] = w * 0.5 + b * 3; }
      }
      if (actx.state === "suspended") actx.resume();
      return actx;
    } catch { return null; }
  }
  function setMute() { if (master) master.gain.setTargetAtTime(S.sound ? 0.9 : 0, actx.currentTime, 0.05); }
  // 필터를 거친 잡음 한 덩이
  function noise({ at = 0, dur = 1, type = "lowpass", f = 800, q = 0.7, vol = 0.3, a = 0.01, r = null, f2 = null, loop = false, dest = null }) {
    const c = audio(); if (!c) return null;
    const t = c.currentTime + at;
    const src = c.createBufferSource(); src.buffer = NB; src.loop = true; src.playbackRate.value = 0.9 + Math.random() * 0.2;
    const fl = c.createBiquadFilter(); fl.type = type; fl.frequency.setValueAtTime(f, t); fl.Q.value = q;
    if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t + dur);
    const g = c.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + a);
    if (!loop) g.gain.exponentialRampToValueAtTime(0.0001, t + (r == null ? dur : dur + r));
    src.connect(fl).connect(g).connect(dest || master);
    src.start(t, Math.random() * 2);
    if (!loop) src.stop(t + dur + (r || 0) + 0.1);
    return { src, g, fl };
  }
  function tone({ at = 0, f = 60, f2 = null, dur = 0.6, vol = 0.4, type = "sine" }) {
    const c = audio(); if (!c) return;
    const t = c.currentTime + at, o = c.createOscillator(), g = c.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(master); o.start(t); o.stop(t + dur + 0.05);
  }
  // 계속 이어지는 배경음 (객실, 엔진, 불, 사람들 움직임)
  const amb = {};
  function ambient(name, vol, opts) {
    const c = audio(); if (!c) return;
    if (!amb[name]) { amb[name] = noise({ ...opts, vol: 0.0002, loop: true, a: 0.05 }); if (!amb[name]) return; }
    amb[name].g.gain.setTargetAtTime(Math.max(0.0002, vol), c.currentTime, 0.4);
  }
  function stopAmbient() { if (!actx) return; for (const k of Object.keys(amb)) { try { amb[k].g.gain.setTargetAtTime(0.0001, actx.currentTime, 0.2); amb[k].src.stop(actx.currentTime + 1); } catch { /* 이미 멈춤 */ } delete amb[k]; } }
  const SND = {
    belt() { noise({ dur: 0.05, type: "bandpass", f: 2600, q: 3, vol: 0.25, a: 0.002 }); noise({ at: 0.06, dur: 0.04, type: "bandpass", f: 3400, q: 4, vol: 0.18, a: 0.002 }); },
    surge() { noise({ dur: 2.2, type: "lowpass", f: 300, f2: 1400, vol: 0.35, a: 0.4, r: 1.5 }); tone({ f: 110, f2: 190, dur: 2.5, vol: 0.08, type: "sawtooth" }); },
    impact() {
      tone({ f: 70, f2: 28, dur: 1.4, vol: 0.9 });
      noise({ dur: 0.5, type: "lowpass", f: 2400, f2: 300, vol: 0.9, a: 0.005, r: 1.2 });
      for (let k = 0; k < 14; k++) noise({ at: 0.15 + k * 0.12 + Math.random() * 0.08, dur: 0.09, type: "bandpass", f: 1400 + Math.random() * 3000, q: 6, vol: 0.25 * (1 - k / 16), a: 0.003 }); // 덜컹거리는 금속음
      noise({ at: 0.3, dur: 2.6, type: "lowpass", f: 700, f2: 200, vol: 0.45, a: 0.1, r: 0.8 }); // 미끄러지는 마찰
    },
    chime() { tone({ f: 784, dur: 1.2, vol: 0.12 }); tone({ at: 0.45, f: 622, dur: 1.4, vol: 0.12 }); }, // 기내방송 차임
    door() { tone({ f: 90, f2: 60, dur: 0.25, vol: 0.35 }); noise({ dur: 0.25, type: "bandpass", f: 500, q: 1.5, vol: 0.25, a: 0.005 }); noise({ at: 0.1, dur: 0.9, type: "bandpass", f: 900, f2: 400, q: 0.8, vol: 0.12, a: 0.1 }); },
    inflate() { noise({ at: 0.9, dur: 4.2, type: "highpass", f: 1800, f2: 3000, vol: 0.18, a: 0.15, r: 0.3 }); tone({ at: 5.1, f: 70, f2: 40, dur: 0.4, vol: 0.4 }); noise({ at: 5.1, dur: 0.2, type: "lowpass", f: 900, vol: 0.3, a: 0.005 }); },
    fail() { tone({ f: 120, f2: 70, dur: 0.6, vol: 0.4 }); noise({ dur: 1.4, type: "highpass", f: 1500, vol: 0.2, a: 0.02 }); },
    swish() { noise({ dur: 0.7, type: "bandpass", f: 1200, f2: 500, q: 1.2, vol: 0.06, a: 0.08 }); },
    alarm() { for (let k = 0; k < 3; k++) { tone({ at: k * 0.9, f: 660, dur: 0.35, vol: 0.05, type: "triangle" }); tone({ at: k * 0.9 + 0.4, f: 520, dur: 0.35, vol: 0.05, type: "triangle" }); } }, // 비상탈출 신호
    stir() { for (let k = 0; k < 10; k++) noise({ at: Math.random() * 0.8, dur: 0.12, type: "lowpass", f: 400, vol: 0.12, a: 0.01 }); noise({ dur: 1.5, type: "bandpass", f: 700, q: 0.6, vol: 0.08, a: 0.2 }); }, // 사람들이 일어나는 소리
  };
  // 매 프레임 배경음 조절
  let stepClock = 0;
  function soundUpdate(dt) {
    if (!actx || !S.sound) return;
    const cabin = phase === "check" ? 0.05 : phase === "brace" ? 0.09 : 0;
    ambient("cabin", cabin, { type: "lowpass", f: 380, q: 0.5 });
    ambient("engine", phase === "brace" ? 0.12 + phaseT * 0.03 : phase === "check" ? 0.03 : 0, { type: "bandpass", f: 900, q: 0.8 });
    const fireSeen = exits.some((e) => e.hazard === "fire" && (e.assessed || e.state === "open"));
    const fireVol = ["stopped", "evac"].includes(phase) && sc && sc.fire ? (fireSeen ? 0.09 : 0.035) + smoke * 0.06 : 0;
    ambient("fire", fireVol, { type: "bandpass", f: 260, q: 0.9 });
    const moving = phase === "evac" ? pax.filter((p) => p.state === "move" || p.state === "queue").length : 0;
    ambient("crowd", moving ? Math.min(0.12, 0.02 + moving * 0.0012) : 0, { type: "bandpass", f: 420, q: 0.7 });
    // 발소리와 불티 튀는 소리
    stepClock -= dt;
    if (stepClock <= 0) {
      stepClock = 0.12;
      if (moving) for (let k = 0; k < Math.min(3, Math.ceil(moving / 25)); k++) noise({ at: Math.random() * 0.1, dur: 0.06, type: "lowpass", f: 260 + Math.random() * 200, vol: 0.05, a: 0.004 });
      if (fireVol > 0 && Math.random() < 0.5) noise({ at: Math.random() * 0.1, dur: 0.03, type: "bandpass", f: 2500 + Math.random() * 2500, q: 5, vol: 0.06 + fireVol * 0.6, a: 0.002 });
    }
  }

  // 구령은 기계 음성 대신 승무원 머리 위 말풍선으로 보여 준다. ids가 없으면 모든 승무원이 함께 외친다.
  let bubbles = [];
  function say(text, ids) { bubbles.push({ text, ids: ids || null, until: performance.now() + 3200 }); bubbles = bubbles.slice(-4); }

  // ---------- 상태 ----------
  const S = { sound: true, speed: 1 };
  let sc = null;        // 시나리오
  let pax = [], exits = [];
  let phase = "intro";  // intro · check · brace · impact · stopped · evac · done
  let phaseT = 0;       // 현재 단계 경과(초)
  let clock = 0;        // 기체 정지 후 경과(초)
  let smoke = 0;
  let ev = {};          // 평가용 기록
  let logs = [];
  let raf = 0, lastTs = 0, shake = 0, flash = 0;
  let lastReport = null;

  function exitById(id) { return exits.find((e) => e.id === id); }

  function setup(scn) {
    seed = (Date.now() ^ 0x5f3759df) | 0;
    sc = scn;
    exits = [];
    EXIT_X.forEach((x, i) => {
      for (const side of ["L", "R"]) {
        const id = side + (i + 1);
        exits.push({ id, x, side, hazard: sc.hazards[id] || "clear", assessed: false, assessedAt: null, state: "closed", timer: 0, queue: [], served: 0, svc: 0, failedAt: null, openedAt: null, blockedAt: null, unassessedOpen: false, maxQueue: 0, spreadUntil: 0, crowdHintAt: -99, plan: null, reportAt: null, pendingOpen: null, selfAt: null, selfAct: false });
      }
    });
    // 좌석 만들기
    const seats = [];
    for (const [a, b] of BLOCKS) for (let x = a + 1; x <= b; x += ROW_GAP) for (const y of SEAT_Y) seats.push({ x, y });
    for (let i = seats.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [seats[i], seats[j]] = [seats[j], seats[i]]; }
    pax = seats.slice(0, PAX).map((s, i) => ({
      i, sx: s.x, sy: s.y, x: s.x, y: s.y, belted: i >= UNBELTED, lug: rnd() < 0.2, dropped: false,
      state: "seated", delay: 0, exit: null, path: [], speed: between(0.9, 1.35), injured: false, why: null, exposure: 0, reTimer: rnd(),
      cloth: CLOTH[Math.floor(rnd() * CLOTH.length)], hair: HAIR[Math.floor(rnd() * HAIR.length)], lane: rnd() * 2 - 1, outAt: null, outExit: null, ang: Math.PI,
    }));
    smoke = 0; clock = 0; phaseT = 0; shake = 0; flash = 0;
    bubbles = []; stopAmbient(); $("simDoors").classList.add("hidden");
    ev = { found: 0, brace: null, braceAt: null, crewHurt: false, impactInj: 0, reported: null, initiatedBy: null, initiatedAt: null, commandAt: null, dropCmds: 0, autoRedirect: 0, spread: 0, crowded: [], endAt: null };
    logs = [];
  }

  // ---------- 화면 ----------
  function show() {
    for (const s of ["home", "player", "result", "sim"]) $(s).classList.toggle("hidden", s !== "sim");
    document.body.classList.remove("on-home");
    window.scrollTo(0, 0);
  }
  function log(msg, kind = "") {
    const t = phase === "stopped" || phase === "evac" || phase === "done" ? `${clock.toFixed(0)}초` : "";
    logs.unshift({ t, msg, kind });
    const ol = $("simLog");
    ol.innerHTML = "";
    for (const l of logs.slice(0, 40)) {
      const li = document.createElement("li");
      if (l.kind) li.className = l.kind;
      li.innerHTML = l.t ? `<span class="mono">${l.t}</span> ` : "";
      li.append(document.createTextNode(l.msg));
      ol.appendChild(li);
    }
  }
  function banner(text, kind = "") {
    const b = $("simBanner");
    b.textContent = text || "";
    b.className = "sim-banner" + (kind ? " " + kind : "") + (text ? "" : " hidden");
  }
  const STEPS = [["check", "① 착륙 전 점검"], ["brace", "② 충격 대비"], ["stopped", "③ 상황 판단"], ["evac", "④ 탈출 지휘"], ["done", "⑤ 결과"]];
  function renderSteps() {
    const idx = { intro: -1, check: 0, brace: 1, impact: 1, stopped: 2, evac: 3, done: 4 }[phase];
    $("simSteps").innerHTML = STEPS.map(([, n], i) => `<span class="${i < idx ? "past" : i === idx ? "on" : ""}">${n}</span>`).join("");
  }
  function panel(title, html) {
    $("simTitle").textContent = title;
    $("simText").innerHTML = html;
  }
  function actions(list) {
    const box = $("simActions");
    box.innerHTML = "";
    for (const a of list) {
      const b = document.createElement("button");
      b.className = "btn " + (a.primary ? "primary" : a.danger ? "danger" : "ghost");
      b.textContent = a.label;
      if (a.disabled) b.disabled = true;
      if (a.id) b.id = a.id;
      b.addEventListener("click", a.on);
      box.appendChild(b);
    }
  }
  function stats() {
    const out = pax.filter((p) => p.state === "out").length;
    const inj = pax.filter((p) => p.injured).length;
    const items = [];
    if (phase === "check") items.push(["남은 시간", Math.max(0, CHECK_SECS - phaseT).toFixed(0) + "초"], ["찾은 승객", `${ev.found}/${UNBELTED}`]);
    if (phase === "brace") items.push(["판단 시간", Math.max(0, BRACE_SECS - phaseT).toFixed(1) + "초"]);
    if (["stopped", "evac", "done"].includes(phase)) {
      items.push(["정지 후", clock.toFixed(0) + "초"], ["탈출", `${out}/${PAX}`], ["부상", String(inj)]);
      if (sc.fire) items.push(["객실 연기", Math.round(smoke * 100) + "%"]);
    }
    $("simStats").innerHTML = items.map(([k, v]) => `<div><span class="muted">${k}</span><b class="mono">${v}</b></div>`).join("");
    $("simClock").textContent = ["stopped", "evac", "done"].includes(phase) ? `⏱ ${clock.toFixed(0)}초` : "";
  }

  // ---------- 단계: 소개 ----------
  // 1단계: 시나리오 선택 화면 (기체 그림 없이). 고르면 다음 화면에서 시뮬레이션이 진행된다.
  function intro() {
    phase = "intro";
    setup(SCENARIOS[0]);
    renderSteps();
    banner("");
    $("simDebrief").classList.add("hidden");
    $("simMain").classList.add("hidden");
    const box = $("simIntro");
    box.classList.remove("hidden");
    box.innerHTML = `
      <div class="si-hero">
        <img src="media/sim_card.jpg" alt="">
        <div class="si-in">
          <div class="kicker">EVACUATION COMMAND</div>
          <h1 class="si-t">비상탈출 지휘 시뮬레이션</h1>
          <p>당신은 이 비행기의 객실 책임 승무원입니다. 착륙 직전부터 승객 140명이 모두 탈출할 때까지 직접 판단하고 지휘합니다.</p>
        </div>
      </div>
      <ol class="si-steps">
        <li><b>착륙 전 점검</b><span>좌석벨트를 매지 않은 승객(주황색 고리)을 찾아 누릅니다.</span></li>
        <li><b>충격 대비</b><span>이상 징후가 보이면 몇 초 안에 올바른 행동을 고릅니다.</span></li>
        <li><b>상황 판단</b><span>8개 출구 승무원의 보고를 보고 출구마다 열기·막기를 정합니다.</span></li>
        <li><b>탈출 지휘</b><span>탈출을 개시하면 모든 출구가 동시에 실행됩니다. 고장 난 출구는 바로 막습니다.</span></li>
      </ol>
      <div class="sec-head"><h2 class="h2">시나리오 선택</h2><span class="muted small">출구 위험 요소는 승무원이 확인하기 전까지 보이지 않습니다</span></div>`;
    box.appendChild(scenarioPicker());
    window.scrollTo(0, 0);
    actions([]);
  }
  function scenarioPicker() {
    const box = document.createElement("div");
    box.className = "scn-list";
    const all = [...SCENARIOS, { id: "R", name: "무작위 시나리오", brief: "세 가지 중 하나가 무작위로 정해집니다. 실전처럼 연습할 때 고르세요." }];
    for (const s of all) {
      const b = document.createElement("button");
      b.className = "scn";
      b.innerHTML = `<b>${s.id === "R" ? "🎲 무작위" : "시나리오 " + s.id}</b><span class="scn-name"></span><div class="muted small"></div><em class="scn-go">시작 →</em>`;
      b.querySelector(".scn-name").textContent = s.name;
      b.querySelector("div").textContent = s.id === "R" ? s.brief : s.brief;
      b.addEventListener("click", () => start(s.id === "R" ? SCENARIOS[Math.floor(Math.random() * SCENARIOS.length)] : s, s.id === "R"));
      box.appendChild(b);
    }
    return box;
  }

  // ---------- 단계: 착륙 전 점검 ----------
  function start(scn, hidden) {
    audio();
    // 2단계: 선택 화면을 닫고 시뮬레이션 화면으로
    $("simIntro").classList.add("hidden");
    $("simMain").classList.remove("hidden");
    window.scrollTo(0, 0);
    layout();
    setup(scn);
    ev.hiddenScenario = !!hidden;
    phase = "check"; phaseT = 0;
    renderSteps();
    panel("① 착륙 전 객실 점검", `<p>착륙 3분 전입니다. 객실을 둘러보며 <b>좌석벨트를 매지 않은 승객 ${UNBELTED}명</b>(주황색 고리가 깜빡이는 승객)을 찾아 눌러 벨트를 매게 하세요.</p>
      <p class="muted small">시나리오: ${hidden ? "무작위(비공개)" : sc.name}</p>`);
    actions([{ label: "점검 끝내기", on: () => toBrace() }]);
    banner("착륙 전 점검 · 벨트 미착용 승객을 찾아 누르세요");
    log("착륙 전 객실 점검 시작");
    loop();
  }

  // ---------- 단계: 충격 대비 ----------
  function toBrace() {
    if (phase !== "check") return;
    const left = pax.filter((p) => !p.belted).length;
    log(left ? `벨트 미착용 승객 ${left}명을 찾지 못함` : "모든 승객 좌석벨트 착용 확인", left ? "bad" : "ok");
    phase = "brace"; phaseT = 0;
    renderSteps();
    banner("고도 100ft · 창밖 지면이 비정상적으로 가깝고 엔진 소리가 갑자기 커졌습니다!", "warn");
    SND.surge();
    panel("② 충격 대비 · 지금 무엇을 하나요?", `<p>점프시트에 앉아 있습니다. <b>${BRACE_SECS}초 안에</b> 고르세요.</p>`);
    actions(BRACE_OPTS.map((o, i) => ({ label: `${"①②③④"[i]} ${o.text}`, on: () => chooseBrace(i) })));
    $("simActions").classList.add("stack");
  }
  function chooseBrace(i) {
    if (phase !== "brace" || ev.brace !== null) return;
    ev.brace = i; ev.braceAt = phaseT;
    const o = BRACE_OPTS[i];
    if (o.ok) { log(`Brace 자세 + 충격 구령 (${phaseT.toFixed(1)}초)`, "ok"); say("머리 숙여! 자세 낮춰!"); }
    else { log("충격 대비 판단 오류 · " + o.why, "bad"); ev.crewHurt = i === 0 || i === 3; }
    impact();
  }

  // ---------- 단계: 충격 ----------
  function impact() {
    if (ev.brace === null) { log("판단 시간 초과 · Brace 구령 없음", "bad"); }
    $("simActions").classList.remove("stack");
    phase = "impact"; phaseT = 0;
    renderSteps();
    shake = 1.6; flash = 1;
    SND.impact();
    if (navigator.vibrate) try { navigator.vibrate([150, 60, 260]); } catch { /* 진동 미지원 */ }
    banner("💥 충돌!", "bad");
    panel("충돌", "<p>기체가 활주로에 부딪히며 크게 흔들립니다…</p>");
    actions([]);
    // 충격 부상
    for (const p of pax) {
      if (!p.belted) { p.injured = true; p.why = "벨트 미착용으로 충격 시 좌석 밖으로 튕겨 나감"; ev.impactInj++; }
    }
    const braced = ev.brace !== null && BRACE_OPTS[ev.brace].ok;
    if (!braced) {
      const n = 5;
      const pool = pax.filter((p) => !p.injured);
      for (let k = 0; k < n; k++) { const p = pool[Math.floor(rnd() * pool.length)]; if (p && !p.injured) { p.injured = true; p.why = "Brace 구령을 듣지 못해 충격 자세 없이 부딪힘"; ev.impactInj++; } }
    }
    if (ev.crewHurt) log("승무원이 충격 중 이동하다 다침 · 이후 지휘가 늦어짐", "bad");
    if (ev.impactInj) log(`충격으로 승객 ${ev.impactInj}명 부상`, "bad");
  }

  // ---------- 단계: 정지 후 판단 ----------
  function toStopped() {
    phase = "stopped"; phaseT = 0; clock = 0;
    renderSteps();
    banner("기장 방송: \"좌석에서 대기하십시오. Remain seated.\"", "info");
    SND.chime();
    // 출구마다 승무원이 동시에 창밖을 보고 보고한다 (1.5~4초, 다친 승무원은 늦음)
    for (const e of exits) e.reportAt = 1.5 + rnd() * 2.5 + (ev.crewHurt && e.id === "L1" ? 4 : 0);
    log("기체 정지 · 조종실: 좌석에서 대기 지시");
    if (sc.fire) setTimeout(() => { if (phase === "stopped" || phase === "evac") log("타는 냄새가 나기 시작합니다", "warn"); }, 3000);
    panel("③ 기체 정지 · 상황 판단", `<p>조종실은 <b>좌석 대기</b>를 지시했습니다. 하지만 조종실은 객실 밖 상황을 다 볼 수 없습니다.</p>
      <p>출구마다 승무원이 동시에 창밖을 보고 <b>출구판</b>에 보고합니다. 보고를 보고 출구마다 <b>열기</b> 또는 <b>막기</b>를 정해 두세요. 탈출을 개시하면 모든 출구가 한꺼번에 실행됩니다.</p>
      <p>생명이 위험한 상황이면 조종실에 보고하고, 필요하면 직접 탈출을 개시할 수 있습니다.</p>`);
    renderDoors();
    renderStoppedActions();
  }
  function renderStoppedActions() {
    actions([
      { label: ev.reported !== null ? "조종실 보고 완료" : "📞 조종실에 보고 (화재·연기·손상)", disabled: ev.reported !== null, on: report },
      { label: "📣 탈출 개시: \"벨트 풀어! 짐 버려! 나와!\"", primary: true, on: () => startEvac("crew") },
    ]);
  }
  function report() {
    if (ev.reported !== null) return;
    ev.reported = clock;
    const seen = exits.filter((e) => e.assessed && e.hazard !== "clear" && e.hazard !== "slideIn" && e.hazard !== "jammed");
    if (seen.length) {
      log(`조종실에 보고: ${seen.map((e) => e.id + " " + HAZARD_INFO[e.hazard].label).join(", ")}`, "ok");
      setTimeout(() => {
        if (phase !== "stopped") return;
        log("조종실: \"확인. EVACUATE, EVACUATE!\"", "ok");
        SND.chime();
        startEvac("cockpit");
      }, 4000 / S.speed);
    } else {
      log("조종실에 보고했지만 구체적인 위험(위치·종류)을 확인하지 않아 조종실이 판단을 미룸", "warn");
    }
    renderStoppedActions();
  }

  // ---------- 단계: 탈출 ----------
  function startEvac(by) {
    if (phase !== "stopped") return;
    ev.initiatedBy = by; ev.initiatedAt = clock;
    phase = "evac"; phaseT = 0;
    renderSteps();
    const cmd = by === "crew";
    SND.alarm();
    if (cmd) { ev.commandAt = clock; say("벨트 풀어! 짐 버려! 나와!"); SND.stir(); log("승무원 판단으로 탈출 개시 · 구령 \"벨트 풀어! 짐 버려! 나와!\"", "ok"); }
    else if (by === "cockpit") log("조종실 지시로 탈출 개시");
    else log("정지 90초 후에야 조종실이 탈출을 지시함", "bad");
    banner("탈출 진행 중 · 출구판에서 고장 난 출구를 바로 막으세요", "info");
    // 정해 둔 계획대로 모든 출구를 동시에 실행
    const planned = exits.filter((e) => e.plan);
    for (const e of exits) {
      if (e.plan === "open") e.pendingOpen = clock + 0.3 + rnd() * 0.8;
      else if (e.plan === "block") { e.state = "blocked"; e.blockedAt = clock; }
      else e.selfAt = clock + 7;
    }
    if (planned.length) log(`출구 지시 동시 실행 · 개방 ${exits.filter((e) => e.plan === "open").map((e) => e.id).join(", ") || "없음"} / 차단 ${exits.filter((e) => e.plan === "block").map((e) => e.id).join(", ") || "없음"}`, "ok");
    if (planned.length < exits.length) log(`지시를 받지 못한 출구 ${exits.length - planned.length}곳은 승무원이 7초 뒤 스스로 판단합니다`, "warn");
    renderDoors();
    for (const p of pax) {
      if (p.state !== "seated") continue;
      p.delay = cmd ? between(0.5, 2.5) : between(3, 9);
      if (ev.crewHurt) p.delay += 3;
      p.state = "wait";
    }
    panel("④ 탈출 지휘", `<p>정해 둔 대로 출구가 동시에 열립니다. 열고 나서야 드러나는 고장(슬라이드 이상, 문 변형)이 생기면 출구판에서 <b>막기</b>를 눌러 바로 재유도하세요.</p>
      <p class="muted small">갈색 가방을 든 승객은 짐을 챙기고 있어 느립니다. '짐 버려!' 구령으로 줄일 수 있어요.</p>`);
    renderEvacActions();
  }
  function renderEvacActions() {
    const list = [];
    if (ev.commandAt === null) list.push({ label: "📣 구령: \"벨트 풀어! 짐 버려! 나와!\"", primary: true, on: giveCommand });
    list.push({ label: "🧳 \"짐 버려!\"", on: dropBags, id: "simDrop" });
    list.push({ label: "↔ 혼잡 출구 분산", on: spreadCrowded });
    list.push({ label: S.speed === 1 ? "⏩ 2배속" : "▶ 1배속", on: () => { S.speed = S.speed === 1 ? 2 : 1; renderEvacActions(); } });
    actions(list);
  }
  function giveCommand() {
    if (ev.commandAt !== null) return;
    ev.commandAt = clock;
    say("벨트 풀어! 짐 버려! 나와!"); SND.stir();
    log("구령 \"벨트 풀어! 짐 버려! 나와!\"", "ok");
    for (const p of pax) if (p.state === "wait") p.delay = Math.min(p.delay, between(0.3, 1.8));
    for (const p of pax) if (p.lug && rnd() < 0.5) p.dropped = true;
    renderEvacActions();
  }
  let dropCool = 0;
  function dropBags() {
    if (dropCool > 0) return;
    dropCool = 5;
    ev.dropCmds++;
    say("짐 버려!");
    let n = 0;
    for (const p of pax) if (p.lug && !p.dropped && p.state !== "out" && rnd() < 0.75) { p.dropped = true; n++; }
    log(`"짐 버려!" · 승객 ${n}명이 짐을 내려놓음`, n ? "ok" : "");
  }

  // 혼잡한 출구에서 승객을 다른 열린 출구로 나눠 보낸다 (문 앞 몇 명만 남김)
  function spreadExit(e, quiet) {
    if (e.state !== "open" && e.state !== "opening") return 0;
    const others = exits.filter((x) => x !== e && usable(x));
    if (!others.length) { if (!quiet) log(`${e.id}: 보낼 다른 열린 출구가 없습니다`, "warn"); return 0; }
    const keep = 4;
    const moved = e.queue.splice(keep);
    for (const p of pax) if (p.exit === e && p.state === "move") moved.push(p);
    for (const p of moved) { p.state = "move"; p.exit = null; p.path = []; p.avoid = e; p.avoidUntil = clock + 12; p.reTimer = 0; }
    e.spreadUntil = clock + 5;
    ev.spread++;
    say("이쪽 붐빕니다! 저쪽 출구로!", [e.id]);
    log(`${e.id} 분산 유도 · 승객 ${moved.length}명을 다른 출구로 보냄`, moved.length ? "ok" : "");
    return moved.length;
  }
  function spreadCrowded() {
    const open = exits.filter((e) => usable(e));
    if (open.length < 2) { log("분산할 다른 열린 출구가 없습니다", "warn"); return; }
    const avg = open.reduce((a, e) => a + e.queue.length, 0) / open.length;
    const crowded = open.filter((e) => e.queue.length >= 8 && e.queue.length > avg + 4);
    if (!crowded.length) { log("지금은 크게 붐비는 출구가 없습니다", ""); return; }
    for (const e of crowded) spreadExit(e, true);
  }

  // ---------- 출구 조작 ----------
  let popExit = null;
  function openExitSheet(e) {
    popExit = e;
    renderExitSheet();
    $("simExit").classList.remove("hidden");
  }
  function closeExitSheet() { $("simExit").classList.add("hidden"); popExit = null; }
  function renderExitSheet() {
    const e = popExit; if (!e) return;
    $("seTitle").textContent = `${e.id} 출구 (${e.side === "L" ? "왼쪽" : "오른쪽"} ${e.id.slice(1)}번)`;
    const stateTxt = { closed: "닫힘", opening: "슬라이드 팽창 중…", open: "개방 · 사용 중", blocked: "차단 · 다른 출구로 재유도 중", failed: e.hazard === "jammed" ? "문이 열리지 않음!" : "슬라이드 기내 팽창 · 사용 불가!" }[e.state];
    $("seState").textContent = "상태: " + stateTxt;
    const look = $("seLook");
    look.textContent = e.assessed ? HAZARD_INFO[e.hazard].look : "아직 창밖을 확인하지 않았습니다.";
    look.className = "se-look" + (e.assessed && (e.hazard === "fire" || e.hazard === "debris") ? " bad" : e.assessed ? " ok" : "");
    const box = $("seActions");
    box.innerHTML = "";
    const add = (label, cls, on, disabled) => { const b = document.createElement("button"); b.className = "btn " + cls; b.textContent = label; b.disabled = !!disabled; b.addEventListener("click", on); box.appendChild(b); };
    if (!e.assessed) add("👀 창밖 확인", "primary", () => { assess(e); renderExitSheet(); });
    const canOpen = phase === "evac" && (e.state === "closed" || e.state === "blocked");
    add("개방 (슬라이드 팽창)", e.assessed && e.hazard !== "fire" && e.hazard !== "debris" ? "primary" : "ghost", () => { openExit(e); closeExitSheet(); }, !canOpen);
    add("차단 · \"이쪽 출구 사용 불가! 저쪽으로!\"", "danger", () => { blockExit(e); closeExitSheet(); }, e.state === "blocked");
    $("seNote").textContent = phase === "stopped" ? "탈출 개시 전에는 출구를 열 수 없습니다. 먼저 창밖을 확인해 두세요." : "";
  }
  function assess(e) {
    if (e.assessed) return;
    e.assessed = true; e.assessedAt = clock;
    const bad = e.hazard === "fire" || e.hazard === "debris";
    log(`${e.id} 승무원 보고: ${bad ? HAZARD_INFO[e.hazard].label + "!" : "창밖 이상 없음"}`, bad ? "warn" : "");
  }
  function openExit(e) {
    if (phase !== "evac") return;
    if (!e.assessed) e.unassessedOpen = true;
    e.openedAt = clock;
    SND.door(); if (e.hazard !== "jammed") SND.inflate();
    if (e.hazard === "jammed") {
      e.state = "opening"; e.timer = 2;
      log(`${e.id} 개방 시도`);
    } else {
      e.state = "opening"; e.timer = 6;
      log(`${e.id} 개방 · 슬라이드 팽창 중${e.assessed ? "" : " (창밖 확인 없이 개방)"}`, e.assessed ? "" : "warn");
    }
  }
  function blockExit(e) {
    const prev = e.state;
    e.state = "blocked"; e.blockedAt = clock;
    say("이쪽 출구 사용 불가! 저쪽으로!", [e.id]);
    log(`${e.id} 차단 · 승객을 다른 출구로 재유도`, prev === "failed" || e.hazard === "fire" || e.hazard === "debris" ? "ok" : "");
    redirectFrom(e);
  }
  function redirectFrom(e) {
    for (const p of e.queue) { p.state = "move"; p.exit = null; p.path = []; }
    e.queue = [];
    for (const p of pax) if (p.exit === e) { p.exit = null; p.path = []; }
  }

  // ---------- 승객 이동 ----------
  const doorY = (e) => (e.side === "L" ? 0.8 : W - 0.8);
  const nearestAisle = (y) => (Math.abs(y - AISLES[0]) < Math.abs(y - AISLES[1]) ? AISLES[0] : AISLES[1]);
  function usable(e) { return e.state === "open" || e.state === "opening"; }
  function chooseExit(p) {
    let best = null, bestC = Infinity;
    for (const e of exits) {
      if (!usable(e)) continue;
      const ay = e.side === "L" ? AISLES[0] : AISLES[1];
      let c = Math.abs(p.x - e.x) + Math.abs(p.y - ay) * 0.5 + e.queue.length * 0.9 + (e.state === "opening" ? e.timer * 1.1 : 0) + rnd() * 2;
      if (p.avoid === e && clock < p.avoidUntil) c += 80;   // 분산 유도로 돌려보낸 승객
      else if (clock < e.spreadUntil) c += 8;               // 승무원이 다른 출구로 보내는 중
      if (c < bestC) { bestC = c; best = e; }
    }
    return best;
  }
  function planPath(p, e) {
    const ay = Math.abs(p.x - e.x) < 2.5 ? p.y : nearestAisle(p.y);
    const ay2 = e.side === "L" ? AISLES[0] : AISLES[1];
    p.path = [];
    if (Math.abs(p.x - e.x) >= 2.5) p.path.push({ x: p.x, y: ay }, { x: e.x + (rnd() - 0.5) * 1.2, y: ay });
    p.path.push({ x: e.x, y: ay2 }, { x: e.x, y: doorY(e) });
  }
  function stepPax(p, dt) {
    if (p.state === "out" || p.state === "seated" || p.state === "queue") return;
    if (p.state === "wait") {
      p.delay -= dt;
      if (p.delay > 0) return;
      p.state = "move";
    }
    p.reTimer -= dt;
    if (!p.exit || !usable(p.exit) || p.reTimer <= 0) {
      p.reTimer = 1.2;
      const e = chooseExit(p);
      if (e !== p.exit) { p.exit = e; if (e) planPath(p, e); }
    }
    if (!p.exit) return; // 열린 출구가 없으면 제자리에서 기다림
    let v = p.speed * (p.lug && !p.dropped ? 0.6 : 1) * (1 - smoke * 0.45) * (p.injured ? 0.7 : 1);
    let move = v * dt * 3.2;
    while (move > 0 && p.path.length) {
      const w = p.path[0], dx = w.x - p.x, dy = w.y - p.y, d = Math.hypot(dx, dy);
      if (d <= move) { p.x = w.x; p.y = w.y; move -= d; p.path.shift(); }
      else { p.x += (dx / d) * move; p.y += (dy / d) * move; move = 0; }
    }
    if (!p.path.length) { p.state = "queue"; p.exit.queue.push(p); }
    // 연기 노출
    if (smoke > 0.45) {
      p.exposure += dt * (smoke - 0.45);
      if (p.exposure > 4 && !p.injured) { p.injured = true; p.why = "탈출이 늦어져 짙은 연기를 들이마심"; }
    }
  }
  function stepExit(e, dt) {
    if (e.state === "opening") {
      e.timer -= dt;
      if (e.timer <= 0) {
        if (e.hazard === "slideIn" || e.hazard === "jammed") {
          e.state = "failed"; e.failedAt = clock;
          banner(`${e.id}: ${e.hazard === "jammed" ? "문이 변형되어 열리지 않습니다!" : "슬라이드가 기내 쪽으로 팽창했습니다!"} 출구를 막고 승객을 돌려보내세요`, "bad");
          log(`${e.id} ${e.hazard === "jammed" ? "문 변형 · 열리지 않음" : "슬라이드 기내 팽창 · 사용 불가"}`, "bad");
          SND.fail();
        } else {
          e.state = "open";
          log(`${e.id} 슬라이드 팽창 완료 · 사용 가능`, e.hazard === "fire" ? "bad" : "ok");
          if (e.hazard === "fire") banner(`${e.id}: 열린 출구로 불길과 연기가 들어옵니다!`, "bad");
          if (e.hazard === "debris") banner(`${e.id}: 슬라이드가 잔해에 찢겨 기울었습니다!`, "bad");
        }
      }
    }
    if (e.state === "failed" && e.queue.length && clock - e.failedAt > 12) {
      // 아무도 막지 않으면 승객끼리 밀치며 스스로 돌아섬
      ev.autoRedirect++;
      const n = Math.min(3, e.queue.length);
      for (let k = 0; k < n; k++) { const p = e.queue[k]; if (!p.injured) { p.injured = true; p.why = "막히지 않은 고장 출구 앞에서 밀치다 다침"; } }
      log(`${e.id} 앞 승객들이 밀치며 스스로 돌아섬 · 부상 발생`, "bad");
      e.failedAt = clock; // 다시 12초 뒤 반복
      redirectFrom(e);
      e.state = "failed";
    }
    if (e.state !== "open") return;
    e.maxQueue = Math.max(e.maxQueue, e.queue.length);
    const imbalance = e.queue.length >= 15 && exits.some((x) => x !== e && x.state === "open" && x.queue.length < e.queue.length / 3);
    if (imbalance && !ev.crowded.includes(e.id)) ev.crowded.push(e.id);
    if (e.crowdHintAt > 0 && e.queue.length < 8 && $("simBanner").textContent.startsWith(e.id + " 출구에 승객이 몰렸")) banner("탈출 진행 중 · 출구판에서 고장 난 출구는 막고, 붐비는 출구는 분산하세요", "info");
    if (imbalance && clock - e.crowdHintAt > 12) {
      e.crowdHintAt = clock;
      banner(`${e.id} 출구에 승객이 몰렸습니다 · 출구판의 '분산'이나 '혼잡 출구 분산'을 눌러 다른 출구로 보내세요`, "warn");
    }
    e.svc -= dt;
    // 줄 서 있는 위치
    e.queue.forEach((p, i) => {
      const inward = e.side === "L" ? 1 : -1;
      const k = Math.min(i, 8);
      p.x = e.x + (i > 8 ? ((i - 8) % 2 ? 1 : -1) * Math.ceil((i - 8) / 2) * 0.9 : 0);
      p.y = doorY(e) + inward * k * 0.9;
    });
    if (e.svc <= 0 && e.queue.length) {
      const p = e.queue.shift();
      p.state = "out"; e.served++; p.outAt = clock; p.outExit = e; if (rnd() < 0.3) SND.swish();
      if (e.hazard === "fire" && !p.injured && rnd() < 0.45) { p.injured = true; p.why = `불이 난 ${e.id} 출구로 나가다 화상`; }
      if (e.hazard === "debris" && !p.injured && rnd() < 0.5) { p.injured = true; p.why = `잔해가 있는 ${e.id} 출구로 나가다 다침`; }
      let t = 1.05 / (e.hazard === "debris" ? 0.6 : 1);
      if (p.lug && !p.dropped) t += 1.5;
      e.svc = t;
    }
  }

  function update(dt) {
    phaseT += dt;
    shake = Math.max(0, shake - dt);
    flash = Math.max(0, flash - dt * 2);
    dropCool = Math.max(0, dropCool - dt);
    soundUpdate(dt);
    if (phase === "check" && phaseT >= CHECK_SECS) toBrace();
    if (phase === "brace" && phaseT >= BRACE_SECS) impact();
    if (phase === "impact") {
      // 충격으로 승객 위치가 조금 흔들림
      for (const p of pax) { p.x = p.sx + (rnd() - 0.5) * shake * 0.6; p.y = p.sy + (rnd() - 0.5) * shake * 0.6; }
      if (phaseT >= 2.2) { for (const p of pax) { p.x = p.sx; p.y = p.sy; } toStopped(); }
    }
    if (phase === "stopped" || phase === "evac") {
      const sdt = dt * S.speed;
      clock += sdt;
      if (sc.fire) {
        const openFire = exits.some((e) => e.state === "open" && e.hazard === "fire");
        smoke = Math.min(1, smoke + sdt * (0.0055 + (openFire ? 0.02 : 0)));
      }
      for (const e of exits) if (!e.assessed && e.reportAt !== null && clock >= e.reportAt) { assess(e); updateDoors(true); }
      if (phase === "stopped" && clock >= COCKPIT_AUTO) startEvac("late");
      if (phase === "evac") {
        for (const e of exits) {
          if (e.pendingOpen !== null && clock >= e.pendingOpen) { e.pendingOpen = null; if (e.state === "closed") openExit(e); }
          if (e.selfAt !== null && clock >= e.selfAt) {
            e.selfAt = null;
            if (e.state === "closed" && e.plan === null) {
              e.selfAct = true;
              if (e.hazard === "fire" || e.hazard === "debris") { e.state = "blocked"; e.blockedAt = clock; log(`${e.id} 승무원: 지시가 없어 스스로 판단 · 출구를 막음`, "warn"); }
              else { openExit(e); log(`${e.id} 승무원: 지시가 없어 스스로 판단 · 출구 개방`, "warn"); }
            }
          }
        }
        for (const e of exits) stepExit(e, sdt);
        for (const p of pax) stepPax(p, sdt);
        const left = pax.filter((p) => p.state !== "out").length;
        if (!left || clock > 300) finish();
      }
    }
  }

  // ---------- 그리기 ----------
  // 지붕을 걷어 낸 기체를 위에서 내려다본 모습. 바깥(활주로·날개·엔진) → 객실 바닥·좌석 → 사람 → 연기 → 바깥 위험 순으로 그린다.
  const cv = $("simCanvas");
  const ctx = cv.getContext("2d");
  let view = { vertical: false, s: 1, ox: 0, oy: 0, dpr: 1, w: 0, h: 0 };
  const NOSE = 17, TAIL = 20, SIDE = 13; // 객실 밖으로 그릴 여유(모형 단위)
  const SKIN = 1.3;                      // 동체 외피 두께
  function layout() {
    const wrap = cv.parentElement;
    const w = wrap.clientWidth - 16;
    const vertical = w < 560;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    let s, h, ox, oy;
    if (vertical) {
      // 휴대폰: 기수를 위로 세워 화면 높이에 맞춤. 날개는 양옆으로 잘려 보인다.
      // 사람이 알아볼 만큼 크게 그리되(최소 7px/단위), 꼬리 끝은 조금 잘라 높이를 줄인다
      const nose = 13, tail = 9;
      const fitW = (w - 40) / W;
      const fitH = Math.max(340, window.innerHeight - 230) / (L + nose + tail);
      s = Math.min(fitW, Math.max(7, fitH));
      h = s * (L + nose + tail);
      ox = (w - W * s) / 2; oy = s * nose;
    } else {
      s = w / (L + NOSE + TAIL); h = s * (W + SIDE * 2);
      ox = s * NOSE; oy = s * SIDE;
    }
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    cv.style.height = h + "px";
    view = { vertical, s, dpr, w, h, ox, oy };
    groundCache = null;
  }
  // 모형 좌표 → 화면 좌표 (CSS 픽셀)
  function toScreen(x, y) {
    const { vertical, s, ox, oy } = view;
    return vertical ? [ox + y * s, oy + x * s] : [ox + x * s, oy + (W - y) * s];
  }
  let sh = 0;
  function modelTransform() {
    const { vertical, s, ox, oy, dpr } = view;
    if (vertical) ctx.setTransform(0, s * dpr, s * dpr, 0, (ox + sh) * dpr, oy * dpr);
    else ctx.setTransform(s * dpr, 0, 0, -s * dpr, (ox + sh) * dpr, (oy + W * s) * dpr);
  }
  const now = () => performance.now() / 1000;
  function hash(n) { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

  // ---- 재사용 그림 ----
  function makeCanvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }
  const PUFF = (() => { // 연기 한 덩이
    const c = makeCanvas(64, 64), g = c.getContext("2d");
    const r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
    r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.45, "rgba(255,255,255,0.55)"); r.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = r; g.fillRect(0, 0, 64, 64); return c;
  })();
  const PUFF_DARK = (() => {
    const c = makeCanvas(64, 64), g = c.getContext("2d");
    const r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
    r.addColorStop(0, "rgba(28,26,26,0.95)"); r.addColorStop(0.5, "rgba(40,38,38,0.55)"); r.addColorStop(1, "rgba(50,48,48,0)");
    g.fillStyle = r; g.fillRect(0, 0, 64, 64); return c;
  })();
  const NOISE = (() => { // 지면 질감
    const c = makeCanvas(128, 128), g = c.getContext("2d"), d = g.createImageData(128, 128);
    for (let i = 0; i < d.data.length; i += 4) { const v = Math.random() * 40; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 34; }
    g.putImageData(d, 0, 0); return c;
  })();
  let groundCache = null;

  // 지면: 활주로(아스팔트)와 양옆 잔디
  function drawGround() {
    const { w, h, dpr } = view;
    if (!groundCache) {
      groundCache = makeCanvas(Math.round(w * dpr), Math.round(h * dpr));
      const g = groundCache.getContext("2d");
      g.fillStyle = "#243026"; g.fillRect(0, 0, groundCache.width, groundCache.height);
      // 활주로 띠 (모형 좌표: 기체가 중심선에서 조금 벗어나 멈춤)
      const band = (y0, y1, col) => {
        const [ax, ay] = toScreen(-200, y0), [bx, by] = toScreen(300, y1);
        g.fillStyle = col; g.fillRect(Math.min(ax, bx) * dpr, Math.min(ay, by) * dpr, Math.abs(bx - ax) * dpr, Math.abs(by - ay) * dpr);
      };
      band(-26, W + 34, "#3a3e45");
      band(-25.3, -24.6, "rgba(230,232,236,0.75)"); band(W + 32.6, W + 33.3, "rgba(230,232,236,0.75)");
      // 중심선 점선
      for (let x = -40; x < L + 60; x += 12) {
        const [ax, ay] = toScreen(x, W / 2 + 4.3), [bx, by] = toScreen(x + 6, W / 2 + 3.7);
        g.fillStyle = "rgba(235,236,238,0.7)"; g.fillRect(Math.min(ax, bx) * dpr, Math.min(ay, by) * dpr, Math.abs(bx - ax) * dpr, Math.abs(by - ay) * dpr);
      }
      // 착륙 바퀴 자국 (뒤쪽으로 길게)
      g.strokeStyle = "rgba(15,15,18,0.45)";
      for (const yy of [-7, W + 7, W / 2]) {
        g.lineWidth = Math.max(1, view.s * (yy === W / 2 ? 0.6 : 1.1)) * dpr;
        g.beginPath(); const [a, b] = toScreen(yy === W / 2 ? -9 : 52, yy); g.moveTo(a * dpr, b * dpr);
        for (let x = 60; x < L + 120; x += 8) { const [c, d] = toScreen(x, yy + Math.sin(x * 0.07) * 0.8); g.lineTo(c * dpr, d * dpr); }
        g.stroke();
      }
      g.fillStyle = g.createPattern(NOISE, "repeat"); g.fillRect(0, 0, groundCache.width, groundCache.height);
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(groundCache, sh * view.dpr, 0);
  }

  // 날개·엔진·수평꼬리날개 (모형 좌표, side=-1은 왼쪽 y<0)
  function wingPath(side) {
    const yb = side < 0 ? -SKIN : W + SKIN, f = (d) => (side < 0 ? yb - d : yb + d);
    ctx.beginPath();
    ctx.moveTo(35, yb); ctx.lineTo(70, f(60)); ctx.lineTo(77, f(60)); ctx.lineTo(60, f(9)); ctx.lineTo(58, yb); ctx.closePath();
  }
  function stabPath(side) {
    const c = W / 2, f = (d) => (side < 0 ? c - d : c + d);
    ctx.beginPath();
    ctx.moveTo(L + 4, f(3.2)); ctx.lineTo(L + 15, f(21)); ctx.lineTo(L + 19, f(21)); ctx.lineTo(L + 14, f(2.4)); ctx.closePath();
  }
  function drawAirframe() {
    // 그림자
    ctx.save(); ctx.translate(1.6, -1.6); ctx.fillStyle = "rgba(0,0,0,0.35)";
    for (const sd of [-1, 1]) { wingPath(sd); ctx.fill(); stabPath(sd); ctx.fill(); }
    fusePath(0); ctx.fill(); ctx.restore();
    // 날개
    for (const sd of [-1, 1]) {
      wingPath(sd);
      const yb = sd < 0 ? -SKIN : W + SKIN;
      const gr = ctx.createLinearGradient(40, yb, 60, yb + sd * 30);
      gr.addColorStop(0, "#c9ced6"); gr.addColorStop(1, "#aab1bc");
      ctx.fillStyle = gr; ctx.fill();
      ctx.strokeStyle = "rgba(60,70,85,0.55)"; ctx.lineWidth = 0.18; ctx.stroke();
      // 플랩 구분선
      ctx.strokeStyle = "rgba(70,80,95,0.45)"; ctx.lineWidth = 0.14;
      for (const k of [0.25, 0.55]) { const d0 = 9 + 51 * k; ctx.beginPath(); ctx.moveTo(60 - (60 - 77) * ((d0 - 9) / 51) - 3.2, yb + sd * d0); ctx.lineTo(60 - (60 - 77) * ((d0 + 9 - 9) / 51) - 3.2, yb + sd * (d0 + 9)); ctx.stroke(); }
      ctx.beginPath(); ctx.moveTo(56.5, yb + sd * 2); ctx.lineTo(73.5, yb + sd * 58); ctx.stroke();
      // 엔진 (날개 앞쪽 아래, 위에서 보면 날개 앞으로 튀어나옴)
      const ey = yb + sd * 10.5;
      ctx.fillStyle = "#8f97a3"; ctx.fillRect(38, ey - 0.6, 6, 1.2); // 파일런
      const eg = ctx.createLinearGradient(0, ey - 2.6, 0, ey + 2.6);
      eg.addColorStop(0, "#9aa2ae"); eg.addColorStop(0.5, "#e4e7ec"); eg.addColorStop(1, "#9aa2ae");
      ctx.fillStyle = eg;
      ctx.beginPath(); ctx.moveTo(30, ey - 2.5); ctx.lineTo(40.5, ey - 2.3); ctx.quadraticCurveTo(43, ey, 40.5, ey + 2.3); ctx.lineTo(30, ey + 2.5); ctx.quadraticCurveTo(29.3, ey, 30, ey - 2.5); ctx.fill();
      ctx.fillStyle = "#2a2f38"; ctx.fillRect(29.6, ey - 2.1, 0.7, 4.2); // 흡입구
    }
    // 수평꼬리날개
    for (const sd of [-1, 1]) { stabPath(sd); ctx.fillStyle = "#bfc5ce"; ctx.fill(); ctx.strokeStyle = "rgba(60,70,85,0.5)"; ctx.lineWidth = 0.16; ctx.stroke(); }
    // 동체 외피
    fusePath(0);
    const fg = ctx.createLinearGradient(0, -SKIN, 0, W + SKIN);
    fg.addColorStop(0, "#a9b0ba"); fg.addColorStop(0.12, "#eef1f4"); fg.addColorStop(0.88, "#eef1f4"); fg.addColorStop(1, "#a9b0ba");
    ctx.fillStyle = fg; ctx.fill();
    ctx.strokeStyle = "rgba(50,60,75,0.6)"; ctx.lineWidth = 0.2; ctx.stroke();
    // 수직꼬리날개 (위에서 보면 가는 띠)
    ctx.fillStyle = "#3c5a8c"; ctx.beginPath(); ctx.moveTo(L + 3, W / 2 - 0.5); ctx.lineTo(L + 19.5, W / 2 - 0.35); ctx.lineTo(L + 19.5, W / 2 + 0.35); ctx.lineTo(L + 3, W / 2 + 0.5); ctx.fill();
    // 조종석 창
    ctx.fillStyle = "#1d2633";
    ctx.beginPath(); ctx.moveTo(-12.2, W / 2 - 4.2); ctx.lineTo(-10.6, W / 2 - 4.8); ctx.lineTo(-10.6, W / 2 + 4.8); ctx.lineTo(-12.2, W / 2 + 4.2); ctx.closePath(); ctx.fill();
    // 객실 창문 (외피 띠 위의 작은 점)
    ctx.fillStyle = "rgba(40,50,64,0.8)";
    for (let x = 1; x < L - 1; x += 2.3) {
      if (EXIT_X.some((ex) => Math.abs(x - ex) < 2.4)) continue;
      ctx.fillRect(x - 0.35, -SKIN + 0.35, 0.7, 0.55); ctx.fillRect(x - 0.35, W + SKIN - 0.9, 0.7, 0.55);
    }
  }
  function fusePath(m) {
    const y0 = -SKIN - m, y1 = W + SKIN + m, c = W / 2;
    ctx.beginPath();
    ctx.moveTo(-1, y0); ctx.lineTo(L, y0);
    ctx.bezierCurveTo(L + 9, y0, L + 16, c - 4.5, L + 20, c - 1.6);
    ctx.lineTo(L + 20, c + 1.6);
    ctx.bezierCurveTo(L + 16, c + 4.5, L + 9, y1, L, y1);
    ctx.lineTo(-1, y1);
    ctx.bezierCurveTo(-9, y1, -15.5, c + 7.5, -16.5, c);
    ctx.bezierCurveTo(-15.5, c - 7.5, -9, y0, -1, y0);
    ctx.closePath();
  }

  // 객실 바닥·좌석·갤리
  function drawCabin(dark) {
    // 바닥 (카펫)
    ctx.fillStyle = "#28324a"; ctx.fillRect(-1, 0, L + 1.5, W);
    // 통로 카펫
    ctx.fillStyle = "#313c56";
    for (const ay of AISLES) ctx.fillRect(0, ay - 1.05, L, 2.1);
    for (const x of EXIT_X) ctx.fillRect(x - 1.7, 0, 3.4, W);
    // 카펫 무늬
    ctx.fillStyle = "rgba(255,255,255,0.025)";
    for (let x = 0; x < L; x += 1.5) for (let y = 0.7; y < W; y += 1.5) if ((Math.floor(x / 1.5) + Math.floor(y / 1.5)) % 2) ctx.fillRect(x, y, 0.4, 0.4);
    // 앞뒤 갤리·화장실
    const box = (x, y, w, h, top) => { ctx.fillStyle = "#5d6473"; ctx.fillRect(x, y, w, h); ctx.fillStyle = top; ctx.fillRect(x + 0.25, y + 0.25, w - 0.5, h - 0.5); ctx.strokeStyle = "rgba(0,0,0,0.35)"; ctx.lineWidth = 0.12; ctx.strokeRect(x, y, w, h); };
    box(-0.8, 7, 4.2, 10, "#8d939f");          // 앞 갤리
    box(L - 3.6, 7, 3.4, 10, "#8d939f");       // 뒤 갤리
    for (const [x0, x1] of [[26.2, 28.9], [54.6, 57.1], [86.2, 88.9]]) { box(x0, 0.2, x1 - x0, 2.4, "#c7ccd4"); box(x0, W - 2.6, x1 - x0, 2.4, "#c7ccd4"); } // 화장실
    // 좌석
    for (const [a, b] of BLOCKS) for (let x = a + 1; x <= b; x += ROW_GAP) for (const y of SEAT_Y) seat(x, y);
    // 객실 벽 안쪽 선
    ctx.fillStyle = "#c9ced6"; ctx.fillRect(-1, -0.35, L + 1.5, 0.35); ctx.fillRect(-1, W, L + 1.5, 0.35);
    ctx.fillStyle = "#6c7381"; ctx.fillRect(-1.2, 0, 0.4, W); ctx.fillRect(L + 0.4, 0, 0.4, W); // 조종실 문 쪽·뒤 벽
    // 조명: 충돌 뒤에는 일반 조명이 꺼지고 비상등만
    if (dark > 0) {
      ctx.fillStyle = `rgba(4,7,14,${0.3 * dark})`; ctx.fillRect(-1, 0, L + 1.5, W);
      // 바닥 유도등 (통로를 따라)
      for (const ay of AISLES) for (let x = 1.5; x < L - 1; x += 2.6) {
        const near = EXIT_X.some((ex) => Math.abs(x - ex) < 2);
        ctx.fillStyle = near ? `rgba(90,230,140,${0.85 * dark})` : `rgba(255,232,170,${0.75 * dark})`;
        ctx.fillRect(x - 0.18, ay - 1.0, 0.36, 0.22); ctx.fillRect(x - 0.18, ay + 0.78, 0.36, 0.22);
      }
    }
  }
  function seat(x, y) {
    // 좌석은 기수(-x)를 본다: 앞쪽이 방석, 뒤쪽이 등받이
    ctx.fillStyle = "#1c2a45"; ctx.fillRect(x - 0.85, y - 0.86, 1.75, 1.72);           // 그림자 틀
    ctx.fillStyle = "#3a5687"; ctx.fillRect(x - 0.8, y - 0.78, 1.2, 1.56);              // 방석
    ctx.fillStyle = "#2a4069"; ctx.fillRect(x + 0.4, y - 0.8, 0.5, 1.6);               // 등받이
    ctx.fillStyle = "#dfe3ea"; ctx.fillRect(x + 0.55, y - 0.42, 0.3, 0.84);            // 머리받이 커버
    ctx.fillStyle = "#16223a"; ctx.fillRect(x - 0.8, y - 0.86, 1.65, 0.12); ctx.fillRect(x - 0.8, y + 0.74, 1.65, 0.12); // 팔걸이
  }

  // ---- 사람 ----
  const CLOTH = ["#5b6b8c", "#8c5b5b", "#4f7a6a", "#7a6a4f", "#3e4a5e", "#9a8a7a", "#6a5a7a", "#2f3a4a", "#a07050", "#506080", "#7f8890", "#b08a6a", "#c2b8a3", "#3d5f4b"];
  const HAIR = ["#1d1a18", "#2b2420", "#3a2c22", "#5a4330", "#151515", "#8a8580", "#6b4a2c", "#c9b48a", "#2a2a2a"];
  // 위에서 본 사람: 어깨(타원) + 머리. ang은 바라보는 방향(모형 좌표). arms: 0 없음, 1 걷기, 2 양팔 벌려 막기, 3 한 팔로 방향 가리키기
  function person(x, y, ang, cloth, hair, opt = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
    const sc = (opt.scale || 1) * 1.22; ctx.scale(sc, sc);
    const sw = opt.walk ? Math.sin(opt.walk) : 0;
    ctx.globalAlpha = opt.alpha == null ? 1 : opt.alpha;
    // 그림자
    ctx.fillStyle = "rgba(0,0,0,0.28)"; ctx.beginPath(); ctx.ellipse(-0.08, 0.1, 0.5, 0.78, 0, 0, Math.PI * 2); ctx.fill();
    // 팔
    ctx.fillStyle = cloth;
    if (opt.arms === 1) { for (const sd of [-1, 1]) { ctx.beginPath(); ctx.ellipse(0.18 * sw * sd, sd * 0.62, 0.32, 0.15, 0, 0, Math.PI * 2); ctx.fill(); } }
    if (opt.arms === 2) { for (const sd of [-1, 1]) { ctx.fillRect(-0.1, sd > 0 ? 0.45 : -1.45, 0.24, 1.0); } }
    if (opt.arms === 3) { ctx.save(); ctx.rotate(-0.5); ctx.fillRect(0, 0.42, 1.25, 0.22); ctx.restore(); }
    // 몸통(어깨)
    ctx.beginPath(); ctx.ellipse(0, 0, 0.4, 0.68, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = opt.crew ? "rgba(214,178,92,0.95)" : "rgba(0,0,0,0.35)"; ctx.lineWidth = opt.crew ? 0.12 : 0.06; ctx.stroke();
    if (opt.crew) { // 승무원: 흰 블라우스 깃과 스카프
      ctx.fillStyle = "#f2f2f2"; ctx.beginPath(); ctx.moveTo(0.12, -0.2); ctx.lineTo(0.38, 0); ctx.lineTo(0.12, 0.2); ctx.fill();
      ctx.fillStyle = "#c9a24a"; ctx.fillRect(0.18, -0.06, 0.16, 0.12);
    }
    // 머리
    ctx.fillStyle = hair; ctx.beginPath(); ctx.arc(0.04, 0, 0.33, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,0.10)"; ctx.beginPath(); ctx.arc(0.1, -0.08, 0.14, 0, Math.PI * 2); ctx.fill();
    if (opt.crew) { ctx.fillStyle = hair; ctx.beginPath(); ctx.arc(-0.3, 0, 0.15, 0, Math.PI * 2); ctx.fill(); } // 쪽진 머리
    else { ctx.fillStyle = "#d9b48f"; ctx.beginPath(); ctx.arc(0.3, 0, 0.09, 0, Math.PI * 2); ctx.fill(); } // 코·이마 끝
    ctx.restore();
  }

  // 출구 슬라이드: 문에서 바깥으로 약간 뒤쪽(+x)을 향해 펼쳐진다
  const SLIDE_LEN = 12;
  function slideFrame(e) {
    const out = e.side === "L" ? -1 : 1;
    const bx = e.x, by = e.side === "L" ? -SKIN : W + SKIN;
    const dx = 0.3, dy = out, n = Math.hypot(dx, dy);
    return { bx, by, ux: dx / n, uy: dy / n, out };
  }
  function drawSlide(e, prog) {
    const f = slideFrame(e);
    const len = SLIDE_LEN * prog;
    if (len < 0.3) return;
    ctx.save(); ctx.translate(f.bx, f.by); ctx.rotate(Math.atan2(f.uy, f.ux));
    // 그림자
    ctx.fillStyle = "rgba(0,0,0,0.35)"; ctx.beginPath(); ctx.moveTo(0.6, -1.4); ctx.lineTo(len + 0.9, -2.1); ctx.lineTo(len + 0.9, 2.3); ctx.lineTo(0.6, 1.9); ctx.fill();
    // 몸체 (가장자리 튜브 + 미끄럼 면)
    const torn = e.hazard === "debris";
    ctx.fillStyle = torn ? "#c98a2e" : "#e8b92f";
    ctx.beginPath(); ctx.moveTo(0, -1.75); ctx.lineTo(len, -2.15); ctx.quadraticCurveTo(len + 0.9, 0, len, 2.15); ctx.lineTo(0, 1.75); ctx.closePath(); ctx.fill();
    ctx.fillStyle = torn ? "#d9a254" : "#f4d675";
    ctx.beginPath(); ctx.moveTo(0, -1.15); ctx.lineTo(len - 0.4, -1.5); ctx.lineTo(len - 0.4, 1.5); ctx.lineTo(0, 1.15); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "rgba(140,100,20,0.55)"; ctx.lineWidth = 0.1;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(len - 0.5, 0); ctx.stroke();               // 레인 구분선
    for (let k = 1.5; k < len - 0.5; k += 1.6) { ctx.beginPath(); ctx.moveTo(k, -1.9); ctx.lineTo(k, -1.25); ctx.moveTo(k, 1.25); ctx.lineTo(k, 1.9); ctx.stroke(); } // 튜브 마디
    if (torn && prog >= 1) { ctx.strokeStyle = "#5a3a10"; ctx.lineWidth = 0.18; ctx.beginPath(); ctx.moveTo(len * 0.55, -1.6); ctx.lineTo(len * 0.62, -0.6); ctx.lineTo(len * 0.58, 0.3); ctx.stroke(); }
    ctx.restore();
  }
  // 문: 닫힘이면 외피 안의 문짝, 열리면 바깥으로 밀려 나와 앞쪽으로 붙는다
  function drawDoor(e, t) {
    const out = e.side === "L" ? -1 : 1, base = e.side === "L" ? 0 : W;
    const openK = e.state === "closed" || e.state === "blocked" && !e.openedAt ? 0
      : e.hazard === "jammed" ? Math.min(0.12, (clock - (e.openedAt || clock)) * 0.1)
      : Math.min(1, (clock - (e.openedAt || clock)) / 1.2);
    // 문틀 (외피에 난 구멍)
    ctx.fillStyle = openK > 0.05 ? "#0d1118" : "#d5dae1";
    ctx.fillRect(e.x - 1.6, base + (out < 0 ? -SKIN : 0), 3.2, SKIN);
    ctx.strokeStyle = "rgba(40,50,64,0.8)"; ctx.lineWidth = 0.12; ctx.strokeRect(e.x - 1.6, base + (out < 0 ? -SKIN : 0), 3.2, SKIN);
    // 문짝
    const px = e.x - 1.6 - openK * 3.5, py = base + out * (SKIN * 0.5 + openK * 0.9);
    ctx.save(); ctx.translate(px + 1.6, py); ctx.rotate(openK * 0.08 * -out);
    ctx.fillStyle = "#e9ecf0"; ctx.fillRect(-1.6, -0.45, 3.2, 0.9);
    ctx.strokeStyle = "#4a5566"; ctx.lineWidth = 0.1; ctx.strokeRect(-1.6, -0.45, 3.2, 0.9);
    ctx.fillStyle = "#303846"; ctx.fillRect(-0.2, -0.12, 0.8, 0.24); // 손잡이
    ctx.restore();
    if (e.hazard === "jammed" && (e.state === "failed" || (e.state === "blocked" && e.failedAt))) { // 찌그러진 문
      ctx.strokeStyle = "#5a2020"; ctx.lineWidth = 0.14; ctx.beginPath();
      ctx.moveTo(e.x - 1.4, base + out * 0.2); ctx.lineTo(e.x - 0.4, base + out * 0.9); ctx.lineTo(e.x + 0.3, base + out * 0.3); ctx.lineTo(e.x + 1.3, base + out * 1.0); ctx.stroke();
    }
    // 출구 상태등 (객실 안쪽 벽)
    const blink = Math.floor(t * 3.3) % 2;
    const col = { closed: "#8794ab", opening: blink ? "#ffd21f" : "#8a7210", open: "#50d278", blocked: "#eb463c", failed: blink ? "#ff8a3d" : "#eb463c" }[e.state];
    const ly = base - out * 0.45;
    if (e.state !== "closed") { ctx.globalAlpha = 0.28; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(e.x, ly, 1.7, 0, Math.PI * 2); ctx.fill(); ctx.globalAlpha = 1; }
    ctx.fillStyle = col; ctx.fillRect(e.x - 1.5, ly - 0.22, 3.0, 0.44);
  }
  // 기내로 팽창한 슬라이드: 문 안쪽을 막은 노란 덩어리
  function drawSlideIn(e, prog) {
    const out = e.side === "L" ? -1 : 1, base = e.side === "L" ? 0 : W;
    const r = 3.3 * prog;
    ctx.save(); ctx.translate(e.x, base - out * (r * 0.75));
    ctx.fillStyle = "#e0a72c"; ctx.beginPath(); ctx.ellipse(0, 0, r * 1.05, r * 0.9, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#f2c957";
    for (const [a, b, rr] of [[-0.8, -0.5, 0.55], [0.7, 0.3, 0.5], [-0.2, 0.6, 0.45], [0.5, -0.6, 0.4]]) { ctx.beginPath(); ctx.ellipse(a * r, b * r, rr * r, rr * r * 0.7, a, 0, Math.PI * 2); ctx.fill(); }
    ctx.strokeStyle = "rgba(120,80,10,0.6)"; ctx.lineWidth = 0.12; ctx.beginPath(); ctx.ellipse(0, 0, r * 1.05, r * 0.9, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  // 바깥 위험: 불길·검은 연기, 잔해
  function drawHazard(e, t) {
    const f = slideFrame(e);
    const cx = e.x + 1.5, cy = f.by + f.out * 6.5;
    if (e.hazard === "fire") {
      // 연료 웅덩이 빛
      const g = ctx.createRadialGradient(cx, cy, 0.5, cx, cy, 9);
      g.addColorStop(0, "rgba(255,150,40,0.55)"); g.addColorStop(1, "rgba(255,90,20,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, 9, 0, Math.PI * 2); ctx.fill();
      // 불꽃
      for (let k = 0; k < 14; k++) {
        const a = hash(k + e.x) * Math.PI * 2, rr = hash(k * 3.1 + e.x) * 4.2;
        const fx = cx + Math.cos(a) * rr + Math.sin(t * 6 + k) * 0.5, fy = cy + Math.sin(a) * rr * 0.8 + Math.cos(t * 5 + k * 2) * 0.5;
        const size = 1.2 + hash(k + 9) * 1.6 + Math.sin(t * 9 + k) * 0.35;
        const fg = ctx.createRadialGradient(fx, fy, 0, fx, fy, size);
        fg.addColorStop(0, "rgba(255,245,200,0.95)"); fg.addColorStop(0.35, "rgba(255,170,40,0.85)"); fg.addColorStop(1, "rgba(220,50,10,0)");
        ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(fx, fy, size, 0, Math.PI * 2); ctx.fill();
      }
      // 검은 연기 (바람 따라 뒤쪽 바깥으로)
      for (let k = 0; k < 12; k++) {
        const u = ((t * 0.18 + k / 12) % 1);
        const px = cx + u * 26 + Math.sin(k * 1.7 + t * 0.6) * 1.5, py = cy + f.out * (u * 9) + Math.cos(k * 2.3) * 1.5;
        const r = 2.4 + u * 7;
        ctx.globalAlpha = 0.75 * (1 - u);
        ctx.drawImage(PUFF_DARK, px - r, py - r, r * 2, r * 2);
      }
      ctx.globalAlpha = 1;
    } else if (e.hazard === "debris") {
      for (let k = 0; k < 11; k++) {
        const px = cx - 3 + hash(k * 7 + e.x) * 9, py = cy - 3.5 + hash(k * 13 + e.x) * 7, r = 0.6 + hash(k * 5) * 1.4, a = hash(k * 3) * 6;
        ctx.save(); ctx.translate(px, py); ctx.rotate(a);
        ctx.fillStyle = k % 4 === 0 ? "#c9b26a" : k % 3 ? "#9aa1ab" : "#6d737c";
        ctx.beginPath(); ctx.moveTo(-r, -r * 0.4); ctx.lineTo(r * 0.8, -r * 0.7); ctx.lineTo(r, r * 0.3); ctx.lineTo(-r * 0.3, r * 0.6); ctx.closePath(); ctx.fill();
        ctx.strokeStyle = "rgba(20,20,25,0.6)"; ctx.lineWidth = 0.1; ctx.stroke(); ctx.restore();
      }
    }
  }
  // 객실 연기: 불이 난 쪽 출구 근처가 더 짙다
  const SMOKE_PUFFS = Array.from({ length: 46 }, (_, i) => ({ x: hash(i * 3.3) * L, y: hash(i * 7.7) * W, r: 5 + hash(i * 1.9) * 5, v: 0.3 + hash(i * 5.1) * 0.6, ph: hash(i) * 6 }));
  function drawSmoke(t) {
    if (smoke < 0.02) return;
    const fires = exits.filter((e) => e.hazard === "fire").map((e) => e.x);
    ctx.save(); ctx.beginPath(); ctx.rect(-1, 0, L + 1.5, W); ctx.clip();
    for (const p of SMOKE_PUFFS) {
      const x = (p.x + t * p.v * 1.6) % (L + 10) - 5, y = p.y + Math.sin(t * 0.3 + p.ph) * 1.5;
      const near = fires.length ? Math.max(...fires.map((fx) => Math.exp(-Math.abs(x - fx) / 26))) : 0.6;
      ctx.globalAlpha = Math.min(0.6, smoke * (0.25 + 0.75 * near) * 0.75);
      const r = p.r * (0.8 + smoke * 0.5);
      ctx.drawImage(PUFF, x - r, y - r, r * 2, r * 2);
    }
    ctx.restore(); ctx.globalAlpha = 1;
    ctx.fillStyle = `rgba(120,122,130,${Math.min(0.3, smoke * 0.32)})`; ctx.fillRect(-1, 0, L + 1.5, W);
  }

  // 승무원: 출구마다 한 명 (점프싯 → 탈출 때 문 옆)
  function drawCrew(t) {
    for (const e of exits) {
      const inward = e.side === "L" ? 1 : -1, base = e.side === "L" ? 0 : W;
      let x = e.x + 2.3, y = base + inward * 1.0, ang = 0, arms = 0, walk = 0;
      if (phase === "evac" || phase === "done") {
        if (e.state === "blocked") { x = e.x; y = base + inward * 1.6; ang = e.side === "L" ? Math.PI / 2 : -Math.PI / 2; arms = 2; }
        else if (e.state === "open" || e.state === "opening") { x = e.x + 2.0; y = base + inward * 1.3; ang = Math.PI; arms = 3; }
        else if (e.state === "failed") { x = e.x + 2.0; y = base + inward * 2.2; ang = Math.PI; arms = 0; }
        else { x = e.x + 2.0; y = base + inward * 1.2; ang = e.side === "L" ? Math.PI / 2 : -Math.PI / 2; }
      }
      if (phase === "check" && e.id === "L1") { x = 8 + (phaseT * 4.5) % 80; y = AISLES[0]; ang = 0; walk = t * 9; arms = 1; } // 점검하며 걷는 사무장
      e.crewX = x; e.crewY = y;
      person(x, y, ang, "#22345c", "#17130f", { crew: true, arms, walk });
    }
  }
  function drawPax(t) {
    const blink = Math.floor(t * 3.3) % 2;
    for (const p of pax) {
      if (p.state === "out") continue;
      const dx = p.x - (p.px ?? p.x), dy = p.y - (p.py ?? p.y);
      const moving = Math.hypot(dx, dy) > 0.0005;
      if (moving) { p.ang = Math.atan2(dy, dx); p.walk = (p.walk || 0) + Math.hypot(dx, dy) * 4.5; }
      p.px = p.x; p.py = p.y;
      const seated = p.state === "seated" || p.state === "wait" || phase === "check" || phase === "brace" || phase === "impact";
      let ang = seated ? Math.PI : (p.ang ?? Math.PI);
      if (p.state === "queue") ang = p.exit && p.exit.side === "L" ? -Math.PI / 2 : Math.PI / 2;
      const braced = (phase === "brace" && ev.brace !== null && BRACE_OPTS[ev.brace].ok) || phase === "impact";
      // 표시용 고리
      if (phase === "check" && !p.belted) {
        ctx.strokeStyle = blink ? "#ff9a3d" : "rgba(255,190,120,0.6)"; ctx.lineWidth = 0.3;
        ctx.beginPath(); ctx.arc(p.x, p.y, 1.15, 0, Math.PI * 2); ctx.stroke();
      }
      if (p.injured) { ctx.fillStyle = "rgba(235,70,60,0.35)"; ctx.beginPath(); ctx.arc(p.x, p.y, 1.0, 0, Math.PI * 2); ctx.fill(); }
      person(p.x - (seated ? 0.05 : 0), p.y, ang, p.injured ? "#b8443c" : p.cloth, p.hair, { arms: moving && !seated ? 1 : 0, walk: p.walk, scale: braced && seated ? 0.9 : 1 });
      if (braced && seated) { ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.fillRect(p.x - 0.75, p.y - 0.5, 0.35, 1.0); } // 앞으로 숙인 자세
      // 가방
      if (p.lug && !p.dropped && (phase === "evac") && p.state !== "seated" && p.state !== "wait") {
        const a = (p.ang ?? 0) + Math.PI / 2, bx = p.x + Math.cos(a) * 0.85, by = p.y + Math.sin(a) * 0.85;
        ctx.save(); ctx.translate(bx, by); ctx.rotate(p.ang ?? 0);
        ctx.fillStyle = "#6b4a2a"; ctx.fillRect(-0.45, -0.3, 0.9, 0.6); ctx.strokeStyle = "#ffd21f"; ctx.lineWidth = 0.12; ctx.strokeRect(-0.45, -0.3, 0.9, 0.6);
        ctx.restore();
      }
    }
  }
  // 슬라이드를 타고 내려가 멀리 걸어가는 승객
  function drawEscapees() {
    for (const p of pax) {
      if (p.state !== "out" || p.outAt == null) continue;
      const u = clock - p.outAt;
      if (u > 5) continue;
      const f = slideFrame(p.outExit);
      const lane = p.lane * 0.7, qx = -f.uy, qy = f.ux;
      if (u < 1.3) { // 앉은 자세로 미끄러짐
        const d = 0.5 + (u / 1.3) * (SLIDE_LEN - 1);
        person(f.bx + f.ux * d + qx * lane, f.by + f.uy * d + qy * lane, Math.atan2(f.uy, f.ux), p.injured ? "#b8443c" : p.cloth, p.hair, { arms: 0, scale: 0.92 });
      } else { // 슬라이드 끝에서 멀리 걸어감
        const k = u - 1.3, d = SLIDE_LEN + 0.8;
        const x = f.bx + f.ux * d + k * 2.2, y = f.by + f.uy * d + f.out * k * 1.6 + p.lane * 1.2;
        person(x, y, Math.atan2(f.out * 1.6, 2.2), p.injured ? "#b8443c" : p.cloth, p.hair, { arms: 1, walk: k * 9, alpha: Math.max(0, 1 - (k - 2.4) / 1.3) });
      }
    }
  }

  function draw() {
    const { dpr, w, h } = view;
    const t = now();
    sh = shake > 0 ? (Math.random() - 0.5) * shake * 10 : 0;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    drawGround();
    modelTransform();
    // 출구 밖 위험 (확인했거나 열린 출구만): 바닥에 있으므로 기체보다 먼저
    for (const e of exits) if ((e.assessed || e.state === "open") && e.hazard === "debris") drawHazard(e, t);
    drawAirframe();
    const dark = phase === "impact" ? (Math.random() < 0.5 ? 1 : 0.3) : ["stopped", "evac", "done"].includes(phase) ? 1 : 0;
    drawCabin(dark);
    // 슬라이드·문
    for (const e of exits) {
      if (e.state === "open" || (e.state === "opening" && e.hazard !== "jammed" && e.hazard !== "slideIn")) {
        const prog = e.state === "open" ? 1 : Math.max(0, Math.min(1, (clock - e.openedAt - 1.0) / 4.8));
        drawSlide(e, prog);
      }
      drawDoor(e, t);
      if (e.hazard === "slideIn" && (e.state === "failed" || (e.state === "opening" && clock - e.openedAt > 1.2) || (e.state === "blocked" && e.failedAt))) {
        const prog = e.state === "opening" ? Math.min(1, (clock - e.openedAt - 1.2) / 3.5) : 1;
        drawSlideIn(e, prog);
      }
      if (e.state === "blocked") { // 차단 표시: 문 앞 빨간 띠
        const base = e.side === "L" ? 0 : W, inward = e.side === "L" ? 1 : -1;
        ctx.strokeStyle = "rgba(235,70,60,0.9)"; ctx.lineWidth = 0.32; ctx.setLineDash([0.7, 0.5]);
        ctx.beginPath(); ctx.moveTo(e.x - 1.8, base + inward * 2.9); ctx.lineTo(e.x + 1.8, base + inward * 2.9); ctx.stroke(); ctx.setLineDash([]);
      }
    }
    drawEscapees();
    drawPax(t);
    drawCrew(t);
    drawSmoke(t);
    for (const e of exits) if ((e.assessed || e.state === "open") && e.hazard === "fire") drawHazard(e, t);
    // 화면 좌표 글자 (출구 이름)
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.font = "800 12px system-ui, sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    for (const e of exits) {
      const off = view.vertical ? 4.6 : 4.2;
      const [sx, sy] = toScreen(e.x - (view.vertical ? 0 : 0), e.side === "L" ? -off : W + off);
      const bad = e.assessed && (e.hazard === "fire" || e.hazard === "debris");
      const tag = e.id + (e.assessed && e.state === "closed" ? (bad ? " ⚠" : " ✓") : "");
      const tw = ctx.measureText(tag).width + 12;
      ctx.fillStyle = bad ? "rgba(120,20,15,0.85)" : e.state === "open" ? "rgba(20,90,45,0.85)" : e.state === "blocked" || e.state === "failed" ? "rgba(120,20,15,0.85)" : "rgba(10,18,34,0.78)";
      roundRect(sx - tw / 2, sy - 10, tw, 20, 10); ctx.fill();
      ctx.fillStyle = "#fff"; ctx.fillText(tag, sx + sh, sy);
    }
    const [nx, ny] = toScreen(-6, W / 2);
    ctx.fillStyle = "rgba(30,38,52,0.85)"; ctx.font = "700 11px system-ui, sans-serif"; ctx.fillText("조종실", nx + sh, ny);
    if (flash > 0) { ctx.fillStyle = `rgba(255,240,220,${flash * 0.6})`; ctx.fillRect(0, 0, w, h); }
    drawBubbles();
    if (popExit) drawWindowView(popExit, t, $("seView"));
    if (!$("simDoors").classList.contains("hidden")) for (const e of exits) { const c = doorEls[e.id] && doorEls[e.id].cv; if (c && c.offsetParent) drawWindowView(e, t, c); }
  }
  function roundRect(x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }

  // 출구 확인 창: 문 창(뷰포트)으로 본 바깥
  function drawWindowView(e, t, c) {
    if (!c) return;
    const mini = c.width / c.height > 2.4;
    const g = c.getContext("2d"), W2 = c.width, H2 = c.height, kk = mini ? H2 / 150 : H2 / 260;
    // 객실 벽
    const wall = g.createLinearGradient(0, 0, 0, H2); wall.addColorStop(0, "#d9d6cf"); wall.addColorStop(1, "#b9b5ad");
    g.fillStyle = wall; g.fillRect(0, 0, W2, H2);
    g.fillStyle = "rgba(0,0,0,0.06)"; for (let x = 0; x < W2; x += 6) g.fillRect(x, 0, 1, H2);
    // 문 테두리와 손잡이 표시
    g.strokeStyle = "#8f8a80"; g.lineWidth = 3; g.strokeRect(W2 * 0.18, 10, W2 * 0.64, H2 - 20);
    if (!mini) g.fillStyle = "#e8c23a", g.fillRect(W2 * 0.72, H2 * 0.55, 34, 12); if (!mini) { g.fillStyle = "#333"; g.font = "700 10px system-ui"; g.fillText("ARMED", W2 * 0.72 + 3, H2 * 0.55 + 10); }
    // 창
    const cx = W2 / 2, cy = mini ? H2 / 2 : H2 * 0.42, rw = 64 * kk, rh = 82 * kk;
    g.save(); g.beginPath(); g.ellipse(cx, cy, rw, rh, 0, 0, Math.PI * 2); g.clip();
    if (!e.assessed) {
      g.fillStyle = "#e9e6df"; g.fillRect(cx - rw, cy - rh, rw * 2, rh * 2); // 내려진 창 가리개
      g.fillStyle = "rgba(0,0,0,0.12)"; for (let y = cy - rh; y < cy + rh; y += 10) g.fillRect(cx - rw, y, rw * 2, 2);
    } else {
      // 하늘과 지면
      const sky = g.createLinearGradient(0, cy - rh, 0, cy); sky.addColorStop(0, "#7d8fa6"); sky.addColorStop(1, "#b7c2cf");
      g.fillStyle = sky; g.fillRect(cx - rw, cy - rh, rw * 2, rh);
      g.fillStyle = "#4a4f56"; g.fillRect(cx - rw, cy, rw * 2, rh);
      g.fillStyle = "#56704f"; g.fillRect(cx - rw, cy - 4, rw * 2, 8);
      g.fillStyle = "rgba(230,230,230,0.7)"; g.fillRect(cx - rw, cy + rh * 0.55, rw * 2, 4);
      if (e.hazard === "fire") {
        for (let k = 0; k < 9; k++) {
          const u = (t * 0.25 + k / 9) % 1, sx = cx - rw + hash(k) * rw * 2, sy = cy - u * rh * 1.2, r = 20 + u * 40;
          g.globalAlpha = 0.85 * (1 - u * 0.6); g.drawImage(PUFF_DARK, sx - r, sy - r, r * 2, r * 2);
        }
        g.globalAlpha = 1;
        for (let k = 0; k < 16; k++) {
          const fx = cx - rw + (k / 15) * rw * 2, fh = 30 + hash(k * 2) * 50 + Math.sin(t * 8 + k) * 10;
          const fg = g.createLinearGradient(0, cy + rh * 0.5, 0, cy + rh * 0.5 - fh);
          fg.addColorStop(0, "rgba(255,240,180,0.95)"); fg.addColorStop(0.4, "rgba(255,150,30,0.9)"); fg.addColorStop(1, "rgba(200,40,10,0)");
          g.fillStyle = fg; g.beginPath(); g.moveTo(fx - 12, cy + rh); g.quadraticCurveTo(fx + Math.sin(t * 7 + k) * 8, cy + rh * 0.5 - fh, fx + 12, cy + rh); g.fill();
        }
      } else if (e.hazard === "debris") {
        for (let k = 0; k < 9; k++) {
          const px = cx - rw + hash(k * 3) * rw * 2, py = cy + 10 + hash(k * 5) * rh * 0.8, r = 8 + hash(k * 7) * 16;
          g.save(); g.translate(px, py); g.rotate(hash(k) * 6);
          g.fillStyle = k % 3 ? "#a3aab3" : "#6f757e"; g.beginPath(); g.moveTo(-r, -r * 0.3); g.lineTo(r * 0.7, -r * 0.6); g.lineTo(r, r * 0.4); g.lineTo(-r * 0.4, r * 0.5); g.closePath(); g.fill();
          g.strokeStyle = "#2b2d31"; g.lineWidth = 1.5; g.stroke(); g.restore();
        }
      }
    }
    g.restore();
    // 창틀
    g.lineWidth = 9; g.strokeStyle = "#efece6"; g.beginPath(); g.ellipse(cx, cy, rw + 4, rh + 4, 0, 0, Math.PI * 2); g.stroke();
    g.lineWidth = 1.5; g.strokeStyle = "#9a958b"; g.beginPath(); g.ellipse(cx, cy, rw + 9, rh + 9, 0, 0, Math.PI * 2); g.stroke();
    if (e.assessed && e.hazard === "jammed") { // 충격으로 찌그러진 벽
      g.strokeStyle = "#5c5146"; g.lineWidth = 2;
      g.beginPath(); g.moveTo(W2 * 0.2, H2 * 0.8); g.lineTo(W2 * 0.3, H2 * 0.7); g.lineTo(W2 * 0.27, H2 * 0.6); g.lineTo(W2 * 0.36, H2 * 0.48); g.stroke();
      g.beginPath(); g.moveTo(W2 * 0.8, H2 * 0.15); g.lineTo(W2 * 0.73, H2 * 0.28); g.lineTo(W2 * 0.77, H2 * 0.36); g.stroke();
    }
    if (!e.assessed && !mini) { g.fillStyle = "#555"; g.font = "700 14px system-ui"; g.textAlign = "center"; g.fillText("창밖 확인 전", cx, cy + rh + 22); g.textAlign = "start"; }
  }

  // 구령 말풍선 (화면 좌표)
  function drawBubbles() {
    const tnow = performance.now();
    bubbles = bubbles.filter((b) => b.until > tnow);
    if (!bubbles.length) return;
    const { dpr } = view;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (const b of bubbles) {
      const a = Math.min(1, (b.until - tnow) / 400);
      const targets = b.ids ? exits.filter((e) => b.ids.includes(e.id)) : exits;
      ctx.globalAlpha = a;
      if (!b.ids) { // 모든 승무원이 함께 외침: 승무원마다 작은 표시 + 가운데 큰 말풍선
        for (const e of targets) { if (e.crewX == null) continue; const [x, y] = toScreen(e.crewX, e.crewY); ctx.fillStyle = "#ffd21f"; ctx.beginPath(); ctx.arc(x, y - 14, 6, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = "#1a1a1a"; ctx.font = "900 9px system-ui"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText("!", x, y - 14); }
        bubble(view.w / 2, view.vertical ? 70 : 36, "승무원 모두: " + b.text, true);
      } else for (const e of targets) { if (e.crewX == null) continue; const [x, y] = toScreen(e.crewX, e.crewY); bubble(x, y - 26, b.text, false); }
    }
    ctx.globalAlpha = 1;
  }
  function bubble(x, y, text, big) {
    ctx.font = `800 ${big ? 15 : 12}px system-ui, sans-serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    const w = Math.min(view.w - 16, ctx.measureText(text).width + 22), h = big ? 32 : 26;
    x = Math.max(w / 2 + 8, Math.min(view.w - w / 2 - 8, x)); y = Math.max(h / 2 + 4, y);
    ctx.fillStyle = "rgba(255,255,255,0.96)"; roundRect(x - w / 2, y - h / 2, w, h, 12); ctx.fill();
    ctx.beginPath(); ctx.moveTo(x - 6, y + h / 2 - 1); ctx.lineTo(x, y + h / 2 + 8); ctx.lineTo(x + 6, y + h / 2 - 1); ctx.fill();
    ctx.fillStyle = "#13203a"; ctx.fillText(text, x, y + 1);
  }

  // ---------- 출구판: 8개 출구의 승무원 보고와 지시를 한 화면에서 ----------
  const doorEls = {};
  function renderDoors() {
    const box = $("simDoors");
    if (!["stopped", "evac"].includes(phase)) { box.classList.add("hidden"); return; }
    box.classList.remove("hidden");
    if (!box.dataset.built) {
      box.dataset.built = "1";
      box.innerHTML = `<div class="sd-head"><b>출구판</b><span class="muted small">승무원 보고를 보고 출구마다 지시하세요</span></div><div class="sd-grid"></div>`;
      const grid = box.querySelector(".sd-grid");
      const order = ["R1", "R2", "R3", "R4", "L1", "L2", "L3", "L4"];
      for (const id of order) {
        const d = document.createElement("div");
        d.className = "door-card"; d.dataset.id = id; d.style.setProperty("--ord", String(["L1", "R1", "L2", "R2", "L3", "R3", "L4", "R4"].indexOf(id)));
        d.innerHTML = `<canvas width="240" height="84"></canvas><div class="dinfo"><div class="dh"><b>${id}</b><span class="st"></span></div><div class="rp"></div><div class="db"><button type="button" data-a="open">열기</button><button type="button" data-a="block">막기</button><button type="button" data-a="spread">분산</button></div></div>`;
        d.querySelector("canvas").addEventListener("click", () => openExitSheet(exitById(id)));
        d.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => doorAction(exitById(id), b.dataset.a)));
        grid.appendChild(d);
        doorEls[id] = { el: d, cv: d.querySelector("canvas"), st: d.querySelector(".st"), rp: d.querySelector(".rp"), bo: d.querySelector('[data-a="open"]'), bb: d.querySelector('[data-a="block"]'), bs: d.querySelector('[data-a="spread"]') };
      }
    }
    updateDoors(true);
  }
  function doorAction(e, a) {
    if (phase === "stopped") { e.plan = e.plan === a ? null : a; updateDoors(true); return; }
    if (phase !== "evac") return;
    if (a === "open" && (e.state === "closed" || e.state === "blocked")) { e.plan = "open"; e.selfAt = null; openExit(e); }
    if (a === "spread") { spreadExit(e); updateDoors(true); return; }
    if (a === "block" && e.state !== "blocked") { e.plan = "block"; e.selfAt = null; e.pendingOpen = null; blockExit(e); }
    updateDoors(true);
  }
  let doorsT = 0;
  function updateDoors(force) {
    if ($("simDoors").classList.contains("hidden")) return;
    const tn = performance.now();
    if (!force && tn - doorsT < 200) return;
    doorsT = tn;
    for (const e of exits) {
      const r = doorEls[e.id]; if (!r) continue;
      const bad = e.assessed && (e.hazard === "fire" || e.hazard === "debris");
      r.rp.textContent = !e.assessed ? "승무원이 창밖 확인 중…" : bad ? (e.hazard === "fire" ? "창밖 화재·검은 연기!" : "창밖 잔해, 슬라이드 공간 없음") : "창밖 이상 없음";
      const st = phase === "stopped" ? (e.plan === "open" ? "열기 지시" : e.plan === "block" ? "막기 지시" : "지시 없음")
        : { closed: e.pendingOpen !== null ? "여는 중" : "닫힘", opening: e.hazard === "jammed" ? "여는 중" : "슬라이드 팽창 중", open: `개방 · 대기 ${e.queue.length} · ${e.served}명 탈출`, blocked: "차단 · 재유도", failed: e.hazard === "jammed" ? "문이 안 열림!" : "슬라이드 기내 팽창!" }[e.state];
      r.st.textContent = st;
      r.el.className = "door-card" + (bad ? " bad" : e.assessed ? " ok" : "") + (e.state === "failed" ? " fail" : "") + (e.state === "open" ? " open" : "") + (e.state === "blocked" ? " blocked" : "");
      r.bo.classList.toggle("on", e.plan === "open"); r.bb.classList.toggle("on", e.plan === "block");
      r.bo.disabled = phase === "evac" && !(e.state === "closed" || e.state === "blocked");
      r.bb.disabled = phase === "evac" && e.state === "blocked";
      r.bs.hidden = phase !== "evac";
      r.bs.disabled = !(e.state === "open" && e.queue.length > 4);
      r.el.classList.toggle("crowd", e.state === "open" && e.queue.length >= 12);
    }
  }

  // 터치
  cv.addEventListener("click", (evt) => {
    const r = cv.getBoundingClientRect();
    const mx = evt.clientX - r.left, my = evt.clientY - r.top;
    if (phase === "check") {
      let best = null, bd = 18;
      for (const p of pax) { if (p.belted) continue; const [sx, sy] = toScreen(p.x, p.y); const d = Math.hypot(sx - mx, sy - my); if (d < bd) { bd = d; best = p; } }
      if (best) {
        best.belted = true; ev.found++;
        SND.belt();
        log(`좌석벨트 착용 안내 (${ev.found}/${UNBELTED})`, "ok");
        if (ev.found >= UNBELTED) setTimeout(toBrace, 400);
      }
      return;
    }
    if (phase === "stopped" || phase === "evac") {
      let best = null, bd = 30;
      for (const e of exits) {
        const pts = [toScreen(e.x, e.side === "L" ? 0 : W), toScreen(e.x, e.side === "L" ? -4.4 : W + 4.4)];
        for (const [sx, sy] of pts) { const d = Math.hypot(sx - mx, sy - my); if (d < bd) { bd = d; best = e; } }
      }
      if (best) openExitSheet(best);
    }
  });

  // ---------- 루프 ----------
  function loop() {
    cancelAnimationFrame(raf);
    lastTs = performance.now();
    const tick = (ts) => {
      const dt = Math.min(0.1, (ts - lastTs) / 1000);
      lastTs = ts;
      // 출구 확인 창이 열려 있으면 시간을 멈춘다 (창 안 버튼은 다시 그리지 않음)
      if (!document.hidden && $("simExit").classList.contains("hidden")) update(dt);
      draw();
      stats();
      updateDoors();
      if (phase !== "done" && phase !== "intro" && !$("sim").classList.contains("hidden")) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
  }

  // ---------- 결과 ----------
  function finish() {
    phase = "done";
    stopAmbient(); $("simDoors").classList.add("hidden");
    ev.endAt = clock;
    renderSteps();
    banner("");
    const out = pax.filter((p) => p.state === "out").length;
    const injured = pax.filter((p) => p.injured);
    const evacTime = ev.endAt;
    const afterInit = ev.endAt - (ev.initiatedAt ?? 0);
    log(`탈출 종료 · ${out}/${PAX}명 탈출`, out === PAX ? "ok" : "bad");

    const items = [];
    const add = (ok, title, detail) => items.push({ ok, title, detail });
    add(ev.found === UNBELTED ? 1 : ev.found >= UNBELTED - 2 ? 0 : -1, `착륙 전 벨트 점검 ${ev.found}/${UNBELTED}명`,
      ev.found === UNBELTED ? "모든 승객이 벨트를 맸습니다." : `찾지 못한 ${UNBELTED - ev.found}명이 충격 때 크게 다쳤습니다. 실제 214편 사고 사망자 3명 중 2명은 벨트를 매지 않은 승객이었습니다.`);
    const braced = ev.brace !== null && BRACE_OPTS[ev.brace].ok;
    add(braced ? 1 : -1, "충격 대비(Brace) 판단", braced ? `${ev.braceAt.toFixed(1)}초 만에 Brace 자세와 충격 구령을 했습니다.` : (ev.brace === null ? "시간 안에 판단하지 못했습니다. " : BRACE_OPTS[ev.brace].why + " ") + "정답은 '자신의 Brace 자세 + 머리 숙여! 자세 낮춰!'입니다.");
    const fireExits = exits.filter((e) => e.hazard === "fire" || e.hazard === "debris");
    const reportedOk = ev.reported !== null && fireExits.some((e) => e.assessed && e.assessedAt <= ev.reported);
    add(reportedOk ? 1 : ev.reported !== null ? 0 : -1, "조종실 보고", reportedOk ? `정지 ${ev.reported.toFixed(0)}초에 위험 위치와 종류를 보고했습니다.` : ev.reported !== null ? "보고는 했지만 창밖 확인 없이 해서 구체적인 정보가 없었습니다." : "외부 화재·연기를 조종실에 알리지 않았습니다. 조종실은 객실 밖을 다 볼 수 없습니다.");
    const it = ev.initiatedAt ?? 0;
    add(ev.initiatedBy === "late" ? -1 : it <= 30 ? 1 : 0, `탈출 개시 ${it.toFixed(0)}초 (${{ crew: "승무원 판단", cockpit: "조종실 지시", late: "90초 뒤 조종실 지시" }[ev.initiatedBy]})`,
      ev.initiatedBy === "late" ? "판단이 없어 탈출이 90초 늦어졌습니다. 실제 사고에서도 탈출 개시가 약 90초 늦어졌습니다." : it <= 30 ? "빠르게 탈출을 시작했습니다." : "탈출 개시가 늦었습니다. 생명을 위협하는 상황이면 즉시 보고하고 탈출을 개시합니다.");
    add(ev.commandAt !== null && ev.commandAt - it <= 3 ? 1 : ev.commandAt !== null ? 0 : -1, "탈출 구령", ev.commandAt !== null ? `"벨트 풀어! 짐 버려! 나와!" 구령으로 승객 반응이 빨라졌습니다.` : "구령이 없어 승객들이 머뭇거렸습니다.");
    for (const e of exits) {
      let ok, d;
      const opened = e.openedAt !== null;
      if (e.hazard === "fire" || e.hazard === "debris") {
        ok = opened ? -1 : e.selfAct ? 0 : 1;
        d = opened ? `${HAZARD_INFO[e.hazard].label}가 있는데 열었습니다${e.unassessedOpen ? " (승무원 보고 전에)" : ""}. 이 출구로 나간 승객이 다쳤습니다.` : e.selfAct ? "지시가 없어 승무원이 7초 뒤 스스로 막았습니다. 보고를 받으면 바로 '막기'를 지시하세요." : `승무원 보고(${HAZARD_INFO[e.hazard].label})를 받고 막도록 지시했습니다.`;
      } else if (e.hazard === "slideIn" || e.hazard === "jammed") {
        if (!opened) { ok = 0; d = "열지 않아 고장은 드러나지 않았습니다. 정상으로 보이는 출구는 열어 확인해야 합니다."; }
        else if (e.blockedAt !== null && e.failedAt !== null && e.blockedAt - e.failedAt <= 8) { ok = 1; d = `${HAZARD_INFO[e.hazard].label}를 보고 ${Math.max(0, e.blockedAt - e.failedAt).toFixed(0)}초 만에 막고 재유도했습니다.`; }
        else { ok = -1; d = `${HAZARD_INFO[e.hazard].label} 뒤 출구를 바로 막지 않아 승객이 몰렸습니다. 즉시 차단(Block)하고 다른 출구로 재유도(Redirect)합니다.`; }
      } else {
        ok = opened ? (e.unassessedOpen || e.selfAct ? 0 : 1) : -1;
        d = opened ? (e.unassessedOpen ? "안전한 출구였지만 승무원 보고 전에 열었습니다." : e.selfAct ? `지시가 없어 승무원이 7초 기다린 뒤 스스로 열었습니다(승객 ${e.served}명 탈출).` : "보고를 확인하고 동시에 열어 승객 " + e.served + "명을 탈출시켰습니다.") : "안전한 출구인데 막아서 탈출 시간이 늘었습니다.";
      }
      add(ok, `${e.id} 출구 · ${HAZARD_INFO[e.hazard].label}`, d);
    }
    const lugLeft = pax.filter((p) => p.lug && !p.dropped).length;
    if (ev.crowded.length) add(ev.spread ? 1 : 0, "출구 분산 유도", ev.spread ? `붐빈 출구(${ev.crowded.join(", ")})에서 ${ev.spread}번 분산 유도해 승객을 다른 출구로 보냈습니다.` : `${ev.crowded.join(", ")} 출구에 승객이 15명 넘게 몰렸는데 분산 유도를 하지 않았습니다. 붐비는 출구에서는 "이쪽 붐빕니다! 저쪽 출구로!"를 외쳐 승객을 나눠 보냅니다.`);
    add(lugLeft <= 6 ? 1 : 0, `휴대 수하물`, lugLeft <= 6 ? "짐을 챙기는 승객을 잘 통제했습니다." : `짐을 챙긴 승객 ${lugLeft}명 때문에 출구에서 시간이 늘었습니다. "짐 버려!"를 반복해 외치세요.`);

    const score = Math.max(0, Math.round(100 * items.reduce((s, i) => s + (i.ok === 1 ? 1 : i.ok === 0 ? 0.5 : 0), 0) / items.length));
    const why = {};
    for (const p of injured) why[p.why || "기타"] = (why[p.why || "기타"] || 0) + 1;

    lastReport = { scenario: sc.name, brief: sc.brief, score, out, total: PAX, injured: injured.length, evacTime, afterInit, initiatedBy: ev.initiatedBy, items, why };

    $("simMain").classList.add("hidden");
    const d = $("simDebrief");
    d.classList.remove("hidden");
    d.innerHTML = `
      <div class="sim-score"><div class="big">${score}<small>점</small></div>
        <div><div class="muted">시나리오 ${sc.id} · ${sc.name}</div>
        <div class="kpis">
          <span><b class="mono">${evacTime.toFixed(0)}초</b><i>정지 후 전원 탈출</i></span>
          <span><b class="mono">${afterInit.toFixed(0)}초</b><i>탈출 개시 후</i></span>
          <span><b class="mono">${out}/${PAX}</b><i>탈출 인원</i></span>
          <span><b class="mono">${injured.length}명</b><i>부상</i></span>
        </div></div></div>
      <p class="muted small">${afterInit <= 90 ? "탈출 개시 후 90초 안에 모두 나왔습니다." : "탈출 개시 후 90초를 넘겼습니다."} 항공기 인증 기준은 출구 절반만으로 90초 안에 전원 탈출하는 것입니다(교육용 단순화 모델).</p>
      <h2 class="h2">판단별 평가</h2>
      <div class="eval-list">${items.map((i) => `<div class="ev ${i.ok === 1 ? "ok" : i.ok === 0 ? "mid" : "no"}"><span class="mk">${i.ok === 1 ? "O" : i.ok === 0 ? "△" : "X"}</span><div><b></b><div class="muted"></div></div></div>`).join("")}</div>
      ${injured.length ? `<h2 class="h2">부상 원인</h2><ul class="why-list">${Object.entries(why).map(([k, v]) => `<li><b>${v}명</b> <span></span></li>`).join("")}</ul>` : ""}
      <div class="sim-end-actions">
        <button class="btn primary" id="simAsk">🤖 AI 교관에게 결과 해설 듣기</button>
        <button class="btn ghost" id="simRetry">같은 시나리오 다시</button>
        <button class="btn ghost" id="simOther">다른 시나리오</button>
      </div>`;
    const evs = d.querySelectorAll(".ev");
    items.forEach((it2, k) => { evs[k].querySelector("b").textContent = it2.title; evs[k].querySelector(".muted").textContent = it2.detail; });
    const wl = d.querySelectorAll(".why-list li span");
    Object.keys(why).forEach((k, i) => { wl[i].textContent = k; });
    $("simAsk").addEventListener("click", () => {
      if (window.FR_CHAT) window.FR_CHAT.open("방금 한 비상탈출 시뮬레이션 결과를 해설해 주세요. 잘한 점, 가장 크게 고쳐야 할 점, 실제 사고(214편) 교훈과의 연결을 알려 주세요.");
    });
    const cur = sc;
    $("simRetry").addEventListener("click", () => start(cur, ev.hiddenScenario));
    $("simOther").addEventListener("click", intro);
    draw();
  }

  // 챗봇에 넘겨 줄 현재 상황 요약
  function describe() {
    if (phase === "intro") return "시뮬레이션 화면 · 시나리오 선택 중";
    if (phase !== "done") {
      return `시뮬레이션 진행 중 · 단계: ${{ check: "착륙 전 점검", brace: "충격 대비", impact: "충돌", stopped: "정지 후 상황 판단", evac: "탈출 지휘" }[phase]} · 시나리오 ${ev.hiddenScenario ? "(무작위, 학생에게 비공개 — 위험 출구를 먼저 알려 주지 말 것)" : sc.name} · 정지 후 ${clock.toFixed(0)}초 · 확인한 출구: ${exits.filter((e) => e.assessed).map((e) => `${e.id}=${HAZARD_INFO[e.hazard].label === "슬라이드 기내 팽창" || HAZARD_INFO[e.hazard].label === "문 변형" ? "이상 없음" : HAZARD_INFO[e.hazard].label}`).join(", ") || "없음"}`;
    }
    const r = lastReport;
    return `시뮬레이션 결과 · 시나리오: ${r.scenario} (${r.brief})
점수 ${r.score}점 · 정지 후 전원 탈출 ${r.evacTime.toFixed(0)}초 · 탈출 개시 후 ${r.afterInit.toFixed(0)}초 · 탈출 ${r.out}/${r.total}명 · 부상 ${r.injured}명
판단별 평가:
${r.items.map((i) => `- [${i.ok === 1 ? "O" : i.ok === 0 ? "△" : "X"}] ${i.title}: ${i.detail}`).join("\n")}
부상 원인: ${Object.entries(r.why).map(([k, v]) => `${k} ${v}명`).join(", ") || "없음"}`;
  }

  // 자동 테스트용 좌표 조회 (화면 동작에는 영향 없음)
  window.__dbg = {
    unbelted: () => { const r = cv.getBoundingClientRect(); return pax.filter((p) => !p.belted).map((p) => { const [x, y] = toScreen(p.x, p.y); return [r.left + x, r.top + y]; }); },
    exits: () => { const r = cv.getBoundingClientRect(); return exits.map((e) => { const [x, y] = toScreen(e.x, e.side === "L" ? -4 : W + 4); return { id: e.id, sx: r.left + x, sy: r.top + y }; }); },
  };

  // ---------- 연결 ----------
  window.FR_SIM = {
    open() { show(); requestAnimationFrame(() => { layout(); intro(); }); },
    describe,
    active: () => !$("sim").classList.contains("hidden"),
  };
  $("simBack").addEventListener("click", () => {
    cancelAnimationFrame(raf);
    stopAmbient();
    phase = "intro";
    window.FR_APP && window.FR_APP.home();
  });
  $("simSound").addEventListener("click", () => {
    S.sound = !S.sound;
    $("simSound").textContent = S.sound ? "소리 켜짐" : "소리 꺼짐";
    $("simSound").setAttribute("aria-pressed", String(!S.sound));
    setMute();
  });
  $("seClose").addEventListener("click", closeExitSheet);
  $("simExit").addEventListener("click", (e) => { if (e.target === $("simExit")) closeExitSheet(); });
  window.addEventListener("resize", () => { if (!$("sim").classList.contains("hidden")) { layout(); draw(); } });
  document.querySelectorAll("[data-open-sim]").forEach((b) => b.addEventListener("click", () => window.FR_SIM.open()));
})();
