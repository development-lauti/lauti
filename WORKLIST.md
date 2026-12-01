# Worklist: website restructure (main flow + user journeys, new features, legal update)

Resumable across sessions: say "continue WORKLIST.md" and pick the first unchecked box.
Tick a box and commit after each finished step. Push only where marked. Not deployed (outside `site/`).

## Goal
- Front page per language explains the **main flow** (scan a card → add audio → start Kids Mode) and links to 4 journey subpages.
- Journey subpages in en/de/es/fr (English slugs everywhere):
  - `little-kids.html` — screen-free Kids Mode: controls "NFC cards" / "Audio buttons", max volume, shuffle/repeat, 4-button lock (default: tap left to right; own code under Menu → Settings → Kids Mode Password), Kiosk Mode, bedtime sets, History + Top 5.
  - `older-kids.html` — "Card list" controls: always-dark minimal player, tap a card row (same as tapping the tag), player bar, record button for Recorder cards; works on phones without NFC (imported/coupled sets). Chosen in the set's Kids Mode panel (Controls / Volume) above the card list.
  - `several-phones.html` — "Couple this Set" (⋮) → one-time QR code; other phone: "Join another phone's Set" → scan or paste; host approves ("Allow this phone to join?"); both on the same Wi-Fi, Lauti open on both; same physical cards needed; pull down / tap title icon to fetch changes; conflict → overwrite or uncouple; "Uncouple". Music-server songs come from each phone's own server. Alternative: "Share this Set" as `.lauti` file / "Import Set".
  - `own-audio.html` — local files (embedded covers shown), podcasts/RSS (latest or random episode), music server (Subsonic: Navidrome, Airsonic, Gonic…; "Keep songs on device"), Recorder (voice messages recorded in Kids Mode).
- `tour.html` → meta-refresh to `./#how-it-works`.
- Every page: verification meta, own description, hreflang block, nav Overview · Privacy · Terms + lang switcher, footer (email + Ko-fi). Journey pages end with "Other guides".
- `sitemap.xml` + `robots.txt`.
- Privacy + terms updated in all 4 languages (German is binding → user reviews German before push).

## Facts checked against the app (2026-11-27, app 1.0.0+59)
- Manifest permissions: NFC, MODIFY_AUDIO_SETTINGS, READ_MEDIA_AUDIO, READ_EXTERNAL_STORAGE, INTERNET, RECORD_AUDIO, WAKE_LOCK, FOREGROUND_SERVICE(_MEDIA_PLAYBACK), **CAMERA** (QR scan, flutter_zxing, on device), **ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE, CHANGE_WIFI_MULTICAST_STATE** (coupling/mDNS). Features nfc, camera, wifi optional. Play build adds BILLING.
- Coupling: HTTP server on the local network only while Lauti is open and a set is coupled/joining; mDNS `_lauti._tcp` with device id (public key); everything sealed with the group key (AES-256-CTR + HMAC-SHA256); invite code one-time, approval needed; no internet relay, no provider server; device keypair in shared_preferences; received audio stored in app storage.
- Donations: Play build = Google Play in-app (€1/2/5/10); F-Droid build = opens https://ko-fi.com/development_lauti in the browser.
- Source: GPL-3.0-or-later, https://github.com/development-lauti/code. F-Droid submission pending (MR !59401) → say "coming to F-Droid" only if not yet live at publish time.
- UI labels: see `../lauti/lib/l10n/app_{en,de,es,fr}.arb` (kidsModeControls*, textCoupleSet, textJoinCoupledSet, textShareSet, textImportSet, titleKioskMode, textMusicServer*, textRecordAudio).
- The current site's tour says "Extras → Password": outdated.

## Screenshots (Linux)
- Scratch clone of `../lauti` in the session scratchpad; in the clone only: `linux/runner/my_application.cc` default size → ~412×892. Never run the app in `../lauti` for this (separate DB).
- Back up `shared_preferences.json` (com.example.lauti; maybe in a snap sandbox) before, restore after. Check where Linux stores app documents/audio and clean up.
- Demo content: original covers drawn with ImageMagick (no real shows/logos), generated tones via ffmpeg with titles, one with embedded cover. Generator in `tools/` (this repo, not deployed).
- Capture: Flutter integration test in the scratch clone (`integration_test/site_shots_test.dart`) drives the real app on Linux by widget text, imports the demo sets with `LautiImporter.importSet`, sets `DebugLocale.locale`, and renders shots from a `RepaintBoundary` around `LautiApp` (sheets/dialogs included). Fake `PathProviderPlatform` + `SharedPreferences.setMockInitialValues` keep `~/Documents` and real prefs untouched.
- (Old pipeline) **Shots are always portrait, phone aspect:** `tester.view.physicalSize = 1080×2340`, `devicePixelRatio = 2.625` (logical 411×891, 19.5:9); the runner window in the clone is also set to 411×891. The test asserts every PNG is 1080×2340 (fails otherwise). For the site they're downscaled to 540×1170 PNG/WebP ≤ ~120 KB into `site/assets/shots/{en,de}/`.

## Steps
- [x] 0. Write this worklist; check facts against the app.
- [x] 1. Demo content generator in `tools/` + scratch clone + window size + prefs backup; import demo sets ("Bedtime", "Car trips", "Big kids").
- [x] 2. Capture screenshots, English UI: empty set, playlist editor, Kids Mode NFC screen, Kids Mode panel (3 options), card-list Kids Mode (idle + playing), audio-buttons Kids Mode, couple sheet with QR, join/scan screen, coupled set icon / sync snackbar, podcast + music-server sheets, recorder in card list.
- [x] 2b. Same shots with German UI (+ es, fr UI with English demo content) (debug language picker in Extras). Restore prefs. Note failed shots here.
- [x] 3. CSS (`.journeys` grid, `.shot` figure) + English index (main flow, `#how-it-works`) + 4 journey pages + tour redirect.
- [x] 4. English privacy + terms drafts (coupling section, camera, Wi-Fi permissions, Ko-fi/F-Droid, GPL source, last-updated date).
- [x] 5. German pages (index, journeys, tour redirect) + German privacy/terms → **STOP: user reviews German legal text.** (approved 2026-11-27)
- [x] 6. Spanish pages (+ legal).
- [x] 7. French pages (+ legal).
- [x] 8. sitemap.xml, per-page descriptions; link/asset checker `tools/check_site.py` (no robots.txt: only read at the domain root).
- [x] 9. Local verification (http.server, all URLs 200, no broken links, 390px + 1280px renders, light/dark) → **push only with user OK** → check Actions run (re-run if deploy-pages flakes) and live URLs → user submits sitemap in Search Console.

## Image layout (decided 2026-11-27)
- No single tall portrait shots on the pages. Each journey gets 1–2 **landscape storyboards** (2:1, 1600×800 WebP) made by `tools/compose_shots.py`: 2–3 phones side by side in a simple frame, background = blurred darkened shot. Shots keep their 19.5:9 portrait aspect inside.
- Password: only the password explanation shows the default-lock hint (`password-settings`, `kids-default-lock`); all other shots have a password preset.

## How to rebuild
- Pages: edit `content/{lang}/*.html`, then `python3 tools/build_site.py` (writes `site/{lang}/*.html` + `site/sitemap.xml`). Never edit `site/{lang}/*.html` by hand (except `tour.html` redirects).
- Shots (since 2026-12-01): taken from the app's journey recordings, so a re-record refreshes the site too. In `../lauti`: `LAUTI_VIDEO_LANG=<lang> scripts/record_journey.sh <journey>` for kids_mode, kids_controls, own_audio, several_phones (see `../lauti/docs/VIDEOS.md`). Then `python3 tools/shots_from_recordings.py <shots dir> [lang …]` (frame = mark + offset, table `SHOTS`) and `python3 tools/make_storyboards.py <shots dir> [lang …]` (table `BOARDS`). The old `site_shots_test.dart` is gone.

## Review points for the user (legal, step 5)
- Terms §3 used to forbid modifying/redistributing: conflicts with GPL-3.0-or-later. Draft now defers to the GPL.
- Terms §1/§5 and privacy §7.3: Apple App Store dropped (not released there?), Google Play + F-Droid + Ko-fi added.
- Privacy §7.3: what Ko-fi passes to creators (name, message, e-mail?) — please check.
- Privacy §6.2 (new): coupling, camera, local-network server, mDNS.

## Follow-ups (outside this pass)
- Store texts also claim per-set "playback order and repeat mode": there is no repeat mode, shuffle is per card.
- **App bug (fixed in 1.0.1+60):** `SubsonicCoverCache.storeLocalCover` raced when the same embedded cover is extracted in parallel (both write the same `.part`, the second rename fails → item gets no cover → card shows the placeholder). Happens on import and when adding several tracks of one album. Fix: dedupe in-flight stores per id (like `coverFile`'s `_inFlight`) or unique part names. Screenshot test pre-extracts sequentially as a workaround.
- Store texts in `../lauti/fastlane/metadata/android/*/full_description.txt` still say "no screen" and omit coupling/card list.
- Existing store screenshots show real podcast covers (Die Maus etc.); consider replacing with the demo shots.
