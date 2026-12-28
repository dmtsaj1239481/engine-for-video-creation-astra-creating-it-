# Direct a short

A voice track is the clock. If a recording or script already exists, use it. The planner chooses a camera plan on that existing narration. Supplying a board lets you make precise production decisions yourself.

## Choose the author

| Planner | Topic input | Direction | Data sent by the director |
|---|---|---|---|
| `local` | Picks one of six scripted demos in English, Hindi, Urdu or Roman Hinglish | Keyword cues and punctuation | None |
| `openai` | New script from a topic | Chat Completions JSON | Topic for writing, then words and timing for direction |
| `gemini` | New script from a topic | Gemini JSON | Topic for writing, then words and timing for direction |

The local demo language codes are `en`, `hi`, `ur` and `hi-Latn`. A matching voice is a separate requirement. Local mode picks a demonstration by world, so two prompts for a duck farm produce the same script. Unmatched text in offline auto mode asks for an explicit world. For specific content, supply the actual narration or set up a planner. The Custom world lets the planner compose an original layout and animate primitives or library assets. See [scene data](ENGINE.md). For more complex subjects, add the missing geometry first. Check facts and artistic fit before publishing. Review the other [speech options](SPEECH.md) for network and model requirements.

**Local language model**. Start a compatible server that accepts Chat Completions with JSON response mode. Set these values in your shell and choose `openai` as planner.

```sh
export ASTRA_OPENAI_BASE_URL=http://127.0.0.1:11434/v1
export ASTRA_OPENAI_MODEL=qwen3:8b
```

Choose the installed model by name. Use `ASTRA_OPENAI_KEY` only when the custom endpoint requires authentication. Remote endpoints require HTTPS. Do not put keys into project files.

**Hosted planner**. For the standard OpenAI endpoint use `OPENAI_API_KEY` and optionally `ASTRA_OPENAI_MODEL` (default `gpt-4.1-mini`). For Google AI use `GEMINI_API_KEY` and optionally `ASTRA_GEMINI_MODEL` (default `gemini-2.5-flash`). Hosted calls may cost money. A new topic normally means two requests, one for narration and one for shot choices. A supplied transcript needs only direction. Failures surface immediately without retry or substitution.

## Keep context small

Custom includes [stage.md](../astra/prompts/stage.md) in place of camera direction. In preset mode [story.md](../astra/prompts/story.md) and [camera.md](../astra/prompts/camera.md) run as AI prompts. One request contains the relevant card, available subjects and either the topic or indexed words. The engine does not send repository files, images or audio to the planner. The director accepts up to 650 words per AI request. Longer projects can use local direction or a series of shorter projects. The [optional editing cards](../astra/prompts/README.md) guide human and agent reviews.

## Adjust the edit

A board has one world and a chronological array of shots. This example covers a four-second recording.

```json
{
  "world": "farm",
  "shots": [
    {"start":0,"end":2,"focus":"pond","camera":"track","progress":0.18,"caption":"Start at the pond.","sfx":"splash"},
    {"start":2,"end":4,"focus":"duck","camera":"close","progress":0.30,"caption":"Now add the ducks.","sfx":"pop"}
  ]
}
```

All times are absolute seconds from the recording start. Cuts share one boundary. The first starts at zero and the last ends at the exact duration. Keep progress between zero and one, never decreasing. Each shot moves toward its specified end progress. The farm builds in stages. Stopping before one is useful for an unfinished build. For every world, `wide` is a legal focus.

| World | Additional focus choices |
|---|---|
| farm | pond .18, duck .30, fence .46, barn .60, feeder .76, eggs .90, reveal with wide 1 |
| factory | conveyor, gears, robot, boxes |
| city | towers, road, bridge, park |
| nature | river, trees, waterfall, cabin |
| anatomy | body, heart, lungs, bones |
| space | sun, earth, moon, rocket |

Pick a camera from `wide close orbit overhead track low` and an effect from `pop thud whoosh ding splash click none`. The shot caption describes the covered words. Burned captions and SRT come from timed words, so correct the transcript itself for spelling changes. The board validator checks fields, continuity and vocabulary. It cannot check if a physical object looks correct at a cut. Scrub the actual render for that.

## Captions

Active words brighten and the line pulses gently. Captions avoid the margins in portrait, landscape and square. English, Hindi and Urdu use included [Noto fonts](../astra/fonts/SOURCES.md). Use a Pillow build with libraqm for Indic and Arabic shaping. For another writing system set `ASTRA_FONT` to a local TrueType file that includes its glyphs. Mixed bidirectional text, unusual punctuation, emoji and unusually long single words require visual review. SRT uses compact phrase groups with no baked effects.

## Test the director offline

```sh
python -m unittest discover -s tests -p test_director.py
python -m unittest discover -s tests -p test_captions.py
```

The provider tests simulate JSON envelopes. They do not check paid endpoint availability, model quality or factual accuracy.
