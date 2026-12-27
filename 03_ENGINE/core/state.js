// Core state machine for PROJECT_CODENAME (Phase 1 Text Micro-Pilot).
// Engine-content separation: zero story text, dialogue, character names, or place names.

export const RESOURCE_KEYS = ["funds", "exposure", "trust", "morale"];
export const VALID_VOICES = new Set(["CAUSE", "CONSCIENCE", "SUSPICION", "SURVIVAL"]);
export const VALID_TIME_SLOTS = new Set(["AM", "PM", "NIGHT"]);
export const VALID_KINDS = new Set(["event", "dilemma", "ending"]);
export const VALID_COLLAPSE_OPS = new Set(["<=", ">="]);

function clampResource(value) {
  return Math.max(0, Math.min(100, value));
}

function assertStrictInt(value, label) {
  if (!Number.isInteger(value)) {
    throw new Error(`Invalid integer for ${label}: ${String(value)}`);
  }
}

export function createInitialState(chapter) {
  if (!chapter || typeof chapter !== "object") {
    throw new Error("Chapter data must be a non-null object.");
  }
  if (!Array.isArray(chapter.cards) || chapter.cards.length === 0) {
    throw new Error("Chapter must contain at least one card.");
  }

  const cardMap = new Map();
  for (const card of chapter.cards) {
    if (!card || typeof card.id !== "string" || !card.id) {
      throw new Error("Every card must have a non-empty string id.");
    }
    if (cardMap.has(card.id)) {
      throw new Error(`Duplicate card id detected: ${card.id}`);
    }
    if (!VALID_KINDS.has(card.kind)) {
      throw new Error(`Invalid card kind '${card.kind}' on card '${card.id}'.`);
    }
    if (!VALID_TIME_SLOTS.has(card.time_slot)) {
      throw new Error(`Invalid time_slot '${card.time_slot}' on card '${card.id}'.`);
    }
    cardMap.set(card.id, card);
  }

  if (!cardMap.has(chapter.start_card_id)) {
    throw new Error(`Missing start_card_id '${chapter.start_card_id}' in chapter '${chapter.chapter_id}'.`);
  }

  const resources = {};
  if (!chapter.initial_resources || typeof chapter.initial_resources !== "object") {
    throw new Error("Chapter is missing initial_resources.");
  }
  for (const key of RESOURCE_KEYS) {
    const val = chapter.initial_resources[key];
    assertStrictInt(val, `initial_resources.${key}`);
    resources[key] = clampResource(val);
  }

  const collapseEndings = [];
  if (chapter.collapse_endings !== undefined) {
    if (!Array.isArray(chapter.collapse_endings)) {
      throw new Error("collapse_endings must be an array.");
    }
    for (const rule of chapter.collapse_endings) {
      if (!rule || typeof rule !== "object") {
        throw new Error("Each collapse_endings rule must be an object.");
      }
      if (!RESOURCE_KEYS.includes(rule.resource)) {
        throw new Error(`Invalid resource in collapse_endings: '${rule.resource}'`);
      }
      if (!VALID_COLLAPSE_OPS.has(rule.op)) {
        throw new Error(`Invalid op in collapse_endings: '${rule.op}'`);
      }
      assertStrictInt(rule.value, `collapse_endings.${rule.resource}`);
      const target = cardMap.get(rule.ending_card_id);
      if (!target || target.kind !== "ending") {
        throw new Error(`Invalid ending_card_id in collapse_endings: '${rule.ending_card_id}'`);
      }
      collapseEndings.push(rule);
    }
  }

  const startCard = cardMap.get(chapter.start_card_id);
  return {
    chapterId: chapter.chapter_id,
    chapterTitle: chapter.title,
    uiLabels: chapter.ui_labels || {},
    collapseEndings,
    cardMap,
    currentCardId: startCard.id,
    day: startCard.day,
    timeSlot: startCard.time_slot,
    resources,
    flags: new Set(),
    history: [startCard.id],
  };
}

export function getCurrentCard(state) {
  const card = state.cardMap.get(state.currentCardId);
  if (!card) {
    throw new Error(`Current card id '${state.currentCardId}' not found.`);
  }
  return card;
}

export function evaluateCondition(state, condition) {
  if (!condition) {
    return { ok: true, reasons: [] };
  }
  if (typeof condition !== "object") {
    throw new Error("Condition must be an object.");
  }

  const reasons = [];

  if (Array.isArray(condition.require_flags)) {
    for (const flag of condition.require_flags) {
      if (!state.flags.has(flag)) {
        reasons.push(`require_flag:${flag}`);
      }
    }
  }

  if (Array.isArray(condition.forbid_flags)) {
    for (const flag of condition.forbid_flags) {
      if (state.flags.has(flag)) {
        reasons.push(`forbid_flag:${flag}`);
      }
    }
  }

  if (condition.min_resources) {
    for (const [key, minVal] of Object.entries(condition.min_resources)) {
      if (!RESOURCE_KEYS.includes(key)) {
        throw new Error(`Unknown resource key in min_resources: '${key}'`);
      }
      assertStrictInt(minVal, `min_resources.${key}`);
      if (state.resources[key] < minVal) {
        reasons.push(`${key}<${minVal}`);
      }
    }
  }

  if (condition.max_resources) {
    for (const [key, maxVal] of Object.entries(condition.max_resources)) {
      if (!RESOURCE_KEYS.includes(key)) {
        throw new Error(`Unknown resource key in max_resources: '${key}'`);
      }
      assertStrictInt(maxVal, `max_resources.${key}`);
      if (state.resources[key] > maxVal) {
        reasons.push(`${key}>${maxVal}`);
      }
    }
  }

  return { ok: reasons.length === 0, reasons };
}

export function getVisibleVoices(state, card) {
  if (!Array.isArray(card.voices)) {
    throw new Error(`Card '${card.id}' is missing voices array.`);
  }
  const visible = [];
  for (const entry of card.voices) {
    if (!VALID_VOICES.has(entry.voice)) {
      throw new Error(`Unknown voice tag '${entry.voice}' on card '${card.id}'.`);
    }
    const check = evaluateCondition(state, entry.show_if);
    if (check.ok) {
      visible.push(entry);
    }
  }
  return visible;
}

export function getEvaluatedChoices(state, card) {
  if (!Array.isArray(card.choices)) {
    throw new Error(`Card '${card.id}' is missing choices array.`);
  }
  return card.choices.map((choice) => {
    const check = evaluateCondition(state, choice.require);
    return {
      choice,
      available: check.ok,
      reasons: check.reasons,
    };
  });
}

export function applyChoice(state, choiceId) {
  const card = getCurrentCard(state);
  const choice = card.choices.find((c) => c.id === choiceId);
  if (!choice) {
    throw new Error(`Choice '${choiceId}' not found on card '${card.id}'.`);
  }

  const reqCheck = evaluateCondition(state, choice.require);
  if (!reqCheck.ok) {
    throw new Error(`Choice '${choiceId}' requirements not met: ${reqCheck.reasons.join(", ")}`);
  }

  const effects = choice.effects;
  if (!effects || typeof effects !== "object") {
    throw new Error(`Choice '${choiceId}' is missing effects.`);
  }
  if (!effects.next_card_id || !state.cardMap.has(effects.next_card_id)) {
    throw new Error(`Broken next_card_id '${effects.next_card_id}' on choice '${choiceId}'.`);
  }

  const nextResources = { ...state.resources };
  const deltas = {};
  for (const key of RESOURCE_KEYS) {
    if (key in effects) {
      assertStrictInt(effects[key], `effects.${key}`);
      const before = nextResources[key];
      const after = clampResource(before + effects[key]);
      nextResources[key] = after;
      deltas[key] = effects[key];
    }
  }

  const nextFlags = new Set(state.flags);
  if (Array.isArray(effects.set_flags)) {
    for (const flag of effects.set_flags) {
      nextFlags.add(flag);
    }
  }
  if (Array.isArray(effects.unset_flags)) {
    for (const flag of effects.unset_flags) {
      nextFlags.delete(flag);
    }
  }

  let nextCard = state.cardMap.get(effects.next_card_id);
  let collapsedBy = null;
  for (const rule of state.collapseEndings) {
    const val = nextResources[rule.resource];
    const hit = rule.op === "<=" ? val <= rule.value : val >= rule.value;
    if (hit) {
      nextCard = state.cardMap.get(rule.ending_card_id);
      collapsedBy = rule;
      break;
    }
  }

  const nextState = {
    ...state,
    currentCardId: nextCard.id,
    day: nextCard.day,
    timeSlot: nextCard.time_slot,
    resources: nextResources,
    flags: nextFlags,
    history: [...state.history, nextCard.id],
  };

  return {
    nextState,
    deltas,
    aftermath: choice.aftermath || null,
    nextCardId: nextCard.id,
    collapsedBy,
  };
}
