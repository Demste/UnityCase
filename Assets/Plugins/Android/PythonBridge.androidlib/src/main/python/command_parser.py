import json
import re
from difflib import SequenceMatcher

import spacy

# spaCy is deliberately used only as a lightweight tokenizer. This remains safe
# for Chaquopy and does not require a downloaded language model.
_nlp = spacy.blank("en")


SEMANTIC_ONTOLOGY = {
    "movement_toward_player": {
        "phrases": [
            "follow me", "come with me", "stay close", "stay close to me",
            "don't leave me", "do not leave me", "benimle gel", "beni takip et",
            "yakinimda kal", "yanimda kal", "beni birakma",
        ],
        "tokens": ["follow", "following", "come", "close", "accompany", "takip", "gel", "yakin", "yanimda"],
        "opposes": ["hold_position", "stop_action"],
    },
    "hold_position": {
        "phrases": [
            "wait here", "stay here", "hold position", "remain here",
            "burada bekle", "burada kal", "yerinde kal", "pozisyonunu koru",
        ],
        "tokens": ["wait", "remain", "hold", "bekle", "burada", "yerinde", "kal"],
        "opposes": ["movement_toward_player"],
    },
    "stop_action": {
        "phrases": [
            "stop following", "stop following me", "do not follow", "don't follow",
            "never mind", "takip etmeyi birak", "beni takip etme", "vazgec",
        ],
        "tokens": ["stop", "cancel", "halt", "nevermind", "dur", "birak", "vazgec", "iptal"],
        "opposes": ["movement_toward_player", "combat_aggression", "object_interaction"],
    },
    "combat_aggression": {
        "phrases": [
            "attack the enemy", "attack enemy", "kill it", "destroy it",
            "dusmana saldir", "onu oldur", "yok et",
        ],
        "tokens": ["attack", "hit", "strike", "kill", "destroy", "burn", "freeze", "saldir", "vur", "oldur", "yok", "yak", "dondur"],
        "opposes": ["stop_action", "social_support"],
    },
    "element_fire": {
        "phrases": ["cast fire", "use fire", "burn it", "set it on fire", "ates kullan", "onu yak", "alev at"],
        "tokens": ["fire", "flame", "burn", "ignite", "lava", "heat", "ates", "alev", "yak", "lav"],
        "opposes": ["element_water"],
    },
    "element_water": {
        "phrases": ["cast water", "use water", "freeze it", "freeze that monster", "su kullan", "onu dondur", "buz at"],
        "tokens": ["water", "ice", "freeze", "splash", "frost", "su", "buz", "dondur", "islat"],
        "opposes": ["element_fire"],
    },
    "target_enemy": {
        "phrases": ["the enemy", "that enemy", "that monster", "dusmani", "o dusman", "su canavar"],
        "tokens": ["enemy", "monster", "creature", "foe", "dusman", "yaratik", "canavar", "hedef"],
        "opposes": ["target_player"],
    },
    "target_player": {
        "phrases": ["with me", "close to me", "help me", "leave me", "benimle", "bana yardim", "beni birak"],
        "tokens": ["me", "player", "myself", "friend", "ben", "beni", "bana", "oyuncu", "dostum"],
        "opposes": ["target_enemy"],
    },
    "target_door": {
        "phrases": ["the door", "that door", "open the gate", "kapiyi", "su kapi", "gecidi"],
        "tokens": ["door", "gate", "kapi", "gecit"],
        "opposes": [],
    },
    "object_interaction": {
        "phrases": ["open the door", "unlock the door", "open the gate", "kapiyi ac", "kilidi ac"],
        "tokens": ["open", "unlock", "ac", "kilit"],
        "opposes": ["stop_action"],
    },
    "social_support": {
        "phrases": [
            "help me", "comfort me", "stay with me", "calm me down",
            "bana yardim et", "beni sakinlestir", "yanımda ol", "yanimda ol",
        ],
        "tokens": ["help", "comfort", "support", "calm", "yardim", "destek", "sakin"],
        "opposes": ["hostility", "combat_aggression"],
    },
    "fear_or_vulnerability": {
        "phrases": [
            "don't leave me", "do not leave me", "i am scared", "i'm scared",
            "i need you", "beni birakma", "korkuyorum", "sana ihtiyacim var",
        ],
        "tokens": ["afraid", "scared", "fear", "hurt", "lonely", "korku", "korkuyorum", "yarali", "yalniz"],
        "opposes": ["hostility"],
    },
    "politeness": {
        "phrases": ["could you", "would you", "can you please", "rica etsem", "lutfen yap"],
        "tokens": ["please", "pls", "kindly", "thanks", "lutfen", "rica", "tesekkur"],
        "opposes": ["hostility"],
    },
    "hostility": {
        "phrases": ["you idiot", "you fool", "seni aptal", "hemen yap aptal"],
        "tokens": ["idiot", "stupid", "fool", "useless", "salak", "aptal", "karaktersiz", "mal"],
        "opposes": ["politeness", "social_support", "fear_or_vulnerability"],
    },
    "urgency": {
        "phrases": ["right now", "hurry up", "do it now", "hemen yap", "cabuk ol", "simdi yap"],
        "tokens": ["now", "quick", "quickly", "hurry", "urgent", "hemen", "cabuk", "simdi", "acil"],
        "opposes": [],
    },
    "negation": {
        "phrases": ["do not", "don't", "never", "yapma", "etme", "olmaz"],
        "tokens": ["not", "never", "no", "dont", "değil", "degil", "hayir"],
        "opposes": [],
    },
    "location_here": {
        "phrases": ["right here", "in this place", "tam burada", "bu yerde"],
        "tokens": ["here", "position", "burada", "yerinde"],
        "opposes": [],
    },
}


INTENT_PROTOTYPES = {
    "follow_player": {
        "unity_action": "FollowPlayer", "target": "player",
        "profile": {"movement_toward_player": 1.0, "target_player": 0.75, "social_support": 0.15,
                    "fear_or_vulnerability": 0.1, "hold_position": -0.8, "stop_action": -1.0},
        "min_score": 0.52, "min_trust": 0, "min_relationship": 0, "reply_family": "follow",
    },
    "wait_here": {
        "unity_action": "WaitHere", "target": "position",
        "profile": {"hold_position": 1.0, "location_here": 0.65, "movement_toward_player": -0.8,
                    "stop_action": -0.15},
        "min_score": 0.53, "min_trust": 0, "min_relationship": 0, "reply_family": "wait",
    },
    "stop": {
        "unity_action": "Stop", "target": "self",
        "profile": {"stop_action": 1.0, "negation": 0.15, "movement_toward_player": -0.15},
        "min_score": 0.48, "min_trust": 0, "min_relationship": 0, "reply_family": "stop",
    },
    "attack_enemy": {
        "unity_action": "AttackEnemy", "target": "enemy",
        "profile": {"combat_aggression": 1.0, "target_enemy": 0.85, "stop_action": -1.0,
                    "social_support": -0.4, "element_fire": -0.15, "element_water": -0.15},
        "min_score": 0.54, "min_trust": 25, "min_relationship": 15, "reply_family": "attack",
    },
    "cast_fire": {
        "unity_action": "CastFire", "target": "enemy",
        "profile": {"element_fire": 1.0, "combat_aggression": 0.45, "target_enemy": 0.35,
                    "element_water": -1.0, "stop_action": -0.8},
        "min_score": 0.55, "min_trust": 30, "min_relationship": 20, "reply_family": "fire",
    },
    "cast_water": {
        "unity_action": "CastWater", "target": "enemy",
        "profile": {"element_water": 1.0, "combat_aggression": 0.4, "target_enemy": 0.4,
                    "element_fire": -1.0, "stop_action": -0.8},
        "min_score": 0.55, "min_trust": 30, "min_relationship": 20, "reply_family": "water",
    },
    "open_door": {
        "unity_action": "OpenDoor", "target": "door",
        "profile": {"object_interaction": 1.0, "target_door": 0.9, "stop_action": -0.8},
        "min_score": 0.55, "min_trust": 20, "min_relationship": 10, "reply_family": "open",
    },
    "comfort_player": {
        "unity_action": "ComfortPlayer", "target": "player",
        "profile": {"social_support": 1.0, "fear_or_vulnerability": 0.75, "target_player": 0.5,
                    "hostility": -0.8, "combat_aggression": -0.45},
        "min_score": 0.5, "min_trust": 0, "min_relationship": 0, "reply_family": "comfort",
    },
}


RISKY_INTENTS = {"attack_enemy", "cast_fire", "cast_water"}
AMBIGUITY_MARGIN = 0.075


def normalize_text(text):
    text = (text or "").lower().strip()
    text = text.translate(str.maketrans({"ı": "i", "ğ": "g", "ü": "u", "ş": "s", "ö": "o", "ç": "c"}))
    # Also repair the common UTF-8-as-Latin-1 forms seen in bridge payloads.
    mojibake = {
        "ä±": "i", "äÿ": "g", "ã¼": "u", "åÿ": "s", "ã¶": "o", "ã§": "c",
        "ä°": "i", "ä": "g", "ãœ": "u", "å": "s", "ã–": "o", "ã‡": "c",
    }
    for source, replacement in mojibake.items():
        text = text.replace(source, replacement)
    text = text.replace("’", "'").replace("`", "'")
    return re.sub(r"\s+", " ", text)


def normalize_token(token):
    token = normalize_text(token).strip("'\"")
    # Conservative Turkish suffix trimming: never reduce a token below 3 chars,
    # and avoid one-letter endings which damage English words such as "me".
    suffixes = ("larimiz", "lerimiz", "lardan", "lerden", "larla", "lerle", "lari", "leri",
                "lara", "lere", "dan", "den", "tan", "ten", "yor", "mak", "mek")
    for suffix in suffixes:
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[:-len(suffix)]
    return token


def tokenize(text):
    doc = _nlp(text)
    return [normalize_token(token.text) for token in doc if not token.is_space and not token.is_punct]


def fuzzy_score(token, alias):
    token = normalize_token(token)
    alias = normalize_token(alias)
    if not token or not alias:
        return 0.0
    if token == alias:
        return 1.0
    if min(len(token), len(alias)) >= 4 and (alias in token or token in alias):
        return 0.88
    ratio = SequenceMatcher(None, token, alias).ratio()
    return ratio if min(len(token), len(alias)) >= 4 and ratio >= 0.84 else 0.0


def _phrase_present(text, phrase):
    phrase = normalize_text(phrase)
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


def build_semantic_profile(normalized_text, tokens):
    """Return semantic dimension strengths in the inclusive range 0..1."""
    profile = {dimension: 0.0 for dimension in SEMANTIC_ONTOLOGY}
    phrase_hits = set()

    # Phrase evidence is evaluated first and deliberately outweighs token aliases.
    for dimension, family in SEMANTIC_ONTOLOGY.items():
        hits = sum(1 for phrase in family.get("phrases", []) if _phrase_present(normalized_text, phrase))
        if hits:
            profile[dimension] = min(1.0, 0.9 + 0.05 * (hits - 1))
            phrase_hits.add(dimension)

    for dimension, family in SEMANTIC_ONTOLOGY.items():
        best_token = 0.0
        for token in tokens:
            for alias in family.get("tokens", []):
                best_token = max(best_token, fuzzy_score(token, alias))
        if best_token:
            token_strength = 0.68 * best_token
            profile[dimension] = min(1.0, max(profile[dimension], token_strength))

    # Explicit phrase meanings win over weaker, contradictory single-token readings.
    for dimension in phrase_hits:
        for opposing in SEMANTIC_ONTOLOGY[dimension].get("opposes", []):
            if opposing not in phrase_hits:
                profile[opposing] *= 0.35

    return {key: round(max(0.0, min(1.0, value)), 3) for key, value in profile.items()}


def score_prototype(prototype, profile):
    weights = prototype["profile"]
    positive = {key: weight for key, weight in weights.items() if weight > 0}
    negative = {key: abs(weight) for key, weight in weights.items() if weight < 0}

    positive_weight = sum(positive.values()) or 1.0
    matched = sum(weight * profile.get(key, 0.0) for key, weight in positive.items())
    coverage = matched / positive_weight
    peak = max((profile.get(key, 0.0) for key in positive), default=0.0)
    similarity = 0.62 * coverage + 0.38 * peak

    if negative:
        conflict = sum(weight * profile.get(key, 0.0) for key, weight in negative.items()) / sum(negative.values())
        similarity -= 0.6 * conflict

    return round(max(0.0, min(1.0, similarity)), 3)


def rank_intents(profile, context):
    candidates = []
    vulnerable_support = max(profile.get("fear_or_vulnerability", 0.0), profile.get("social_support", 0.0))
    player_health = _safe_float(context.get("player_health", 1.0), 1.0)

    for intent, prototype in INTENT_PROTOTYPES.items():
        score = score_prototype(prototype, profile)
        if player_health < 0.35 and vulnerable_support >= 0.5:
            if intent == "comfort_player":
                score = min(1.0, score + 0.1)
            elif intent == "follow_player":
                score = min(1.0, score + 0.04)
        if score > 0:
            candidates.append({"intent": intent, "confidence": round(score, 3), "prototype": prototype})

    candidates.sort(key=lambda item: item["confidence"], reverse=True)
    return candidates


def get_context(context_json):
    context = {
        "relationship": 50, "trust": 50, "mood": "neutral", "enemy_nearby": False,
        "player_health": 1.0, "companion_health": 1.0,
    }
    if context_json:
        try:
            incoming = json.loads(context_json)
            if isinstance(incoming, dict):
                context.update(incoming)
        except (TypeError, ValueError):
            pass
    return context


def _safe_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def detect_tone(profile):
    if profile.get("hostility", 0.0) >= 0.5:
        return "hostile", -8
    if max(profile.get("fear_or_vulnerability", 0.0), profile.get("social_support", 0.0)) >= 0.65:
        return "vulnerable", 4
    if profile.get("urgency", 0.0) >= 0.5:
        return "urgent", -1
    if profile.get("politeness", 0.0) >= 0.5:
        return "polite", 3
    return "neutral", 0


def make_result(intent, confidence, decision, reason, target, reply, unity_action, tone, emotion_delta):
    return {
        "intent": intent,
        "confidence": round(max(0.0, min(1.0, float(confidence))), 3),
        "decision": decision,
        "reason": reason,
        "target": target,
        "reply": reply,
        "unity_action": unity_action,
        "detected_tone": tone,
        "emotion_delta": emotion_delta,
    }


def generate_reply(intent, tone, mood, decision, reason):
    if decision == "unknown":
        return "I am not sure what you mean."
    if decision == "clarify":
        if reason == "no_enemy_target":
            return "Which enemy do you want me to target?"
        return "Do you want me to follow, wait, or attack?"
    if decision == "rejected":
        if reason in {"trust_too_low", "relationship_too_low"}:
            return "I am not ready to risk that for you yet."
        if reason == "hostile_tone_low_relationship":
            return "Not while you speak to me like that."
        return "I cannot do that right now."

    replies = {
        "follow_player": "I will stay close. You are not alone." if tone == "vulnerable" else "I will follow you.",
        "wait_here": "Sure. I will wait here." if tone == "polite" else "I will wait here.",
        "stop": "Understood. I will stop." if tone == "polite" else "I will stop.",
        "attack_enemy": "I will attack the enemy.",
        "cast_fire": "I will use fire on the enemy.",
        "cast_water": "I will use water on the enemy.",
        "open_door": "Sure. I will open the door." if tone == "polite" else "I will open the door.",
        "comfort_player": "I am here with you. You are not alone." if tone == "vulnerable" else "I am here to help you.",
    }
    reply = replies.get(intent, "Understood.")
    if mood == "annoyed" and tone not in {"vulnerable", "polite"}:
        return "Fine. " + reply
    if tone == "urgent" and intent not in {"stop", "comfort_player"}:
        return "Right away. " + reply
    return reply


def decide(candidate, context, profile, tone, emotion_delta):
    intent = candidate["intent"]
    prototype = candidate["prototype"]
    confidence = candidate["confidence"]
    relationship = _safe_int(context.get("relationship", 50), 50)
    trust = _safe_int(context.get("trust", 50), 50)
    mood = str(context.get("mood", "neutral")).lower()
    target = prototype["target"]

    if confidence < prototype["min_score"]:
        return make_result("unknown", confidence, "unknown", "low_confidence", "",
                           generate_reply(intent, tone, mood, "unknown", "low_confidence"), "None", tone, emotion_delta)

    # Stop is intentionally exempt from social/context gates once confidently recognized.
    if intent != "stop":
        if tone == "hostile" and relationship < 60 and intent in RISKY_INTENTS:
            reason = "hostile_tone_low_relationship"
            return make_result(intent, confidence, "rejected", reason, target,
                               generate_reply(intent, tone, mood, "rejected", reason), "None", tone, emotion_delta)
        if relationship < int(prototype["min_relationship"]):
            reason = "relationship_too_low"
            return make_result(intent, confidence, "rejected", reason, target,
                               generate_reply(intent, tone, mood, "rejected", reason), "None", tone, emotion_delta)
        if trust < int(prototype["min_trust"]):
            reason = "trust_too_low"
            return make_result(intent, confidence, "rejected", reason, target,
                               generate_reply(intent, tone, mood, "rejected", reason), "None", tone, emotion_delta)

        if intent in RISKY_INTENTS and profile.get("target_enemy", 0.0) < 0.45:
            if not _safe_bool(context.get("enemy_nearby", False)):
                reason = "no_enemy_target"
                return make_result(intent, confidence, "clarify", reason, target,
                                   generate_reply(intent, tone, mood, "clarify", reason), "None", tone, emotion_delta)

    return make_result(intent, confidence, "accepted", "ok", target,
                       generate_reply(intent, tone, mood, "accepted", "ok"), prototype["unity_action"], tone, emotion_delta)


def parse_command(text, context_json=""):
    normalized = normalize_text(text)
    if not normalized:
        result = make_result("unknown", 0.0, "unknown", "empty_input", "",
                             "I did not hear a command.", "None", "neutral", 0)
        return json.dumps(result, ensure_ascii=False)

    tokens = tokenize(normalized)
    context = get_context(context_json)
    profile = build_semantic_profile(normalized, tokens)
    tone, emotion_delta = detect_tone(profile)
    candidates = rank_intents(profile, context)

    if not candidates:
        result = make_result("unknown", 0.0, "unknown", "no_semantic_match", "",
                             "I do not understand that yet.", "None", tone, emotion_delta)
        return json.dumps(result, ensure_ascii=False)

    best = candidates[0]
    if best["confidence"] < best["prototype"]["min_score"]:
        result = make_result("unknown", best["confidence"], "unknown", "low_confidence", "",
                             "I am not sure what you mean.", "None", tone, emotion_delta)
        return json.dumps(result, ensure_ascii=False)

    if best["intent"] != "stop" and len(candidates) > 1:
        second = candidates[1]
        if (second["confidence"] >= second["prototype"]["min_score"] and
                best["confidence"] - second["confidence"] < AMBIGUITY_MARGIN):
            result = make_result(best["intent"], best["confidence"], "clarify", "ambiguous_intent", "",
                                 generate_reply(best["intent"], tone, str(context.get("mood", "neutral")),
                                                "clarify", "ambiguous_intent"),
                                 "None", tone, emotion_delta)
            return json.dumps(result, ensure_ascii=False)

    return json.dumps(decide(best, context, profile, tone, emotion_delta), ensure_ascii=False)


if __name__ == "__main__":
    local_tests = [
        ("follow me", {}, "follow_player"),
        ("come with me please", {}, "follow_player"),
        ("stay close to me", {}, "follow_player"),
        ("don't leave me", {}, "follow_player"),
        ("wait here", {}, "wait_here"),
        ("stay here", {}, "wait_here"),
        ("stop", {}, "stop"),
        ("stop following me", {}, "stop"),
        ("attack enemy", {}, "attack_enemy"),
        ("burn it", {"enemy_nearby": True}, "cast_fire"),
        ("freeze that monster", {}, "cast_water"),
        ("open the door", {}, "open_door"),
        ("help me please", {}, "comfort_player"),
    ]

    for test_text, test_context, expected_intent in local_tests:
        parsed = json.loads(parse_command(test_text, json.dumps(test_context)))
        status = "PASS" if parsed["intent"] == expected_intent and parsed["decision"] == "accepted" else "FAIL"
        print("{}: {!r} -> {} ({}, confidence={})".format(
            status, test_text, parsed["intent"], parsed["decision"], parsed["confidence"]
        ))
