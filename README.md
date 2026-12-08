# X-AUDIO-HARSHNESS-REDUCTION-001 — Test Bundle (Case 001)

Third-party reproduction bundle for the harshness-reduction test defined by
format **X-AUDIO-HARSHNESS-REDUCTION-001 v0.1** (Declared, 2026-12-08).

The script detects narrow spectral peaks standing out in the 1.5–10 kHz band
of an AI-generated track (long-term average spectrum vs. a median-filtered
trend) and applies gentle static cuts (max −4 dB per peak, −6 dB combined).
It reports measurements as JSON. Whether the result *sounds* better is a
human judgment and is not claimed by this bundle.

## Contents

| File | SHA-256 |
|---|---|
| `harshness-reduce-v01.py` | `b90e6934f36affe2fc45f1daeeed0dc58d002c32508248405108111f1652b810` |
| `just-say-ok-excerpt-25s.wav` | `f391ff27a7e12bac93858a4949088947feb66a4f3402f4f3278e2ddf770aa6c5` |
| `just-say-ok-excerpt-25s-reduced.wav` | `a1f86bbb28b5809aef260e394b635f71fc2f8b2abac99f48693b6d88059e443c` |

- Excerpt: 25 seconds (90.0–115.0 s) of "Just Say OK" (48 kHz, stereo,
  16-bit), selected as the 25-second window with the highest 2–8 kHz energy
  ratio in the full track. The full track is not published here.
- `just-say-ok-excerpt-25s-reduced.wav` is the reference output produced by
  the author's local run of the script on the excerpt.

## Reproduction

```
pip install numpy scipy
python3 harshness-reduce-v01.py just-say-ok-excerpt-25s.wav out.wav
sha256sum out.wav
```

Expected: the JSON report lists 8 detected peaks (1570.3 / 1757.8 / 1869.1 /
2103.5 / 2337.9 / 2794.9 / 4189.5 / 8601.6 Hz, each cut 4.0 dB), band energy
2–4 kHz moves from −29.06 dB to −33.78 dB, RMS from −18.91 dB to −19.56 dB,
and `out.wav` is byte-identical to the reference output
(SHA-256 `a1f86bbb…443c`).

## Status

- Local run (author's environment): complete, measurements above.
- Third-party reproduction: **successful** — Grok, two independent runs
  (2026-12-08), each producing a byte-identical output
  (SHA-256 `a1f86bbb…443c`). Further independent runs remain welcome; a
  code review alone does not count as re-execution — please attach the
  JSON report and the output hash.
- Case 001 was formally adopted as **Verified** by the author's
  adjudication (2026-12-08). Protocol v0.1 remains **Declared**;
  production application to full tracks remains **Pending**.
- Adoption of any third-party result into the official record is by the
  author's adjudication only.

Author: Yuji Marutani / OAOL Research
