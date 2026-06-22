---
name: derin-ads-hook-generator
description: "Generate scroll-stopping paid-ad copy from a video link. First scans the company website to learn the brand (audience, tone, offer), then watches any pasted Instagram/TikTok/YouTube video (yt-dlp + ffmpeg + transcript) and writes Meta-ready ad copy: headline (hook) + primary text + description, 1 or 5 variations (remembered per project). Triggers on: video link for an ad, generate hook, ad caption, reklam başlığı, hook üret, reklam metni, caption üret, ad copy from video, reel hook."
argument-hint: "<video-url-or-local-path>"
allowed-tools: Bash, Read, Write, WebFetch, AskUserQuestion
homepage: https://github.com/enisakarsu/derin-ads-hook-generator
repository: https://github.com/enisakarsu/derin-ads-hook-generator
license: MIT
user-invocable: true
---

# derin-ads-hook-generator

Turn a single ad video into ready-to-publish paid-ad copy. The skill learns the
brand from its website **once**, then for every video link it produces a
**headline (hook)**, **primary text**, and **description** tuned to that brand —
either 1 champion each or 5 variations each (the user's choice, remembered).

This skill is **brand-agnostic**: it never assumes a specific company. It always
works from the brand profile it extracts from the user's website.

---

## Step 0 — Preflight (silent on success)

```bash
python3 "<SKILL_DIR>/scripts/setup.py" --check
```

Exit 0 → continue silently. Exit 2 → run `python3 "<SKILL_DIR>/scripts/setup.py"`
to install `yt-dlp`/`ffmpeg` (Homebrew on macOS, or printed manual steps). A
Whisper API key is **optional** and never blocks — most ad videos have on-screen
captions you can read from the frames.

`<SKILL_DIR>` is the directory containing this file.

---

## Step 1 — Brand profile (run once per project)

State lives in the current working directory under `.derin-ads/`.

If `.derin-ads/brand-profile.json` does **not** exist:

1. Ask the user for the **company website URL** (use AskUserQuestion or a plain
   prompt). Do not proceed to video generation without it.
2. `WebFetch` the homepage, then the most informative pages you can find/guess:
   `/hakkimizda` `/about`, `/hizmetler` `/services`, `/fiyat` `/pricing`,
   `/iletisim` `/contact`, `/blog`. 2–5 fetches is enough.
3. Extract and write `.derin-ads/brand-profile.json` with these fields (see
   `assets/brand-profile.schema.json`):
   - `brand_name`, `industry`, `language` (site's primary language, e.g. `tr`)
   - `target_audience` (who buys — be specific)
   - `services` (what they sell)
   - `value_props` (concrete differentiators / proof points)
   - `tone` (e.g. warm, authoritative, playful)
   - `offer` (lead magnet / CTA hook, e.g. "free 30-min consultation", or null)
   - `cta` (primary action + channel, e.g. "DM us", "WhatsApp", "book a call")
   - `pain_points` (the problems the audience feels)
4. Show the user a short summary and let them correct anything before saving.

If the profile already exists, **silently load it** and skip to Step 3 (unless the
user asks to "update brand" / "rescan site").

---

## Step 2 — Variant preference (ask once, remember)

If `.derin-ads/config.json` does **not** exist, use AskUserQuestion:
- **How many variations per video?** → `1` (one champion of each) or `5`.
Write `.derin-ads/config.json` → `{ "variants": 1 | 5, "lang": "<from profile>" }`.

On later runs, **read it and do not ask again**. If the user says "change count"
/ "adet değiştir", ask again and overwrite.

---

## Step 3 — Video → ad copy (auto-runs when a video link is pasted)

When the user provides a video URL (or local path):

1. Extract frames + transcript:
   ```bash
   python3 "<SKILL_DIR>/scripts/extract.py" "<link>" --max-frames 14
   ```
   (Local file? Pass the path. Login wall on the URL? Tell the user to download
   the video and pass the local path.)
2. `Read` every frame path the script prints (one message, parallel reads).
3. Reconstruct what the video says from the **on-screen burned-in captions** in
   the frames + the printed transcript. State the reconstructed message briefly.
4. Generate copy grounded in `brand-profile.json` **and** the video's actual
   content (never generic). Output language = `brand-profile.language`.

### Output format
Produce, per `config.variants` (1 → one of each; 5 → five of each):

- **HEADLINE (hook)** — scroll-stopping first line. Rotate angles across variants:
  pain-point, curiosity-gap, loss-aversion, free-offer, transformation. If the
  brand has a free `offer`, build part of the hooks on it ("free" is a strong pull).
- **PRIMARY TEXT** — hook → empathy/pain → solution/proof → CTA (from `cta`).
  Keep the hook complete within the first ~125 characters (Meta truncates there).
- **DESCRIPTION** — short brand value line + the brand's offer/CTA block +
  one audience line. If the brand uses a structured offer (e.g. a free
  consultation with bullet benefits), render those bullets.

### Quality rules (think like a senior performance marketer)
- Lead with the audience's sharpest pain or a loss-aversion frame — these convert
  faster than feature lists.
- Short and punchy. No fluff, no clichés, no invented numbers/claims.
- Tie every piece to the video's real content + the brand's real offer.
- One emoji max per line, only where it adds clarity.

When done, briefly note which angle each variant uses and offer to delete the
temp work dir printed by the script.

---

## Notes
- `.derin-ads/` is per-project state; add it to `.gitignore` (it is in this repo's).
- Whisper key (optional) is read from env or `~/.config/derin-ads/.env`. Only the
  extracted audio is uploaded, and only when no captions exist.
