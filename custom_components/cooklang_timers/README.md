# Cooklang Timers (Home Assistant custom integration)

Mirrors the timers owned by the Cooklang app into a native `timer_list` entity,
and shows Home Assistant's own `timer_list` timers inside the app, read-only.
Adding the integration and entering the Cooklang URL is the whole setup.

Requires Home Assistant **2026.12** or newer (the `timer_list` building block).

## Install

1. Copy this folder to your Home Assistant config:

   ```
   config/custom_components/cooklang_timers/
   ```

   (Or add this repository to HACS as a custom repository of type
   *Integration* and install **Cooklang Timers**.)

2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Cooklang Timers**.
4. Enter the Cooklang base URL (for example `http://cooklang.local:3000`). If
   the app sets `TIMER_API_TOKEN`, enter the same value as the token.
5. Pick the media player, the optional `tts.*` entity, an optional sound URL and
   the seconds to wait after the sound before speaking.

The integration creates `timer_list.cooklang`. Timers started in the Cooklang
app appear there and can be paused, resumed, extended or removed from either
side.

## What it does

- Keeps a snapshot of the app's local timers from `GET /api/timers/stream`,
  falling back to polling `GET /api/timers` every 3 seconds while the stream is
  down. Reconnects with backoff.
- Forwards `timer_list` actions to the app: create, pause, unpause, add time,
  finish, cancel and remove.
- On a finished timer, plays the sound on the media player, speaks
  “Timer <name> is finished”, then removes that timer from the app (once per
  timer id).
- Pushes every other `timer_list.*` entity (voice satellites and other timer
  lists) to the app so they show up there read-only with their source entity.
- Shows the entity as unavailable while the app is offline; no crashes and no
  repeated announcements.

The app is the source of truth for cook timers. Home Assistant is the source of
truth for its own `timer_list` timers.

## Notes

- Change the URL, token, media player, TTS entity, sound or wait any time via
  **Configure** on the integration. Saving reloads it.
- The app needs no Home Assistant URL or token; only the integration connects
  to the app.
- `timer_list` is a building block in Home Assistant: it cannot be added
  directly, which is why this integration provides one.
