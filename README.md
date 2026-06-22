# derin-ads-hook-generator

> A [Claude Code](https://claude.com/claude-code) skill that turns a single ad video into ready-to-publish paid-ad copy.

---

## 🇬🇧 English

**Auto-generate scroll-stopping ad hooks, primary texts and descriptions from a video link.** First it scans your company website to learn the brand (audience, tone, offer), then watches any pasted Instagram / TikTok / YouTube video (`yt-dlp` + `ffmpeg` + transcript) and writes Meta-ready ad copy — **1 or 5 variations, your choice, remembered per project.**

### What it does
1. **Learns your brand once.** On first run it asks for your website URL, scans it, and saves a brand profile (audience, services, value props, tone, offer, CTA, pain points) to `.derin-ads/brand-profile.json`.
2. **Watches the video.** Downloads it, extracts frames, and pulls the transcript — from native captions, on-screen burned-in captions, or (optionally) Whisper.
3. **Writes the ad copy.** For every video it produces a **headline (hook)**, **primary text**, and **description**, grounded in both the video's real content and your brand. You pick **1** champion of each or **5** variations; the choice is remembered.

### Requirements
- [Claude Code](https://claude.com/claude-code)
- Python 3.9+
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) and [`ffmpeg`](https://ffmpeg.org/) (the bundled `scripts/setup.py` installs them via Homebrew on macOS, or prints manual steps)
- *Optional:* a [Groq](https://console.groq.com/keys) or [OpenAI](https://platform.openai.com/api-keys) Whisper key for audio transcription (only needed for videos that have **no** captions)

### Install
```bash
git clone https://github.com/enisakarsu/derin-ads-hook-generator.git \
  ~/.claude/skills/derin-ads-hook-generator
```
Restart Claude Code (or your IDE) so the skill is picked up.

### Usage
1. Paste a video link, or invoke the skill by name.
2. On first use, give it your **website URL** → it builds the brand profile and asks **1 or 5** variations.
3. From then on, just paste a video link — it auto-runs and prints the copy. Say *"update brand"* to rescan the site, or *"change count"* to switch 1/5.

### Notes & privacy
- Some Instagram posts hit a login wall. If a URL fails, download the video and pass the **local file path** instead.
- Only the extracted **audio** is sent to a Whisper API, and only when no captions exist. Nothing else leaves your machine.
- Per-project state lives in `.derin-ads/` (git-ignored).

---

## 🇹🇷 Türkçe

**Bir video linkinden scroll-durduran reklam başlıkları, ana metinleri ve açıklamaları otomatik üretir.** Önce firmanın web sitesini tarayarak markayı öğrenir (hedef kitle, ton, teklif), ardından yapıştırılan herhangi bir Instagram / TikTok / YouTube videosunu izler (`yt-dlp` + `ffmpeg` + transkript) ve Meta'ya hazır reklam metinleri yazar — **her video için 1 veya 5 varyasyon, senin seçimin, proje bazında hatırlanır.**

### Ne yapar?
1. **Markanı bir kez öğrenir.** İlk çalıştırmada web sitesi adresini ister, tarar ve bir marka profili (hedef kitle, hizmetler, değer önerileri, ton, teklif, CTA, acı noktaları) çıkarıp `.derin-ads/brand-profile.json`'a kaydeder.
2. **Videoyu izler.** İndirir, kareleri çıkarır ve transkripti alır — native altyazı, ekrana gömülü altyazı veya (opsiyonel) Whisper ile.
3. **Reklam metnini yazar.** Her video için **başlık (hook)**, **ana metin** ve **açıklama** üretir; hem videonun gerçek içeriğine hem de markana dayanır. **1** şampiyon mu yoksa **5** varyasyon mu istediğini seçersin; tercih hatırlanır.

### Gereksinimler
- [Claude Code](https://claude.com/claude-code)
- Python 3.9+
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) ve [`ffmpeg`](https://ffmpeg.org/) (paketteki `scripts/setup.py` macOS'ta Homebrew ile kurar ya da manuel adımları yazdırır)
- *Opsiyonel:* ses transkripti için [Groq](https://console.groq.com/keys) veya [OpenAI](https://platform.openai.com/api-keys) Whisper anahtarı (yalnızca **altyazısız** videolarda gerekir)

### Kurulum
```bash
git clone https://github.com/enisakarsu/derin-ads-hook-generator.git \
  ~/.claude/skills/derin-ads-hook-generator
```
Skill'in tanınması için Claude Code'u (ya da IDE'ni) yeniden başlat.

### Kullanım
1. Bir video linki yapıştır ya da skill'i adıyla çağır.
2. İlk kullanımda **web sitesi adresini** ver → marka profilini oluşturur ve **1 mi 5 mi** varyasyon diye sorar.
3. Sonrasında sadece video linki yapıştır — otomatik çalışıp metinleri basar. Siteyi yeniden taratmak için *"markayı güncelle"*, 1/5 değiştirmek için *"adet değiştir"* de.

### Notlar & gizlilik
- Bazı Instagram gönderileri giriş duvarı çıkarır. URL çalışmazsa videoyu indirip **yerel dosya yolunu** ver.
- Whisper API'ye yalnızca çıkarılan **ses** gönderilir, o da sadece altyazı yoksa. Başka hiçbir şey cihazından çıkmaz.
- Proje bazlı durum `.derin-ads/` altında tutulur (git tarafından yok sayılır).

---

## License
[MIT](LICENSE) © 2026 Enis Akarsu
