"""
Generate Genuine Original TruthLens 2.8 Dashboard Two-Video Experience
----------------------------------------------------------------------
Produces two crisp, original, muted H.264 MP4 videos (plus PNG posters and
WebVTT closed captions) using the authentic TruthLens dark intelligence visual
identity — ZERO stock footage, ZERO fabricated real publisher claims, ZERO
"Tutorial" or "How to Use" labels:

  1. frontend/public/media/truthlens-platform-overview.mp4 (16s, 960x540, 24fps)
     "How TruthLens Works — Platform Overview"
     Covers all 7 platform modules with animated data flows:
       1. Live News  2. Community Signals  3. Information DNA
       4. Multimodal Verification  5. Evidence Explorer
       6. Emotion Intelligence (zero truth verdicts)  7. History & System Health

  2. frontend/public/media/understanding-information-dna.mp4 (24s, 960x540, 24fps)
     "Understanding Information DNA — From Story Origin to Source Propagation"
     Full 8-scene educational walkthrough using clearly labelled DEMONSTRATION DATA:
       Scene 1: Introduction · Scene 2: Story Origin · Scene 3: Source Relationships
       Scene 4: Information Propagation · Scene 5: Cross-Lingual Propagation
       Scene 6: Independence & Duplicate Detection · Scene 7: Reading the Results
       Scene 8: Final Understanding (Provenance != Proof of Truth)

Also preserves `information-dna-explainer.mp4` for Information DNA page compatibility.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import List, Tuple

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MEDIA_DIR = PROJECT_ROOT / "frontend" / "public" / "media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _encode_mp4(frames: List[Image.Image], out_path: Path, fps: int = 24) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    w, h = frames[0].size
    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-an", "-vcodec", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "24", "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for fr in frames:
        proc.stdin.write(np.asarray(fr.convert("RGB"), dtype=np.uint8).tobytes())
    proc.stdin.close()
    _, err = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg encode failed for {out_path.name}: {err.decode('utf-8', errors='replace')[:300]}")


def _rbox(draw: ImageDraw.ImageDraw, xy: Tuple[int, int, int, int], fill, outline, radius: int = 12, width: int = 2) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def _bg_canvas(w: int, h: int, t: float) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (w, h), (7, 11, 22))
    d = ImageDraw.Draw(img)
    for gx in range(0, w, 48):
        d.line([(gx, 0), (gx, h)], fill=(14, 22, 39), width=1)
    for gy in range(0, h, 48):
        d.line([(0, gy), (w, gy)], fill=(14, 22, 39), width=1)
    # Subtle animated ambient particles
    for k in range(12):
        px = int(((k * 83 + t * (16 + (k % 4) * 5)) % (w - 40)) + 20)
        py = int(((k * 47 + (k % 3) * 120) % (h - 60)) + 30)
        d.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(30, 58, 110))
    return img, d


def build_platform_overview_video() -> None:
    w, h, fps, secs = 960, 540, 24, 16
    total = fps * secs
    f_title = _font(26, bold=True)
    f_sub = _font(15)
    f_card = _font(15, bold=True)
    f_body = _font(12)
    f_badge = _font(11, bold=True)

    stage_meta = [
        ("PHASE 1 / 4 · THREE SEPARATED STREAMS", "Live News (EN/KN RSS+SSE) · Community Signals (Unverified) · Information DNA (Provenance)"),
        ("PHASE 2 / 4 · VERIFICATION & EVIDENCE", "Multimodal Verification (Text/Image/Video/URL, DB-Only) & Evidence Explorer"),
        ("PHASE 3 / 4 · STANDALONE EMOTION", "22-Class Multi-Label Textual · Vocal Prosody · Facial Cues (ZERO Truth Verdicts)"),
        ("PHASE 4 / 4 · AUDIT, HISTORY & OPS", "Investigation History · Shareable Reports · System Health & Publisher Diversity (HHI)"),
    ]

    frames: List[Image.Image] = []
    for i in range(total):
        t = i / float(fps)
        phase = min(3, int(t // 4.0))
        img, d = _bg_canvas(w, h, t)

        _rbox(d, (32, 18, 360, 44), fill=(15, 29, 54), outline=(59, 130, 246), radius=11, width=1)
        d.text((44, 24), f"VIDEO 1 · {stage_meta[phase][0]}", fill=(147, 197, 253), font=f_badge)
        d.text((32, 52), "How TruthLens Works — Platform Overview", fill=(241, 245, 249), font=f_title)
        d.text((32, 85), stage_meta[phase][1], fill=(148, 163, 184), font=f_sub)

        # Column 1: 3 Streams
        streams = [
            ("1. Live News", "Auto EN & KN RSS + SSE", "Published news evidence DB", (59, 130, 246), 124),
            ("2. Community Signals", "Anonymous unverified leads", "Quarantine scan · Future match", (245, 158, 11), 228),
            ("3. Information DNA", "Story origin & syndication", "Provenance · Not proof of truth", (139, 92, 246), 332),
        ]
        for idx, (st_t, st_s, st_n, col, y0) in enumerate(streams):
            hl = phase == 0 or (phase == 3)
            _rbox(d, (32, y0, 292, y0 + 88), fill=(16, 28, 52) if hl else (12, 19, 34), outline=col if hl else (36, 50, 74), width=2 if hl else 1)
            d.ellipse((46, y0 + 16, 58, y0 + 28), fill=col)
            d.text((66, y0 + 12), st_t, fill=(241, 245, 249), font=f_card)
            d.text((46, y0 + 38), st_s, fill=(203, 213, 225), font=f_body)
            d.text((46, y0 + 58), st_n, fill=(148, 163, 184), font=f_body)

        # Column 2: Multimodal Verification + Evidence Explorer
        hl_mid = phase in (1, 3)
        _rbox(d, (336, 124, 642, 420), fill=(13, 28, 48) if hl_mid else (11, 19, 34), outline=(16, 185, 129) if hl_mid else (36, 52, 78), width=2 if hl_mid else 1)
        d.text((352, 138), "4. Multimodal Verification", fill=(52, 211, 153), font=f_card)
        d.text((352, 160), "Text · Image · Video · URL (DB-Only)", fill=(148, 163, 184), font=f_badge)

        inner_boxes = [
            ("OCR · dHash · Keyframes · Safe URL", "Excludes self-articles & syndication", 186, phase == 1),
            ("5. Evidence Explorer", "Supporting vs contradicting excerpts", 258, phase == 1),
            ("Strict Separation Guarantee", "Published news != unverified leads", 330, phase in (0, 1, 3)),
        ]
        for bt, bs, by, bhl in inner_boxes:
            _rbox(d, (350, by, 628, by + 60), fill=(17, 36, 60) if bhl else (14, 24, 42), outline=(52, 211, 153) if bhl else (42, 58, 84), radius=10, width=2 if bhl else 1)
            d.text((362, by + 11), bt, fill=(241, 245, 249), font=f_body)
            d.text((362, by + 32), bs, fill=(148, 163, 184), font=f_badge)

        # Column 3: Emotion Intelligence + History + System Health
        right_cards = [
            ("6. Emotion Intelligence", "22-Class Text · Vocal · Facial", "NEVER generates truth verdicts", (236, 72, 153), 124, phase in (2, 3)),
            ("7a. Investigation History", "Saved audit trails & reports", "Claim-level review & export", (6, 182, 212), 228, phase == 3),
            ("7b. System Health & Ops", "Feed uptime · Parent-org HHI", "19 feeds · ClamAV · Benchmarks", (52, 211, 153), 332, phase == 3),
        ]
        for rt_t, rt_s, rt_n, col, y0, rhl in right_cards:
            _rbox(d, (684, y0, 928, y0 + 88), fill=(18, 28, 52) if rhl else (12, 19, 34), outline=col if rhl else (36, 50, 74), width=2 if rhl else 1)
            d.ellipse((698, y0 + 16, 710, y0 + 28), fill=col)
            d.text((718, y0 + 12), rt_t, fill=(241, 245, 249), font=f_card)
            d.text((698, y0 + 38), rt_s, fill=(203, 213, 225), font=f_body)
            d.text((698, y0 + 58), rt_n, fill=(148, 163, 184), font=f_badge)

        # Animated connecting signals
        pulse = (t % 1.4) / 1.4
        for y_mid in (168, 272, 376):
            d.line([(292, y_mid), (336, y_mid)], fill=(59, 130, 246), width=2)
            px = int(292 + 44 * pulse)
            d.ellipse((px - 4, y_mid - 4, px + 4, y_mid + 4), fill=(147, 197, 253))
            d.line([(642, y_mid), (684, y_mid)], fill=(16, 185, 129), width=2)
            px2 = int(642 + 42 * pulse)
            d.ellipse((px2 - 4, y_mid - 4, px2 + 4, y_mid + 4), fill=(110, 231, 183))

        # Bottom timeline bar & caption banner
        _rbox(d, (32, 444, 928, 522), fill=(10, 17, 32), outline=(30, 45, 70), radius=10, width=1)
        prog_w = int((928 - 56) * (t / float(secs)))
        d.rounded_rectangle((44, 456, 44 + max(18, prog_w), 463), radius=4, fill=(59, 130, 246))
        captions = [
            "Three separate streams enter TruthLens: verified Live News, unverified Community Signals, and Information DNA.",
            "Multimodal Verification checks Text, Images, Videos & URLs exclusively against stored news in Evidence Explorer.",
            "Emotion Intelligence analyzes 22-class textual, vocal & facial signals separately — without ever making truth verdicts.",
            "Investigation History & System Health preserve complete audit trails, publisher diversity (HHI), and honest limitations.",
        ]
        d.text((44, 474), captions[phase], fill=(226, 232, 240), font=f_body)
        d.text((44, 496), "TruthLens 2.8 · Original Platform Architecture Animation · Muted by Default · WebVTT Captions Included", fill=(100, 116, 139), font=f_badge)
        frames.append(img)

    mp4 = MEDIA_DIR / "truthlens-platform-overview.mp4"
    poster = MEDIA_DIR / "truthlens-platform-overview-poster.png"
    vtt = MEDIA_DIR / "truthlens-platform-overview-captions.vtt"
    _encode_mp4(frames, mp4, fps=fps)
    frames[int(fps * 5.0)].save(poster, format="PNG")
    vtt.write_text(
        "WEBVTT\n\n"
        "00:00.000 --> 00:04.000\n"
        "Phase 1: Live News ingests English and Kannada RSS feeds, while Community Signals and Information DNA remain strictly separated.\n\n"
        "00:04.000 --> 00:08.000\n"
        "Phase 2: Multimodal Verification checks text, images, videos, and URLs strictly against stored news inside Evidence Explorer.\n\n"
        "00:08.000 --> 00:12.000\n"
        "Phase 3: Emotion Intelligence evaluates 22-class textual, vocal, and facial cues separately without generating truth verdicts.\n\n"
        "00:12.000 --> 00:16.000\n"
        "Phase 4: Investigation History and System Health preserve audit trails, publisher diversity metrics, and honest system diagnostics.\n",
        encoding="utf-8",
    )
    # Keep legacy filename synced so any old references never 404
    shutil.copyfile(mp4, MEDIA_DIR / "truthlens-workflow-walkthrough.mp4")
    shutil.copyfile(poster, MEDIA_DIR / "truthlens-workflow-poster.png")
    shutil.copyfile(vtt, MEDIA_DIR / "truthlens-workflow-captions.vtt")
    print(f"Generated {mp4.name} ({mp4.stat().st_size} bytes, {secs}s, {w}x{h})")


def build_information_dna_8scene_video() -> None:
    w, h, fps, secs = 960, 540, 24, 24
    total = fps * secs
    f_title = _font(25, bold=True)
    f_sub = _font(15)
    f_h = _font(16, bold=True)
    f_b = _font(13)
    f_sm = _font(11, bold=True)

    scenes = [
        ("SCENE 1 / 8 · INTRODUCTION", "What Information DNA Means", "Tracing where a story first appeared and how it propagated across publishers matters before trusting repetition."),
        ("SCENE 2 / 8 · STORY ORIGIN", "Earliest Discovered Report vs. Confirmed Original Source", "An earliest timestamped report in the database is NOT automatically a confirmed original source."),
        ("SCENE 3 / 8 · SOURCE RELATIONSHIPS", "Mapping Publishers, Wire Syndication & Aggregation", "Provenance graphs distinguish original reporting, wire syndication, aggregators, and independent coverage."),
        ("SCENE 4 / 8 · INFORMATION PROPAGATION", "Tracking Propagation Across Publication Timestamps", "Publication timestamps separate rapid verbatim copying from later independent field reporting."),
        ("SCENE 5 / 8 · CROSS-LINGUAL PROPAGATION", "Connecting English & Kannada Coverage Safely", "Semantically linked EN and Kannada reports are connected without assuming identical translations or claims."),
        ("SCENE 6 / 8 · INDEPENDENCE & DUPLICATES", "Why Multiple Articles Do Not Equal Multiple Sources", "Four reprints of one wire dispatch collapse into ONE independent reporting path."),
        ("SCENE 7 / 8 · READING THE RESULTS", "Interpreting Provenance Nodes, Edges & Origin Labels", "When primary source evidence is missing, TruthLens explicitly reports ORIGIN_NOT_ESTABLISHED."),
        ("SCENE 8 / 8 · FINAL UNDERSTANDING", "Provenance Illuminates Spread — Never Proof of Truth", "Information DNA helps investigators inspect origin and spread. Provenance alone is NOT proof of factual accuracy."),
    ]

    frames: List[Image.Image] = []
    for i in range(total):
        t = i / float(fps)
        scene = min(7, int(t // 3.0))
        st = t - scene * 3.0
        pulse = (st % 1.5) / 1.5
        img, d = _bg_canvas(w, h, t)

        # Header + Explicit Demonstration Data Banner
        _rbox(d, (32, 16, 360, 42), fill=(29, 20, 56), outline=(139, 92, 246), radius=10, width=1)
        d.text((44, 22), f"VIDEO 2 · {scenes[scene][0]}", fill=(196, 181, 253), font=f_sm)
        _rbox(d, (620, 16, 928, 42), fill=(40, 28, 12), outline=(245, 158, 11), radius=10, width=1)
        d.text((634, 22), "DEMONSTRATION DATA · ILLUSTRATIVE EXAMPLE", fill=(252, 211, 77), font=f_sm)

        d.text((32, 50), "Understanding Information DNA — Story Origin to Propagation", fill=(241, 245, 249), font=f_title)
        d.text((32, 82), scenes[scene][1], fill=(167, 139, 250), font=f_sub)

        # Main visual stage box (32, 112, 928, 428)
        _rbox(d, (32, 112, 928, 428), fill=(11, 18, 34), outline=(36, 48, 76), radius=14, width=1)

        if scene == 0:
            # Scene 1: DNA helix + 3 key questions
            for k in range(18):
                x = 90 + k * 44
                y1 = int(210 + 36 * np.sin(k * 0.55 + t * 2.4))
                y2 = int(210 - 36 * np.sin(k * 0.55 + t * 2.4))
                d.line([(x, y1), (x, y2)], fill=(51, 65, 100), width=2)
                d.ellipse((x - 7, y1 - 7, x + 7, y1 + 7), fill=(59, 130, 246))
                d.ellipse((x - 7, y2 - 7, x + 7, y2 + 7), fill=(139, 92, 246))
            cards = [
                ("Where did it start?", "Trace earliest stored record", 70),
                ("Who copied whom?", "Detect shared wire & text overlap", 355),
                ("How many paths?", "Count true independent reporting", 640),
            ]
            for ct, cs, cx in cards:
                _rbox(d, (cx, 295, cx + 250, 392), fill=(16, 26, 48), outline=(139, 92, 246), radius=12, width=2)
                d.text((cx + 18, 315), ct, fill=(241, 245, 249), font=f_h)
                d.text((cx + 18, 348), cs, fill=(148, 163, 184), font=f_b)

        elif scene == 1:
            # Scene 2: Earliest Discovered vs Confirmed Original Source
            _rbox(d, (72, 165, 430, 375), fill=(18, 32, 54), outline=(59, 130, 246), radius=12, width=2)
            d.text((92, 185), "Earliest Discovered Report", fill=(147, 197, 253), font=f_h)
            d.text((92, 218), "Demo Report A · 08:15 UTC", fill=(226, 232, 240), font=f_b)
            d.text((92, 246), "Earliest timestamp found in TruthLens.", fill=(148, 163, 184), font=f_b)
            d.text((92, 274), "An earlier offline or unindexed source", fill=(148, 163, 184), font=f_b)
            d.text((92, 298), "may still exist outside the database.", fill=(252, 211, 77), font=f_b)

            _rbox(d, (510, 165, 888, 375), fill=(14, 34, 42), outline=(16, 185, 129), radius=12, width=2)
            d.text((530, 185), "Confirmed Original Source", fill=(110, 231, 183), font=f_h)
            d.text((530, 218), "Primary Release / Official Circular", fill=(226, 232, 240), font=f_b)
            d.text((530, 246), "Requires explicit primary document", fill=(148, 163, 184), font=f_b)
            d.text((530, 274), "reference or direct agency attribution.", fill=(148, 163, 184), font=f_b)
            d.text((530, 298), "Never guessed from timestamp alone.", fill=(52, 211, 153), font=f_b)

            d.line([(430, 270), (510, 270)], fill=(148, 163, 184), width=2)
            d.text((444, 246), "!=", fill=(248, 113, 113), font=f_title)

        elif scene == 2:
            # Scene 3: Animated provenance graph with 4 relationship types
            nodes = [
                (80, 230, "Demo Agency Dispatch", "Origin / Primary Ref", (16, 185, 129)),
                (380, 145, "Demo Outlet B", "Wire Syndication", (245, 158, 11)),
                (380, 315, "Demo Daily C", "Independent Reporting", (59, 130, 246)),
                (680, 145, "Demo Aggregator D", "Aggregator Repost", (148, 163, 184)),
                (680, 315, "Demo Regional E", "Corroborating Field Report", (139, 92, 246)),
            ]
            edges = [(0, 1, (245, 158, 11)), (1, 3, (148, 163, 184)), (0, 2, (59, 130, 246)), (2, 4, (139, 92, 246))]
            for a, b, col in edges:
                x1, y1 = nodes[a][0] + 205, nodes[a][1] + 35
                x2, y2 = nodes[b][0], nodes[b][1] + 35
                d.line([(x1, y1), (x2, y2)], fill=col, width=3)
                px, py = int(x1 + (x2 - x1) * pulse), int(y1 + (y2 - y1) * pulse)
                d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(255, 255, 255))
            for nx, ny, nt, ns, col in nodes:
                _rbox(d, (nx, ny, nx + 208, ny + 72), fill=(15, 24, 44), outline=col, width=2)
                d.text((nx + 12, ny + 13), nt, fill=(241, 245, 249), font=f_b)
                d.text((nx + 12, ny + 38), ns, fill=col, font=f_sm)

        elif scene == 3:
            # Scene 4: Publication Timestamp Propagation Timeline
            d.line([(80, 250), (880, 250)], fill=(59, 130, 246), width=3)
            stops = [
                (110, "08:15 UTC", "Demo Report A", "Initial Report", (16, 185, 129)),
                (350, "08:42 UTC", "Demo Outlet B", "82% Shingle Copy", (245, 158, 11)),
                (590, "09:30 UTC", "Demo Daily C", "New Interviews (Indep.)", (59, 130, 246)),
                (800, "11:05 UTC", "Official Update", "Clarified Tally", (139, 92, 246)),
            ]
            prog_x = int(110 + 690 * min(1.0, st / 2.5))
            d.line([(110, 250), (prog_x, 250)], fill=(52, 211, 153), width=5)
            for sx, ts, pub, lbl, col in stops:
                active = prog_x >= sx - 20
                d.ellipse((sx - 10, 240, sx + 10, 260), fill=col if active else (30, 41, 59))
                _rbox(d, (sx - 65, 145, sx + 95, 224), fill=(16, 26, 48), outline=col if active else (45, 58, 82), radius=10, width=2 if active else 1)
                d.text((sx - 53, 156), ts, fill=col, font=f_sm)
                d.text((sx - 53, 174), pub, fill=(241, 245, 249), font=f_b)
                d.text((sx - 53, 196), lbl, fill=(148, 163, 184), font=f_sm)
            d.text((90, 325), "Direct verbatim copying occurs within minutes; independent field reporting adds distinct sources & detail.", fill=(203, 213, 225), font=f_b)

        elif scene == 4:
            # Scene 5: Cross-Lingual Propagation (EN <-> KN)
            _rbox(d, (70, 165, 415, 365), fill=(15, 28, 52), outline=(59, 130, 246), width=2)
            d.text((90, 185), "English Report (Demo EN-01)", fill=(147, 197, 253), font=f_h)
            d.text((90, 220), "Entities: Bengaluru · Metro · 16 Stations", fill=(226, 232, 240), font=f_b)
            d.text((90, 252), "Published: 08:15 UTC", fill=(148, 163, 184), font=f_b)
            d.text((90, 290), "Preserves original English phrasing", fill=(100, 116, 139), font=f_sm)

            _rbox(d, (545, 165, 890, 365), fill=(24, 20, 52), outline=(139, 92, 246), width=2)
            d.text((565, 185), "Kannada Report (Demo KN-02)", fill=(196, 181, 253), font=f_h)
            d.text((565, 220), "Entities: Bengaluru · Metro · 16 Stations", fill=(226, 232, 240), font=f_b)
            d.text((565, 252), "Published: 09:05 UTC", fill=(148, 163, 184), font=f_b)
            d.text((565, 290), "Preserves original Kannada wording", fill=(100, 116, 139), font=f_sm)

            d.line([(415, 265), (545, 265)], fill=(139, 92, 246), width=3)
            px = int(415 + 130 * pulse)
            d.ellipse((px - 6, 259, px + 6, 271), fill=(255, 255, 255))
            _rbox(d, (375, 380, 585, 412), fill=(22, 34, 58), outline=(139, 92, 246), radius=8, width=1)
            d.text((390, 390), "Linked without assuming translation", fill=(196, 181, 253), font=f_sm)

        elif scene == 5:
            # Scene 6: 4 Syndicated Reprints -> 1 Independent Reporting Path
            for k in range(4):
                yy = 138 + k * 66
                _rbox(d, (75, yy, 365, yy + 50), fill=(36, 26, 16), outline=(245, 158, 11), radius=10, width=2)
                d.text((92, yy + 15), f"Demo Reprint #{k+1} (Same Wire Feed)", fill=(252, 211, 77), font=f_b)
                d.line([(365, yy + 25), (540, 268)], fill=(245, 158, 11), width=2)
            _rbox(d, (540, 200, 885, 336), fill=(14, 34, 42), outline=(16, 185, 129), radius=14, width=2)
            d.text((564, 222), "Union-Find Path Clustering", fill=(110, 231, 183), font=f_h)
            d.text((564, 256), "4 Reprints  ->  1 Reporting Path", fill=(241, 245, 249), font=f_h)
            d.text((564, 290), "Prevents echo-chamber inflation", fill=(148, 163, 184), font=f_b)

        elif scene == 6:
            # Scene 7: Reading Results & Uncertainty Labels
            badges = [
                ("CONFIRMED_ORIGINAL_SOURCE", "Backed by explicit primary document or release", (16, 185, 129), 145),
                ("EARLIEST_DISCOVERED_REPORT", "Oldest record in DB; earlier offline origin possible", (59, 130, 246), 215),
                ("SYNDICATED / SAME_PARENT_ORG", "Collapsed into existing reporting path (not double-counted)", (245, 158, 11), 285),
                ("ORIGIN_NOT_ESTABLISHED", "Honest abstention when timestamps/lineage are inconclusive", (248, 113, 113), 355),
            ]
            for b_lbl, b_desc, col, by in badges:
                _rbox(d, (70, by, 890, by + 54), fill=(16, 24, 44), outline=col, radius=10, width=2)
                d.ellipse((90, by + 20, 104, by + 34), fill=col)
                d.text((118, by + 17), b_lbl, fill=col, font=f_sm)
                d.text((385, by + 17), b_desc, fill=(226, 232, 240), font=f_b)

        else:
            # Scene 8: Final Understanding
            _rbox(d, (80, 155, 880, 385), fill=(16, 26, 48), outline=(139, 92, 246), radius=16, width=2)
            d.text((115, 185), "Information DNA Empowers Transparent Investigation", fill=(241, 245, 249), font=f_title)
            d.text((115, 235), "• See where a story first surfaced inside the TruthLens database", fill=(203, 213, 225), font=f_sub)
            d.text((115, 268), "• Separate independent journalism from wire syndication & reprints", fill=(203, 213, 225), font=f_sub)
            _rbox(d, (115, 310, 845, 362), fill=(46, 22, 26), outline=(248, 113, 113), radius=10, width=2)
            d.text((135, 327), "CRITICAL PRINCIPLE: Provenance & origin tracing are NOT proof of factual accuracy.", fill=(252, 165, 165), font=f_h)

        # Bottom progress bar + scene subtitle
        _rbox(d, (32, 444, 928, 522), fill=(10, 17, 32), outline=(30, 45, 70), radius=10, width=1)
        prog_w = int((928 - 56) * (t / float(secs)))
        d.rounded_rectangle((44, 456, 44 + max(18, prog_w), 463), radius=4, fill=(139, 92, 246))
        d.text((44, 474), scenes[scene][2], fill=(226, 232, 240), font=f_b)
        d.text((44, 496), "TruthLens 2.8 · Understanding Information DNA (8 Scenes · Demonstration Data · WebVTT Captions)", fill=(100, 116, 139), font=f_sm)
        frames.append(img)

    mp4 = MEDIA_DIR / "understanding-information-dna.mp4"
    poster = MEDIA_DIR / "understanding-information-dna-poster.png"
    vtt = MEDIA_DIR / "understanding-information-dna-captions.vtt"
    _encode_mp4(frames, mp4, fps=fps)
    frames[int(fps * 7.5)].save(poster, format="PNG")
    vtt_lines = ["WEBVTT\n"]
    for idx, (sc_tag, sc_title, sc_desc) in enumerate(scenes):
        s0, s1 = idx * 3, (idx + 1) * 3
        vtt_lines.append(f"00:{s0:02d}.000 --> 00:{s1:02d}.000\n{sc_title}: {sc_desc}\n")
    vtt.write_text("\n".join(vtt_lines), encoding="utf-8")

    # Sync legacy information-dna-explainer filenames so InformationDnaPage also gets the upgraded 8-scene video
    shutil.copyfile(mp4, MEDIA_DIR / "information-dna-explainer.mp4")
    shutil.copyfile(poster, MEDIA_DIR / "information-dna-poster.png")
    shutil.copyfile(vtt, MEDIA_DIR / "information-dna-captions.vtt")
    print(f"Generated {mp4.name} ({mp4.stat().st_size} bytes, {secs}s, {w}x{h})")


if __name__ == "__main__":
    build_platform_overview_video()
    build_information_dna_8scene_video()
