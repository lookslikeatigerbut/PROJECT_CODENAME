// Minimal text-first UI renderer for PROJECT_CODENAME (Phase 1 Text Micro-Pilot).
// Loads chapter data from static bundle (globalThis.__CONTENT_BUNDLE__) or fetch JSON.

import {
  RESOURCE_KEYS,
  applyChoice,
  createInitialState,
  evaluateCondition,
  getCurrentCard,
  getEvaluatedChoices,
  getVisibleVoices,
} from "../core/state.js";

const DEFAULT_FETCH_PATH = "../04_CONTENT/chapters/pilot_ch1_police_chief.json";

const els = {
  chapterTitle: document.getElementById("chapter-title"),
  timeBadge: document.getElementById("time-badge"),
  resourceBar: document.getElementById("resource-bar"),
  cardContainer: document.getElementById("card-container"),
  errorBox: document.getElementById("error-box"),
};

let activeChapter = null;
let gameState = null;
let pendingTransition = null;

function labelFor(state, section, key) {
  return state?.uiLabels?.[section]?.[key] || key;
}

function showError(err) {
  els.cardContainer.hidden = true;
  els.errorBox.hidden = false;
  els.errorBox.textContent = `[ENGINE ERROR] ${err instanceof Error ? err.message : String(err)}`;
}

function clearElement(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function renderStatusBar(state, deltas = {}) {
  els.chapterTitle.textContent = state.chapterTitle;
  const slotLabel = labelFor(state, "time_slots", state.timeSlot);
  els.timeBadge.textContent = `DAY ${state.day} · ${slotLabel}`;

  clearElement(els.resourceBar);
  for (const key of RESOURCE_KEYS) {
    const item = document.createElement("div");
    item.className = "resource-item";
    item.dataset.resource = key;

    const nameEl = document.createElement("span");
    nameEl.className = "resource-name";
    nameEl.textContent = labelFor(state, "resources", key);

    const valEl = document.createElement("span");
    valEl.className = "resource-value";
    valEl.textContent = String(state.resources[key]);

    item.append(nameEl, valEl);

    if (typeof deltas[key] === "number" && deltas[key] !== 0) {
      const deltaEl = document.createElement("span");
      deltaEl.className = deltas[key] > 0 ? "resource-delta delta-pos" : "resource-delta delta-neg";
      deltaEl.textContent = deltas[key] > 0 ? `+${deltas[key]}` : String(deltas[key]);
      item.append(deltaEl);
    }

    els.resourceBar.append(item);
  }
}

function renderAftermath(state, transition) {
  renderStatusBar(transition.nextState, transition.deltas);
  clearElement(els.cardContainer);

  const section = document.createElement("section");
  section.className = "aftermath-panel";

  const heading = document.createElement("h2");
  heading.className = "card-title";
  heading.textContent = "결과 기록";

  const text = document.createElement("p");
  text.className = "aftermath-text";
  text.textContent = transition.aftermath;

  const deltaList = document.createElement("ul");
  deltaList.className = "delta-summary";
  for (const key of RESOURCE_KEYS) {
    const d = transition.deltas[key];
    if (typeof d === "number" && d !== 0) {
      const li = document.createElement("li");
      const sign = d > 0 ? `+${d}` : String(d);
      li.textContent = `${labelFor(state, "resources", key)} ${sign}`;
      deltaList.append(li);
    }
  }

  const nextBtn = document.createElement("button");
  nextBtn.type = "button";
  nextBtn.className = "choice-btn primary-btn";
  nextBtn.textContent = "다음으로";
  nextBtn.addEventListener("click", () => {
    gameState = transition.nextState;
    pendingTransition = null;
    renderCurrentCard();
  });

  section.append(heading, text);
  if (deltaList.childElementCount > 0) {
    section.append(deltaList);
  }
  section.append(nextBtn);
  els.cardContainer.append(section);
}

function renderCurrentCard() {
  try {
    const card = getCurrentCard(gameState);
    const condCheck = evaluateCondition(gameState, card.conditions);
    if (!condCheck.ok) {
      throw new Error(`Card '${card.id}' conditions not satisfied: ${condCheck.reasons.join(", ")}`);
    }

    renderStatusBar(gameState);
    clearElement(els.cardContainer);

    const article = document.createElement("article");
    article.className = `card card-${card.kind}`;

    const meta = document.createElement("div");
    meta.className = "card-meta";

    const speakerBadge = document.createElement("span");
    speakerBadge.className = "speaker-badge";
    speakerBadge.textContent = labelFor(gameState, "speakers", card.speaker);

    const kindBadge = document.createElement("span");
    kindBadge.className = "kind-badge";
    kindBadge.textContent = card.kind.toUpperCase();

    meta.append(speakerBadge, kindBadge);

    const title = document.createElement("h2");
    title.className = "card-title";
    title.textContent = card.title;

    const bodyBox = document.createElement("div");
    bodyBox.className = "card-body";
    for (const line of card.body) {
      const p = document.createElement("p");
      p.textContent = line;
      bodyBox.append(p);
    }

    article.append(meta, title, bodyBox);

    const voices = getVisibleVoices(gameState, card);
    if (voices.length > 0) {
      const voicesBox = document.createElement("section");
      voicesBox.className = "voices-box";
      voicesBox.setAttribute("aria-label", "Inner Voices");

      for (const v of voices) {
        const row = document.createElement("div");
        row.className = `voice-item voice-${v.voice.toLowerCase()}`;

        const tag = document.createElement("span");
        tag.className = "voice-tag";
        tag.textContent = labelFor(gameState, "voices", v.voice);

        const text = document.createElement("p");
        text.className = "voice-text";
        text.textContent = v.text;

        row.append(tag, text);
        voicesBox.append(row);
      }
      article.append(voicesBox);
    }

    const actionsBox = document.createElement("section");
    actionsBox.className = "choices-box";

    if (card.kind === "ending") {
      const restartBtn = document.createElement("button");
      restartBtn.type = "button";
      restartBtn.className = "choice-btn primary-btn";
      restartBtn.textContent = "처음부터 다시";
      restartBtn.addEventListener("click", () => {
        startChapter(activeChapter);
      });
      actionsBox.append(restartBtn);
    } else {
      const evaluated = getEvaluatedChoices(gameState, card);
      for (const item of evaluated) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "choice-btn";
        btn.textContent = item.choice.label;
        btn.disabled = !item.available;
        if (!item.available) {
          btn.title = item.reasons.join(", ");
        }
        btn.addEventListener("click", () => handleChoice(item.choice.id));
        actionsBox.append(btn);
      }
    }

    article.append(actionsBox);
    els.cardContainer.append(article);
  } catch (err) {
    showError(err);
  }
}

function handleChoice(choiceId) {
  try {
    const transition = applyChoice(gameState, choiceId);
    if (transition.aftermath) {
      pendingTransition = transition;
      renderAftermath(gameState, transition);
    } else {
      gameState = transition.nextState;
      renderCurrentCard();
    }
  } catch (err) {
    showError(err);
  }
}

function startChapter(chapter) {
  activeChapter = chapter;
  pendingTransition = null;
  els.errorBox.hidden = true;
  els.cardContainer.hidden = false;
  gameState = createInitialState(chapter);
  renderCurrentCard();
}

async function loadChapterData() {
  const params = new URLSearchParams(window.location.search);
  const fetchPath = params.get("chapter");
  const forceFetch = params.get("source") === "fetch" || Boolean(fetchPath);

  if (!forceFetch && globalThis.__CONTENT_BUNDLE__) {
    const bundle = globalThis.__CONTENT_BUNDLE__;
    const id = params.get("id") || bundle.default_chapter_id;
    const chapter = bundle.chapters?.[id];
    if (!chapter) {
      throw new Error(`Chapter '${id}' not found in content bundle.`);
    }
    return chapter;
  }

  const targetUrl = fetchPath || DEFAULT_FETCH_PATH;
  const res = await fetch(targetUrl);
  if (!res.ok) {
    throw new Error(`Failed to fetch chapter JSON (${res.status}): ${targetUrl}`);
  }
  return await res.json();
}

async function boot() {
  try {
    const chapter = await loadChapterData();
    startChapter(chapter);
  } catch (err) {
    showError(err);
  }
}

boot();
