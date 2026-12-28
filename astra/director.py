"""Offline cue director and optional constrained JSON story/camera planning."""

from __future__ import annotations

import json
import math
import os
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .stories import EN, HI, ROMAN, UR

FOCUS = {
    "farm": {
        "pond": "water ponds ramp swim talaab talab तालाब पानी تالاب پانی",
        "duck": "ducks ducklings duckling quack paddle battakh battakhein batakh बतख बत्तख बत्तखें بطخ بطخیں",
        "fence": "fencing gate posts rail baad बाड़ बाड़ باڑ",
        "barn": "shelter shed house nest nesting coop ghonsla शेड घोंसला شیڈ گھونسلہ",
        "feeder": "feed feeding seed grain dana फीडर दाना دانہ فیڈر",
        "eggs": "egg basket harvest ande अंडे अंडा انڈے",
    },
    "factory": {
        "conveyor": "belt konveyor कन्वेयर کنویئر",
        "gears": "gear teeth clockwise cog cogs गियर گیئر",
        "robot": "arm gripper robotic रोबोट روبوٹ",
        "boxes": "box parcel parcels crate crates package dabbe डिब्बे ڈبے",
    },
    "nature": {
        "river": "stream bend nadi नदी دریا",
        "trees": "tree forest roots pine woods ped pedon पेड़ पेड़ों दरख्त درخت درختوں",
        "waterfall": "falls spray waterfall jharna झरना آبشار",
        "cabin": "hut cottage कुटिया جھونپڑی",
    },
    "anatomy": {
        "body": "bodies chest torso seena छाती शरीर سینہ جسم",
        "heart": "blood cardiac pulse heartbeat pump dil दिल دل",
        "lungs": "lung oxygen breathe breath phephdon फेफड़े फेफड़ों पھیپھڑے پھیپھڑوں",
        "bones": "bone skeleton rib ribs skull pasliyon पसलियों ہڈیاں پسلیوں",
    },
    "city": {
        "towers": "tower skyline skyscrapers skyscraper buildings building इमारतों عمارتوں",
        "road": "roads traffic cars street streets route highway sadak सड़क سڑک",
        "bridge": "crossing bridges pul पुल پل",
        "park": "parks playground garden पार्क پارک",
    },
    "space": {
        "sun": "solar sunlight suraj सूरज سورج",
        "earth": "planet globe world dharti zameen धरती पृथ्वी زمین",
        "moon": "lunar satellite chand चाँद چاند",
        "rocket": "rockets astronaut spacecraft launch spaceship रॉकेट راکٹ",
    },
}
_HINTS = {
    "farm": "farms farming farmer khet खेत फ़ार्म फार्म فارم",
    "factory": "factories machines industrial automation plant assembly कारखाना مشینیں",
    "nature": "wildlife valley wilderness landscape mountain mountains jungle घाटी وادی",
    "city": "urban town traffic neighborhood neighborhoods cities shehar शहर शहरों شہر",
    "anatomy": "human medical organs xray circulation health biology शरीर جسم",
    "space": "astronomy orbit cosmos galaxy अंतरिक्ष خلا",
}
WORLDS = tuple(FOCUS)
CUSTOM_FOCUS = ("wide", "center", "left", "right", "front")
ALL_WORLDS = (*WORLDS, "custom")
PLANNERS = ("local", "openai", "gemini")
CAMERAS = ("wide", "close", "orbit", "overhead", "track", "low")
EFFECTS = ("pop", "thud", "whoosh", "ding", "splash", "click", "none")
_STAGES = dict(zip(FOCUS["farm"], (0.18, 0.30, 0.46, 0.60, 0.76, 0.90)))
_SFX = {
    "pond": "splash",
    "river": "splash",
    "waterfall": "splash",
    "gears": "click",
    "feeder": "click",
    "robot": "click",
    "duck": "pop",
    "barn": "thud",
    "fence": "thud",
    "eggs": "ding",
    "bridge": "thud",
    "rocket": "whoosh",
}
_PROMPTS = Path(__file__).resolve().parent / "prompts"


def _tokens(text):
    # \w loses dependent vowel signs in Indic scripts.
    return "".join(
        c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
        for c in unicodedata.normalize("NFC", text).casefold()
    ).split()


_LEX = {
    w: {token: focus for focus, aliases in names.items() for token in _tokens(focus + " " + aliases)}
    for w, names in FOCUS.items()
}
_HINT_WORDS = {w: set(_tokens(w + " " + aliases)) for w, aliases in _HINTS.items()}


def _scores(text):
    tokens = set(_tokens(text))
    return {w: 3 * len(tokens & _HINT_WORDS[w]) + len(tokens & _LEX[w].keys()) for w in WORLDS}


def resolve_world(text: str, world: str = "auto") -> str:
    if world in FOCUS:
        return world
    if world != "auto":
        raise ValueError(f"Unknown world {world!r}. Pick auto or one of {WORLDS}")
    scores = _scores(text)
    if max(scores.values()) == 0:
        raise ValueError(
            "No matching set. Choose a world explicitly or use Custom with an AI planner or asset list."
        )
    return max(scores, key=scores.get)


def _require_planner(planner):
    if planner not in PLANNERS:
        raise ValueError(f"Unknown planner. Choices: {PLANNERS}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _plan(planner, module, payload):
    """Send a single bounded scene brief. No code, tool calls, files or API secrets in the prompt."""
    system = (_PROMPTS / (module + ".md")).read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False)
    headers = {"Content-Type": "application/json"}
    if planner == "openai":
        base = os.getenv("ASTRA_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        addr = urllib.parse.urlsplit(base)
        if (
            not addr.hostname
            or addr.username
            or addr.query
            or addr.fragment
            or (
                addr.scheme != "https"
                and not (addr.scheme == "http" and addr.hostname in {"localhost", "127.0.0.1", "::1"})
            )
        ):
            raise ValueError("Use HTTPS or a loopback HTTP URL for ASTRA_OPENAI_BASE_URL")
        endpoint = base + "/chat/completions"
        # Never forward an unrelated OpenAI key to an override base.
        key = os.getenv("ASTRA_OPENAI_KEY") or (
            os.getenv("OPENAI_API_KEY") if addr.hostname == "api.openai.com" else None
        )
        if key:
            headers["Authorization"] = "Bearer " + key
        elif addr.hostname == "api.openai.com":
            raise ValueError("Set OPENAI_API_KEY for the openai planner")
        body = {
            "model": os.getenv("ASTRA_OPENAI_MODEL", "gpt-4.1-mini"),
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": data}],
            "response_format": {"type": "json_object"},
        }
    else:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("Set GEMINI_API_KEY for the gemini planner")
        model = urllib.parse.quote(os.getenv("ASTRA_GEMINI_MODEL", "gemini-2.5-flash"), safe="")
        endpoint = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
        headers["x-goog-api-key"] = key
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": data}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
    req = urllib.request.Request(endpoint, json.dumps(body).encode(), headers)
    try:
        with urllib.request.build_opener(_NoRedirect()).open(req, timeout=120) as stream:
            response = json.loads(stream.read(1 << 20))
        raw = (
            response["choices"][0]["message"]["content"]
            if planner == "openai"
            else response["candidates"][0]["content"]["parts"][-1]["text"]
        )
        result = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", raw.strip(), flags=re.I))
        if not isinstance(result, dict):
            raise ValueError()
        return result
    except urllib.error.HTTPError as err:
        raise RuntimeError(
            f"{planner} returned HTTP {err.code}. Check key, model, schema or limits."
        ) from None
    except OSError:
        raise RuntimeError(
            f"No response from {planner}. Check the endpoint or use planner local."
        ) from None
    except (AttributeError, KeyError, IndexError, TypeError, ValueError):
        raise ValueError(f"{planner} did not return a JSON object for {module}.") from None


def script_for(topic: str, world: str = "auto", language: str = "en", planner: str = "local") -> str:
    _require_planner(planner)
    if not topic.strip():
        raise ValueError("Topic is empty")
    if world == "custom":
        if planner == "local":
            raise ValueError("Custom topics require an AI planner. Or use --script with --assets.")
        from .assets import TYPES

        data = _plan(
            planner, "story", dict(topic=topic, world=world, language=language, sets={"custom": TYPES})
        )
        if not isinstance(data.get("script"), str) or not 0 < len(data["script"].strip()) <= 12000:
            raise ValueError("No usable script for the custom set")
        return data["script"].strip()
    if world != "auto" or planner == "local":
        world = resolve_world(topic, world)
    if planner == "local":
        code = language.lower().replace("_", "-")
        pack = (
            ROMAN
            if code in ("hi-latn", "ur-latn", "hinglish")
            else {"en": EN, "hi": HI, "ur": UR}.get(code.split("-")[0])
        )
        if not pack:
            raise ValueError(
                "Offline story demos support en, hi, ur and hi-Latn. Supply a script or select an AI planner."
            )
        return pack[world]
    answer = _plan(
        planner,
        "story",
        {
            "topic": topic,
            "language": language,
            "world": world,
            "sets": {k: list(v) for k, v in FOCUS.items()},
        },
    )
    script = answer.get("script")
    if not isinstance(script, str) or not script.strip() or len(script) > 12000:
        raise ValueError("Planner produced no usable short script")
    return script.strip()


def _num(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Invalid {name}, expected a finite number")
    return float(value)


def validate_board(board: dict, duration: float) -> dict:
    """Validate edits strictly and canonicalize sub-millisecond rounding."""
    duration = _num(duration, "duration")
    if duration <= 0 or not isinstance(board, dict):
        raise ValueError("Expected a storyboard object and a positive duration")
    world = board.get("world")
    shots = board.get("shots")
    if not isinstance(world, str) or world not in ALL_WORLDS:
        raise ValueError(f"Unknown world, expected one of {ALL_WORLDS}")
    if not isinstance(shots, list) or not shots:
        raise ValueError("Expected a nonempty list of shots")
    cursor = progress = 0.0
    clean = []
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            raise ValueError(f"Shot {i} must be an object")
        start = _num(shot.get("start"), "shot start")
        end = _num(shot.get("end"), "shot end")
        target = _num(shot.get("progress"), "progress")
        if abs(start - cursor) > 0.001 or end <= cursor or end > duration + 0.001:
            raise ValueError(f"Shot {i} must start at {cursor} and end later within the voice")
        if target < progress or target > 1:
            raise ValueError(f"Shot {i} would rewind the build or exceed 100%")
        for key, options in (
            ("camera", CAMERAS),
            ("focus", CUSTOM_FOCUS if world == "custom" else ("wide", *FOCUS[world])),
            ("sfx", EFFECTS),
        ):
            if shot.get(key) not in options:
                raise ValueError(f"Shot {i} requires {key} in {options}")
        if not isinstance(shot.get("caption"), str):
            raise ValueError(f"Shot {i} caption must be text")
        clean.append(dict(shot, start=cursor, end=min(duration, end), progress=target))
        cursor, progress = clean[-1]["end"], target
    if abs(cursor - duration) > 0.001 or clean[-1]["start"] >= duration:
        raise ValueError("Storyboard must cover the whole recording")
    clean[-1]["end"] = duration
    return dict(board, shots=clean)


def _choices(words, duration, world):
    """Make cuts on noun cues. Keep enough time to read each view."""
    minimum = min(1.15, duration / 4)
    lex = _LEX[world]
    cues = []
    for i, word in enumerate(words):
        focus = next((lex[t] for t in _tokens(word["w"]) if t in lex), None)
        if not focus:
            continue
        if focus == "duck" and i + 1 < len(words) and "farm" in _tokens(words[i + 1]["w"]):
            continue  # A title or reveal such as "your duck farm".
        if cues:
            prev = cues[-1][1]
            hold = minimum
            if world == "farm" and _STAGES[focus] > _STAGES[prev]:
                hold = min(0.76, minimum)
            if focus == prev or word["s"] - words[cues[-1][0]]["s"] < hold:
                continue
        cues.append((i, focus))
    if not cues:
        return [(0, "wide")]
    first_t = words[cues[0][0]]["s"]
    if first_t < minimum:
        cues[0] = (0, cues[0][1])
    else:
        cues.insert(0, (0, "wide"))
    if len(cues) > 1 and duration - words[cues[-1][0]]["s"] < 0.45:
        cues.pop()
    last_t = words[cues[-1][0]]["s"]
    if duration - last_t > minimum * 2 and cues[-1][1] != "wide":
        # A complete final sentence can carry a reveal without stealing the last action.
        for i in range(len(words) - 1, cues[-1][0], -1):
            t = words[i]["s"]
            if last_t + minimum <= t <= duration - minimum and re.search(
                r"[.?!।۔؟！。]$", words[i - 1]["w"]
            ):
                cues.append((i, "wide"))
                break
    return cues


def _fill_gaps(words, duration, cuts):
    """Carry the subject across long holds, changing only the angle on a breath."""
    extended = []
    for n, cut in enumerate(cuts):
        first = cut[0]
        extended.append(cut)
        stop = cuts[n + 1][0] if n + 1 < len(cuts) else len(words)
        end = duration if stop == len(words) else words[stop]["s"]
        while end - words[first]["s"] > 5.5:
            left = words[first]["s"]
            candidates = []
            for j in range(first + 1, stop):
                t = words[j]["s"]
                if t > min(left + 5.4, end - 1.4):
                    break
                if t - left >= 1.9:
                    pause = min(0.5, t - words[j - 1]["e"])
                    punctuation = bool(re.search(r"[,.?!।۔؟]$", words[j - 1]["w"]))
                    candidates.append((1.5 * punctuation + 2 * pause - abs(t - left - 3.4), j))
            if not candidates:
                break
            first = max(candidates)[1]
            extended.append((first, cut[1]))
    return extended


def _ai_cuts(words, world, planner):
    if len(words) > 650:
        raise ValueError("Planner accepts up to 650 words per short. Split the script or use local.")
    answer = _plan(
        planner,
        "camera",
        {
            "words": [[i, round(w["s"], 3), w["w"]] for i, w in enumerate(words)],
            "world": world,
            "sets": {k: ["wide", *v] for k, v in FOCUS.items()},
            "angles": CAMERAS,
            "sound": EFFECTS,
        },
    )
    if world == "auto":
        world = answer.get("world")
    if not isinstance(world, str) or world not in FOCUS:
        raise ValueError("Planner needs to name a valid built-in world")
    decisions = answer.get("shots")
    if not isinstance(decisions, list) or not decisions:
        raise ValueError("Planner returned no shots")
    cuts, styles = [], {}
    for item in decisions:
        idx = item.get("index") if isinstance(item, dict) else None
        if type(idx) is not int or not 0 <= idx < len(words) or (cuts and idx <= cuts[-1][0]):
            raise ValueError(
                "Invalid shot indices. Use consecutive ascending cue positions within the transcript."
            )
        if not cuts and idx != 0:
            raise ValueError("First shot must begin at word zero")
        if item.get("focus") not in ("wide", *FOCUS[world]):
            raise ValueError("Planner asked for an unavailable subject")
        if item.get("camera") not in CAMERAS or item.get("sfx") not in EFFECTS:
            raise ValueError("Unknown camera or sound cue from planner")
        cuts.append((idx, item["focus"]))
        styles[idx] = (item["camera"], item["sfx"])
    return world, cuts, styles


def direct(words: list[dict], duration: float, world: str = "auto", planner: str = "local") -> dict:
    """Pin every boundary to a real word, never an LLM-invented timestamp."""
    _require_planner(planner)
    duration = _num(duration, "duration")
    if duration <= 0 or not words:
        raise ValueError("Need timed words and positive duration")
    last = 0.0
    for word in words:
        if not isinstance(word, dict) or not isinstance(word.get("w"), str):
            raise ValueError("Expected w, s and e for each spoken word")
        s, e = _num(word.get("s"), "word start"), _num(word.get("e"), "word end")
        if not last <= s < duration or e < s:
            raise ValueError("Words must be sorted and start within the recording")
        last = s
    text = " ".join(w["w"] for w in words)
    styles = {}
    if planner == "local":
        world = resolve_world(text, world)
        cuts = _choices(words, duration, world)
    else:
        if world != "auto":
            resolve_world(text, world)
        world, cuts, styles = _ai_cuts(words, world, planner)
    cuts = _fill_gaps(words, duration, cuts)
    shots = []
    progress = 0.0
    seen = set()
    for n, (first, focus) in enumerate(cuts):
        final = n + 1 == len(cuts)
        stop = len(words) if final else cuts[n + 1][0]
        start = 0.0 if n == 0 else words[first]["s"]
        end = duration if final else words[stop]["s"]
        if world == "farm":
            # Never remove an established part when a camera returns to it.
            progress = max(progress, _STAGES.get(focus, min(0.04, end / duration)))
        else:
            progress = end / duration
        if final:
            progress = 1.0
        if focus == "wide":
            camera = "wide" if n == 0 else "orbit" if final else ("wide", "track", "overhead")[n % 3]
        elif focus in ("pond", "road", "river", "conveyor"):
            camera = "track" if n % 2 else "overhead"
        elif focus in ("barn", "towers", "rocket", "waterfall"):
            camera = "low"
        else:
            camera = ("orbit", "close", "track", "close")[n % 4]
        if shots and shots[-1]["camera"] == camera:
            camera = "orbit" if camera != "orbit" else "wide"
        sound = "none" if focus in seen else _SFX.get(focus, "none")
        if first in styles:
            camera, sound = styles[first]
        seen.add(focus)
        shots.append(
            {
                "start": start,
                "end": end,
                "focus": focus,
                "camera": camera,
                "progress": progress,
                "caption": " ".join(w["w"] for w in words[first:stop]),
                "sfx": sound,
            }
        )
    # Preview the payoff during the opening question, then cut to the unbuilt land.
    if (
        world == "farm"
        and planner == "local"
        and len(shots) > 2
        and shots[0]["focus"] == "wide"
        and shots[1]["focus"] == "pond"
        and "breakfast" in shots[0]["caption"].lower()
    ):
        shots[0].update(preview_complete=True, focus="eggs", camera="track", sfx="click")
        closing = next((j + 1 for j, w in enumerate(words[:-1]) if "?" in w["w"]), None)
        if closing and 0.5 < words[closing]["s"] < shots[0]["end"]:
            split = words[closing]["s"]
            shots[0].update(end=split, caption=" ".join(w["w"] for w in words[:closing]))
            shots[1].update(
                start=split, caption=" ".join(w["w"] for w in words[closing:] if w["s"] < shots[1]["end"])
            )
    return validate_board({"world": world, "shots": shots}, duration)
