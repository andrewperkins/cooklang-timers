# Cooklang Timers

A Home Assistant integration that links to your
[Cooklang recipe app](https://github.com/andrewperkins/cooklang-server) by URL:

- Timers started in cook mode appear in Home Assistant as a native
  `timer_list` entity, even though the app owns them.
- Home Assistant's own timer lists (voice satellites, automations) appear in
  the app's **Timers** page, read-only.
- When a cook timer finishes, Home Assistant plays a sound and speaks the
  timer's name on the media player you choose.

No Home Assistant URL or token goes in the app's environment: the integration
holds the connection, and the app is the source of truth for cook timers.

Requires Home Assistant **2026.12** or newer.

## Install

1. **HACS → three-dot menu → Custom repositories**
   - Repository: `https://github.com/andrewperkins/cooklang-timers`
   - Category: **Integration** → **Add**
2. Search for **Cooklang Timers** in HACS and choose **Download**.
3. Restart Home Assistant.
4. **Settings → Devices & services → Add integration → Cooklang Timers**.
5. Enter the Cooklang base URL (for example `http://cooklang.local:3000`).
   If the app sets `TIMER_API_TOKEN`, enter the same value.
6. Pick the media player, the optional `tts.*` entity, an optional sound URL
   and how long to wait after the sound before speaking.

Setup lives entirely in Home Assistant; **Configure** on the integration edits
the URL, token and audio settings. The entity is `timer_list.cooklang`.

## App side

Nothing to configure. Optional: set `TIMER_API_TOKEN` in the app to require a
bearer token on its `/api/timers` endpoints (use the same value here).

The app keeps recipe and step context, so each timer's **Back to step** button
still opens the exact cooking step.
