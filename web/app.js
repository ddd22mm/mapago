"use strict";
const $ = (id) => document.getElementById(id);
let game = null,
  selected = null,
  busy = false,
  resultShown = false,
  aiTimer = null,
  lastRoundSeq = null,
  ruleCatalog = null,
  baseRule = "mjsoul",
  pendingRules = {};
const AI_DELAY_MS = 1500;
let showTenpai = true;
try { showTenpai = localStorage.getItem("mapago.show-tenpai.v1") !== "off"; } catch {}
const modeNames = { east: "동풍전", hanchan: "반장전", kyoku: "한 국 연습" };
const roundName = (r) => `${{ E: "동", S: "남", W: "서", N: "북" }[r.bakaze]}${r.kyoku}국`;
const winds = ["東", "南", "西", "北"],
  names = ["나", "AI 1", "AI 2", "AI 3"];
const labels = {
  E: "동",
  S: "남",
  W: "서",
  N: "북",
  P: "백",
  F: "발",
  C: "중",
};
const numbers = ["", "一", "二", "三", "四", "五", "六", "七", "八", "九"];
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function code(id) {
  if (id >= 108)
    return ["E", "S", "W", "N", "P", "F", "C"][Math.floor((id - 108) / 4)];
  return `${Math.floor((id % 36) / 4) + 1}${["m", "p", "s"][Math.floor(id / 36)]}${[16, 52, 88].includes(id) ? "r" : ""}`;
}
function tileName(c) {
  if (labels[c]) return labels[c];
  return `${c[0]}${{ m: "만", p: "통", s: "삭" }[c[1]]}${c.endsWith("r") ? " (적도라)" : ""}`;
}
function tile(c, tag = "span") {
  const node = el(tag, "tile");
  node.setAttribute("aria-label", tileName(c));
  node.title = tileName(c);
  if (c.endsWith("r")) node.classList.add("red-five");
  if (labels[c]) {
    if (c === "F") node.classList.add("green");
    if (c === "C") node.classList.add("red");
    node.append(
      el(
        "span",
        "honor",
        { E: "東", S: "南", W: "西", N: "北", P: "白", F: "發", C: "中" }[c],
      ),
    );
  } else if (c[1] === "m") {
    node.append(
      el("span", "man-number", numbers[+c[0]]),
      el("span", "man-suit", "萬"),
    );
  } else {
    const n = +c[0],
      svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 36 54");
    svg.setAttribute("aria-hidden", "true");
    const pts =
      n === 1
        ? [[18, 27]]
        : n === 2
          ? [
              [18, 13],
              [18, 41],
            ]
          : n === 3
            ? [
                [10, 12],
                [18, 27],
                [26, 42],
              ]
            : n === 4
              ? [
                  [9, 13],
                  [27, 13],
                  [9, 41],
                  [27, 41],
                ]
              : n === 5
                ? [
                    [9, 12],
                    [27, 12],
                    [18, 27],
                    [9, 42],
                    [27, 42],
                  ]
                : n === 6
                  ? [
                      [9, 10],
                      [27, 10],
                      [9, 27],
                      [27, 27],
                      [9, 44],
                      [27, 44],
                    ]
                  : n === 7
                    ? [
                        [9, 9],
                        [18, 19],
                        [27, 9],
                        [9, 33],
                        [27, 33],
                        [9, 46],
                        [27, 46],
                      ]
                    : n === 8
                      ? [
                          [9, 8],
                          [27, 8],
                          [9, 21],
                          [27, 21],
                          [9, 34],
                          [27, 34],
                          [9, 47],
                          [27, 47],
                        ]
                      : [
                          [8, 9],
                          [18, 9],
                          [28, 9],
                          [8, 27],
                          [18, 27],
                          [28, 27],
                          [8, 45],
                          [18, 45],
                          [28, 45],
                        ];
    for (const [x, y] of pts) {
      const part = document.createElementNS(
        svg.namespaceURI,
        c[1] === "p" ? "circle" : "rect",
      );
      if (c[1] === "p") {
        part.setAttribute("cx", x);
        part.setAttribute("cy", y);
        part.setAttribute("r", n === 1 ? 10 : 4);
        part.setAttribute("fill", "none");
        part.setAttribute(
          "stroke",
          c.endsWith("r")
            ? "#be493b"
            : n === 1 || y === 27
              ? "#a84136"
              : "#264e63",
        );
        part.setAttribute("stroke-width", 2.5);
      } else {
        part.setAttribute("x", x - 2);
        part.setAttribute("y", y - 5);
        part.setAttribute("width", 4);
        part.setAttribute("height", 10);
        part.setAttribute("rx", 1.5);
        part.setAttribute("fill", c.endsWith("r") ? "#b94335" : "#276c50");
      }
      svg.append(part);
    }
    node.append(svg);
  }
  node.append(el("small", "tile-code", c));
  return node;
}
async function request(path, body) {
  const response = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(data.error || "대국에 연결할 수 없습니다.");
    error.status = response.status;
    throw error;
  }
  return data;
}
function error(message) {
  $("notice-text").textContent = message;
  $("notice").hidden = false;
}
function setBusy(value) {
  busy = value;
  $("new-game").disabled = value;
  $("confirm-start").disabled = value;
  $("table").setAttribute("aria-busy", String(value));
  if (value)
    for (const node of document.querySelectorAll(
      "#actions button, #hand button",
    ))
      node.disabled = true;
}
function actionText(a) {
  return (
    a.label +
    (a.tile ? ` · ${tileName(a.tile)}` : "") +
    (a.consumed.length ? ` (${a.consumed.map(tileName).join(" ")})` : "")
  );
}
function renderActions() {
  const actions = $("actions");
  actions.replaceChildren();
  if (!game) return;
  if (game.status === "thinking") {
    $("selected-label").textContent = "AI가 생각하고 있습니다 · 타패까지 약 1.5초";
    return;
  }
  if (game.status === "finished") {
    const b = el("button", "button primary", "대국 결과 보기");
    b.onclick = () => $("result-dialog").showModal();
    actions.append(b);
    return;
  }
  const discards = game.actions.filter((a) => a.kind === 0),
    available = discards.find((a) => a.tile_id === selected);
  $("selected-label").textContent = available
    ? `${tileName(available.tile)} 선택 · 타패하면 되돌릴 수 없어요.`
    : discards.length
      ? "버릴 패를 선택해 주세요."
      : "가능한 행동을 선택해 주세요.";
  for (const a of game.actions.filter((a) => a.kind !== 0)) {
    const b = el(
      "button",
      `button ${[4, 6].includes(a.kind) ? "primary" : "subtle"}`,
      actionText(a),
    );
    b.onclick = () => submit(a.id);
    b.disabled = busy;
    actions.append(b);
  }
  if (discards.length) {
    const b = el(
      "button",
      "button primary",
      available ? `${tileName(available.tile)} 타패` : "타패",
    );
    b.id = "discard";
    b.disabled = busy || !available;
    b.onclick = () => submit(available.id);
    actions.append(b);
  }
}
function eventText(e) {
  const who = names[e.actor] || "";
  return e.type === "dahai"
    ? `${who} · ${tileName(e.pai)} ${e.tsumogiri ? "쯔모기리" : "테다시"}`
    : e.type === "start_kyoku"
      ? `${roundName(e)} · ${e.honba}본장 시작`
      : e.type === "reach"
        ? `${who} · 리치 선언`
        : e.type === "reach_accepted"
          ? `${who} · 리치 확정`
          : e.type === "hora"
            ? `${who} · ${e.actor === e.target ? "쯔모 화료" : "론 화료"}`
            : e.type === "ryukyoku"
              ? `유국 · ${{ exhaustive_draw: "패산 소진", kyushukyuhai: "구종구패" }[e.reason] || "국 종료"}`
              : {
                  chi: `${who} · 치`,
                  pon: `${who} · 퐁`,
                  ankan: `${who} · 암깡`,
                  kakan: `${who} · 가깡`,
                  daiminkan: `${who} · 대명깡`,
                  dora: "새 도라 표시패",
                  end_game: "대국을 마쳤습니다",
                }[e.type];
}
function render() {
  if (!game) return;
  const s = game.state,
    done = game.status === "finished",
    hand = s.hands[0],
    discards = game.actions.filter((a) => a.kind === 0);
  $("table-empty").hidden = true;
  $("notice").hidden = true;
  $("round-label").textContent = roundName(game.round);
  $("mode-badge").textContent = modeNames[game.mode] || "한 국 연습";
  $("center-round").textContent =
    `${{ E: "東", S: "南", W: "西", N: "北" }[game.round.bakaze]}${numbers[game.round.kyoku]}局`;
  $("rule-label").textContent =
    `${game.rule === "tenhou" ? "천봉" : "작혼"}${Object.keys(game.rule_options || {}).length ? " · 사용자 설정" : " 프리셋"}`;
  const thinking = game.status === "thinking";
  $("status-label").textContent = done ? "대국 종료" : thinking
    ? `${names[game.thinking_seat]} · 패를 고르는 중` : "내 차례";
  $("table").classList.toggle("ai-turn", thinking);
  $("turn-label").textContent = done ? "대국 종료" : thinking
    ? `${names[game.thinking_seat]} 차례` : "내 차례";
  const lastDiscard = [...game.events].reverse().find(x => x.event.type === "dahai");
  $("last-discard").textContent = lastDiscard ? eventText(lastDiscard.event) : "첫 타패를 기다립니다";
  $("remaining").textContent = game.remaining;
  $("honba").textContent = `${s.honba} 본장`;
  $("sticks").textContent = `공탁 ${s.riichi_sticks}`;
  $("hand-title").textContent = done ? "대국 종료" : "나의 손패";
  $("hand-hint").textContent = done
    ? "수고하셨습니다."
    : thinking ? "상대의 타패를 확인하세요."
    : discards.length
      ? "버릴 패를 선택하세요."
      : "호출 또는 패스를 선택하세요.";
  $("hand-count").textContent = `${hand.length}장`;
  if (!discards.some((a) => a.tile_id === selected))
    selected = discards.some((a) => a.tile_id === hand.at(-1))
      ? hand.at(-1)
      : (discards[0]?.tile_id ?? null);
  renderTenpai();
  $("hand").replaceChildren();
  const sorted = [...hand].sort((a, b) => a - b);
  let drawn = null;
  // Separate the actual most recent own draw only when it is still in hand.
  const ownDraw = [...game.events]
    .reverse()
    .find((item) => item.event.type === "tsumo" && item.event.actor === 0);
  if (ownDraw && game.drawn_seat === 0 && hand.length % 3 === 2 && discards.length) {
    const candidate = hand.at(-1);
    if (code(candidate) === ownDraw.event.pai) drawn = candidate;
  }
  if (drawn !== null) {
    sorted.splice(sorted.indexOf(drawn), 1);
    sorted.push(drawn);
  }
  for (const id of sorted) {
    const t = tile(code(id), "button");
    t.type = "button";
    t.disabled = busy || !discards.some((a) => a.tile_id === id);
    t.classList.toggle("selected", id === selected);
    t.classList.toggle("drawn", id === drawn);
    t.setAttribute("aria-pressed", String(id === selected));
    t.onclick = () => {
      selected = id;
      render();
    };
    $("hand").append(t);
  }
  $("dora").replaceChildren(...s.dora_indicators.map((id) => tile(code(id))));
  $("own-melds").replaceChildren();
  $("score-list").replaceChildren();
  for (let seat = 0; seat < 4; seat++) {
    const playerNode = seat === 0 ? document.querySelector(".self-label")
      : $(`backs-${seat}`).closest(".opponent");
    playerNode.classList.toggle("active-turn", !done &&
      (thinking ? game.thinking_seat === seat : seat === 0));
    const seatWind = winds[(seat - game.round.oya + 4) % 4];
    playerNode.querySelector(".wind").textContent = seatWind;
    const score = s.scores[seat].toLocaleString("ko-KR"),
      row = el("div", `score-row ${seat === 0 ? "mine" : ""}`);
    row.append(
      el("span", "score-wind", seatWind),
      el("span", "", names[seat]),
    );
    if (seat === 0) row.append(el("small", "", "나"));
    if (game.riichi_confirmed[seat]) row.append(el("small", "", "리치"));
    $(`riichi-stick-${seat}`).hidden = !game.riichi_confirmed[seat] ||
      s.riichi_sticks === 0 || game.events.some(item => item.event.type === "hora");
    row.append(el("span", "score-number", score));
    $("score-list").append(row);
    if (seat === 0) $("self-score").textContent = score;
    else {
      $(`table-score-${seat}`).textContent = score;
      const count = game.hand_counts[seat];
      $(`backs-${seat}`).replaceChildren(
        ...Array.from({ length: Math.max(0, count) }, (_, index) => {
          const back = el("span", "back-tile");
          if (game.drawn_seat === seat && index === count - 1) back.classList.add("drawn-back");
          return back;
        }),
      );
      $(`melds-${seat}`).replaceChildren();
    }
    const river = $(`river-${seat}`);
    river.replaceChildren();
    let discardRow = null, shownDiscards = 0;
    s.discards[seat].forEach((id, index) => {
        if (game.called_discard_indices[seat].includes(index)) return;
        if (shownDiscards++ % 6 === 0) {
          discardRow = el("div", "discard-row");
          river.append(discardRow);
        }
        const sideways = game.riichi_discard_indices[seat] === index;
        const slot = el("span", `discard-slot${sideways ? " sideways-slot" : ""}`);
        const t = tile(code(id));
        const tsumogiri = game.discard_kinds?.[seat]?.[index];
        if (typeof tsumogiri === "boolean") {
          t.classList.add(tsumogiri ? "tsumogiri" : "tedashi");
          t.title += tsumogiri ? " · 쯔모기리" : " · 테다시（手出し）";
          t.setAttribute("aria-label", t.title);
        }
        if (lastDiscard?.event.actor === seat && index === s.discards[seat].length - 1)
          t.classList.add("latest-discard");
        if (sideways) {
          t.classList.add("riichi-discard");
          t.title += " · 리치 선언패";
          t.setAttribute("aria-label", t.title);
        }
        slot.append(t);
        discardRow.append(slot);
    });
    for (const meld of s.melds[seat]) {
      const group = el("div", "");
      group.title = meld.opened ? "공개된 후로" : "암깡 · 문전 유지";
      group.append(...meld.tiles.map((id) => tile(code(id))));
      (seat === 0 ? $("own-melds") : $(`melds-${seat}`)).append(group);
    }
  }
  document.querySelector(".dealer-badge").hidden = game.round.oya !== 0;
  $("policy-label").textContent =
    game.bot_policy === "rule-based-calls"
      ? "규칙 기반 샹텐·유효패·호출 봇"
      : game.bot_policy === "rule-based"
      ? "규칙 기반 샹텐·유효패 봇 · 치/퐁/깡 미지원"
      : game.bot_policy === "random-legal"
        ? "랜덤 합법 행동 봇"
        : "첫 번째 합법 행동 봇";
  $("timeline").replaceChildren();
  for (const item of [...game.events].reverse()) {
    const text = eventText(item.event);
    if (!text) continue;
    const li = el("li", "", text);
    li.append(el("small", "", `#${item.seq}`));
    $("timeline").append(li);
    if ($("timeline").children.length >= 15) break;
  }
  renderActions();
  $("announcer").textContent = done
    ? "대국이 끝났습니다."
    : thinking ? `${names[game.thinking_seat]} 차례입니다.`
    : `당신의 차례입니다. ${discards.length ? "버릴 패를 선택해 주세요." : "가능한 행동을 선택해 주세요."}`;
  if (done && !resultShown) {
    resultShown = true;
    showResult();
  }
  if (!done && lastRoundSeq !== null && lastRoundSeq !== game.round.seq && game.previous_round)
    showRoundResult();
  lastRoundSeq = game.round.seq;
  scheduleAi();
}

function cancelAi() {
  clearTimeout(aiTimer);
  aiTimer = null;
}
function renderTenpai() {
  const status = $("tenpai-status"), info = game?.tenpai;
  const preview = selected !== null && info &&
    Object.hasOwn(info.discards, String(selected));
  const ready = preview ? info.discards[String(selected)] : info?.current;
  status.hidden = !showTenpai || typeof ready !== "boolean";
  status.textContent = status.hidden ? "" :
    `${preview ? "선택패 타패 후 · " : ""}텐파이 ${ready ? "O" : "X"}`;
  const panel = $("tenpai-waits");
  panel.replaceChildren();
  panel.hidden = status.hidden || !ready;
  if (panel.hidden) return;
  const waits = preview ? info.discard_waits?.[String(selected)] || [] : info.waits || [];
  panel.append(el("small", "wait-caption", `대기패 · 미확인 ${waits.reduce((sum, wait) => sum + wait.remaining, 0)}장`));
  for (const wait of waits) {
    const item = el("span", "wait-item");
    item.title = "내 손패와 공개된 패를 제외한 수 · 상대 손패와 왕패에 있을 수도 있습니다.";
    item.append(tile(wait.tile), el("span", "", `${wait.remaining}장`));
    panel.append(item);
  }
}
function scheduleAi() {
  if (game?.status !== "thinking" || busy || aiTimer !== null || document.querySelector("dialog[open]")) return;
  const revision = game.revision;
  aiTimer = setTimeout(async () => {
    aiTimer = null;
    if (busy || game?.revision !== revision || game.status !== "thinking") return;
    setBusy(true);
    let message = null;
    try {
      game = await request("/api/advance", { revision });
    } catch (e) {
      message = e.message;
      if (e.status === 409) {
        try { game = await request("/api/game"); } catch {}
      }
    } finally {
      setBusy(false);
      if (!message) render();
      else { cancelAi(); error(message); }
    }
  }, AI_DELAY_MS);
}
function showResult() {
  const r = game.result;
  $("result-title").textContent = `${modeNames[game.mode] || "대국"} 종료`;
  $("result-description").textContent =
    `${roundName(game.round)} ${game.state.honba}본장에서 종료했습니다. 최종 점수와 전체 대국 기록을 확인하세요.`;
  $("result-scores").replaceChildren();
  for (let i = 0; i < 4; i++) {
    const card = el("div", `result-score ${i === 0 ? "mine" : ""}`);
    card.append(
      el("span", "", names[i]),
      el("strong", "", r.scores[i].toLocaleString("ko-KR")),
      el(
        "small",
        "",
        `${r.scores[i] - 25000 >= 0 ? "+" : ""}${r.scores[i] - 25000}점`,
      ),
    );
    $("result-scores").append(card);
  }
  $("result-dialog").showModal();
}
async function submit(id) {
  if (busy || !game) return;
  setBusy(true);
  try {
    game = await request("/api/action", {
      revision: game.revision,
      action_id: id,
    });
    selected = null;
  } catch (e) {
    if (e.status === 409) {
      try {
        game = await request("/api/game");
      } catch {}
    }
    error(e.message);
  } finally {
    setBusy(false);
    const message = $("notice").hidden ? null : $("notice-text").textContent;
    render();
    if (message) error(message);
  }
}
async function recover() {
  if (busy) return;
  cancelAi();
  setBusy(true);
  let recovered = false;
  try {
    game = await request("/api/game");
    recovered = true;
  } catch (e) {
    if (e.status === 404) {
      game = null;
      $("table-empty").hidden = false;
    } else
      error(
        "서버에 연결할 수 없습니다. 실행 상태를 확인한 뒤 다시 연결해 주세요.",
      );
  } finally {
    setBusy(false);
    if (recovered) render();
  }
}
function showRoundResult() {
  cancelAi();
  const previous = game.previous_round;
  $("round-result-title").textContent = `${roundName(previous.round)} · ${previous.outcome === "hora" ? "화료" : "유국"}`;
  $("round-result-description").textContent = `${previous.round.honba}본장 결과입니다. 다음은 ${roundName(game.round)} ${game.state.honba}본장입니다.`;
  $("round-result-scores").replaceChildren(...previous.scores.map((score, seat) => {
    const card = el("div", `result-score ${seat === 0 ? "mine" : ""}`);
    const delta = previous.deltas[seat];
    card.append(el("span", "", names[seat]), el("strong", "", score.toLocaleString("ko-KR")),
      el("small", "", `${delta >= 0 ? "+" : ""}${delta.toLocaleString("ko-KR")}점`));
    return card;
  }));
  $("continue-round").textContent = `${roundName(game.round)} 계속 →`;
  $("round-dialog").showModal();
}
function savedPresets() {
  try {
    const saved = JSON.parse(localStorage.getItem("mapago.rule-presets.v1") || "[]");
    return Array.isArray(saved) ? saved.filter(p => typeof p?.name === "string" && p.name.length <= 30 &&
      ruleCatalog.presets[p.base] && p.options && typeof p.options === "object" &&
      Object.entries(p.options).every(([k, v]) => k in ruleCatalog.presets[p.base] && typeof v === "boolean")).slice(0, 12) : [];
  } catch { return []; }
}
function fillPresetChoices(selectedValue = "mjsoul") {
  $("rule").replaceChildren(new Option("작혼 프리셋", "mjsoul"), new Option("천봉 프리셋", "tenhou"),
    ...savedPresets().map((p, i) => new Option(`사용자 · ${p.name}`, `saved:${i}`)));
  $("rule").value = selectedValue;
}
function selectPreset() {
  const value = $("rule").value;
  const saved = value.startsWith("saved:") ? savedPresets()[Number(value.slice(6))] : null;
  baseRule = saved?.base || (value === "tenhou" ? "tenhou" : "mjsoul");
  pendingRules = { ...ruleCatalog.presets[baseRule], ...(saved?.options || {}) };
  if (saved) $("preset-name").value = saved.name;
  $("preset-note").textContent = saved ? `${saved.name} 불러옴` : "기본 프리셋을 기준으로 수정할 수 있습니다.";
  renderRuleOptions();
}
function ruleOverrides() {
  return Object.fromEntries(Object.entries(pendingRules).filter(([key, value]) => value !== ruleCatalog.presets[baseRule][key]));
}
function renderRuleOptions() {
  $("rule-options").replaceChildren(...ruleCatalog.options.map(option => {
    const row = el("div", "rule-setting");
    const label = el("div", "rule-setting-label", option.label);
    label.append(el("small", "", option.description));
    const controls = el("div", "segments");
    controls.setAttribute("role", "group");
    controls.setAttribute("aria-label", option.label);
    for (const value of [false, true]) {
      const button = el("button", pendingRules[option.key] === value ? "is-selected" : "", value ? "ON" : "OFF");
      button.type = "button";
      button.setAttribute("aria-pressed", String(pendingRules[option.key] === value));
      button.onclick = () => {
        pendingRules[option.key] = value;
        for (const child of controls.children) {
          const selectedValue = (child.textContent === "ON") === value;
          child.classList.toggle("is-selected", selectedValue);
          child.setAttribute("aria-pressed", String(selectedValue));
        }
        $("preset-note").textContent = "사용자 설정 · 저장하거나 바로 대국을 시작할 수 있습니다.";
      };
      controls.append(button);
    }
    row.append(label, controls);
    return row;
  }));
}
async function setup() {
  if (busy) return;
  cancelAi();
  setBusy(true);
  try {
    if (!ruleCatalog) {
      ruleCatalog = await request("/api/rules");
      fillPresetChoices();
      selectPreset();
    }
    $("result-dialog").close();
    $("setup-dialog").showModal();
  } catch (e) { error(e.message); }
  finally { setBusy(false); }
}
$("rule").onchange = selectPreset;
$("show-tenpai").value = showTenpai ? "on" : "off";
$("show-tenpai").onchange = () => {
  showTenpai = $("show-tenpai").value === "on";
  try { localStorage.setItem("mapago.show-tenpai.v1", showTenpai ? "on" : "off"); }
  catch { $("preset-note").textContent = "표시 설정은 적용됐지만 브라우저에 저장하지 못했습니다."; }
  renderTenpai();
};
$("save-preset").onclick = () => {
  const name = $("preset-name").value.trim();
  if (!name) { $("preset-note").textContent = "프리셋 이름을 입력하세요."; return; }
  const saved = savedPresets();
  const index = saved.findIndex(p => p.name === name);
  if (index === -1 && saved.length >= 12) { $("preset-note").textContent = "최대 12개까지 저장할 수 있습니다. 기존 이름으로 덮어쓸 수 있습니다."; return; }
  const preset = { name, base: baseRule, options: ruleOverrides() };
  const target = index === -1 ? saved.length : index;
  saved[target] = preset;
  try {
    localStorage.setItem("mapago.rule-presets.v1", JSON.stringify(saved));
    fillPresetChoices(`saved:${target}`);
    $("preset-note").textContent = `${name} 저장 완료 · 이 브라우저에서 다시 선택할 수 있습니다.`;
  } catch { $("preset-note").textContent = "브라우저 저장 공간에 접근할 수 없습니다. 현재 설정으로 대국은 가능합니다."; }
};
$("new-game").onclick = setup;
$("start-table").onclick = setup;
$("play-again").onclick = setup;
$("cancel-setup").onclick = () => $("setup-dialog").close();
$("setup-dialog").addEventListener("close", () => scheduleAi());
$("continue-round").onclick = () => $("round-dialog").close();
$("round-dialog").addEventListener("close", () => scheduleAi());
$("close-result").onclick = () => $("result-dialog").close();
$("retry").onclick = recover;
$("setup-form").onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  setBusy(true);
  try {
    game = await request("/api/game", {
      rule: baseRule,
      mode: $("mode").value,
      rule_options: ruleOverrides(),
      policy: $("policy").value,
      paced: true,
    });
    resultShown = false;
    lastRoundSeq = null;
    selected = null;
    $("setup-dialog").close();
    setBusy(false);
    render();
  } catch (err) {
    $("setup-dialog").close();
    error(err.message);
  } finally {
    setBusy(false);
  }
};
$("download").onclick = async () => {
  try {
    const record = await request("/api/replay");
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(record, null, 2)], { type: "application/json" }),
    );
    const a = el("a", "");
    a.href = url;
    a.download = "mapago-my-match.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (e) {
    error(e.message);
  }
};
document.addEventListener("keydown", (e) => {
  if (
    busy ||
    !game ||
    document.querySelector("dialog[open]") ||
    ["SELECT", "INPUT", "TEXTAREA"].includes(e.target.tagName)
  )
    return;
  const ds = game.actions.filter((a) => a.kind === 0);
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    if (ds.length) {
      const ids = [...game.state.hands[0]]
        .sort((a, b) => a - b)
        .filter((id) => ds.some((a) => a.tile_id === id));
      const idx = ids.indexOf(selected);
      selected =
        ids[
          (idx + (e.key === "ArrowRight" ? 1 : -1) + ids.length) % ids.length
        ];
      render();
    }
  } else if (e.key.toLowerCase() === "d") {
    const a = ds.find((a) => a.tile_id === selected);
    if (a) {
      e.preventDefault();
      submit(a.id);
    }
  } else if (e.key === "Escape") {
    const a = game.actions.find((a) => a.kind === 7);
    if (a) {
      e.preventDefault();
      submit(a.id);
    }
  }
});
for (let seat = 1; seat < 4; seat++)
  $(`backs-${seat}`).replaceChildren(
    ...Array.from({ length: 13 }, () => el("span", "back-tile")),
  );
recover();

// Workspace exe only. Packaged releases return 404 and do not poll.
(async function watchDevelopment() {
  let revision;
  try {
    const response = await fetch('/api/dev-version');
    if (!response.ok) return;
    revision = (await response.json()).revision;
  } catch { return; }
  setInterval(async () => {
    try {
      const response = await fetch('/api/dev-version');
      if (response.ok && (await response.json()).revision !== revision) location.reload();
    } catch { /* Wait for the development server to restart. */ }
  }, 1000);
})();
