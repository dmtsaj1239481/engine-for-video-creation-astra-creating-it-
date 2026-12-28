"""Custom stage direction. A planner returns geometry and timing, never Python."""

from . import director as d
from .assets import TYPES, check
from .worlds.props import HINTS


def compose(words, duration, planner, style, items):
    if planner == "local":
        if not items:
            raise ValueError("Custom needs --assets or an AI planner. Try examples/wind.json")
        cuts = d._fill_gaps(words, duration, [(0, "wide")])
        result = {
            "shots": [
                dict(index=i, focus="wide", camera=("wide", "track", "orbit")[j % 3], sfx="none")
                for j, (i, _) in enumerate(cuts)
            ]
        }
    else:
        if len(words) > 650:
            raise ValueError("Split custom planner calls at 650 words")
        result = d._plan(
            planner,
            "stage",
            dict(
                assets=TYPES,
                hints=HINTS,
                style=style,
                angles=d.CAMERAS,
                sound=d.EFFECTS,
                words=[[i, round(w["s"], 3), w["w"]] for i, w in enumerate(words)],
                duration=duration,
            ),
        )
    assets = check(items if items is not None else result.get("assets"))
    cuts = result.get("shots")
    if not assets or not isinstance(cuts, list) or not cuts:
        raise ValueError("Custom scene has no assets or shots")
    ids = []
    for s in cuts:
        k = s.get("index") if isinstance(s, dict) else None
        if type(k) != int or not 0 <= k < len(words) or (not ids and k != 0) or (ids and k <= ids[-1]):
            raise ValueError("Custom shots must start at word zero and advance through real words")
        ids.append(k)
    shots = []
    for cut, start, stop in zip(cuts, ids, ids[1:] + [len(words)]):
        end = words[stop]["s"] if stop < len(words) else duration
        shots.append(
            dict(
                start=words[start]["s"] if start else 0,
                end=end,
                progress=end / duration,
                camera=cut.get("camera"),
                focus=cut.get("focus"),
                sfx=cut.get("sfx", "none"),
                caption=" ".join(w["w"] for w in words[start:stop]),
            )
        )
    return d.validate_board({"world": "custom", "shots": shots, "assets": assets}, duration)
