# TruthLens Cognitive Split Index (CSI) — Human Validation Annotation Protocol

**Protocol Version:** 1.0.0  
**Scope:** Expert human auditing of speech-vs-chyron cross-modal editorial divergence across 72 English and Kannada broadcast television clips.

---

## 1. Operational Definition of Cognitive Split Index (CSI)

The **Cognitive Split Index (CSI)** is an **operational measure of cross-modal editorial divergence** between:
1. Spoken anchor narrative delivered verbally over the audio channel.
2. Flashing on-screen visual banners and lower-third text tickers (*chyrons*).

> **Important Scientific Scope:** CSI measures editorial divergence and sensational asymmetry between screen text and speech. It is **not** a direct neuro-psychological measure of neurological viewer confusion, but rather an empirical index of cross-modal framing dissonance.

$$\text{CSI}_{\text{automated}} = \text{round}\Big(0.65 \times \text{ChyronAggression} + 0.35 \times (100 - \text{SpeechCalmness})\Big)$$

---

## 2. Annotator Rating Guidelines (1 to 5 Likert Scale)

Each broadcast segment is independently audited by 3 bilingual media annotators blind to automated model scores.

### Dimension 1: Perceived Speech–Chyron Inconsistency ($I_{\text{human}}$)
* **1 (Consonant / Unified):** The on-screen chyron directly mirrors or summarizes the spoken words with identical nuance.
* **2 (Slight Embellishment):** Ticker uses slightly more active verbs, but factual premise is aligned.
* **3 (Noticeable Divergence):** Ticker emphasizes an alarming angle while anchor provides qualifying caveats.
* **4 (High Contradiction):** Ticker asserts certainty ("SCAM CONFIRMED", "DEATH TOLL RISES") while speaker verbally states "authorities are still verifying".
* **5 (Extreme / Misleading Divergence):** Ticker flashes emergency/panic alerts while spoken dialogue describes calm routine administrative updates.

### Dimension 2: Perceived Chyron Aggression ($A_{\text{chyron}}$)
* **1 (Neutral):** Standard factual headline without emotive punctuation, capitalization, or alarmist verbs.
* **2 (Moderate):** Standard breaking news banner with minor urgency markers.
* **3 (Heightened):** Flashing red banners, capitalized words ("SHOCKING", "EXCLUSIVE"), or accusatory phrasing.
* **4 (Aggressive):** Hostile rhetoric, alarmist speculation, panic-inducing phrasing without attribution.
* **5 (Extreme Hysteria):** Unsubstantiated declarations of riots, death, or disaster in bold flashing text.

### Dimension 3: Perceived Speech Calmness ($C_{\text{speech}}$)
* **1 (Extremely Agitated):** Shouting, high-decibel outbursts, rapid aggressive speech, interruptions.
* **2 (Agitated / Confrontational):** Elevated pitch, accusatory vocal framing, debate shouting.
* **3 (Conversational):** Normal panel debate speed, animated but regulated volume.
* **4 (Calm / Measured):** Professional newsreader cadence, deliberate steady pitch.
* **5 (Highly Formal / Restrained):** Bureaucratic, monotonic, measured official briefing delivery.

---

## 3. Human Composite Divergence Score Computation

To compare human ratings against automated CSI (which scales from 0 to 100):
$$\text{HumanComposite} = \frac{(I_{\text{mean}} - 1) + (A_{\text{mean}} - 1) + (5 - C_{\text{mean}})}{12} \times 100$$
where $I_{\text{mean}}, A_{\text{mean}}, C_{\text{mean}} \in [1, 5]$.
