# Cooklang Timers (Home Assistant custom integration)

Provides a `timer_list` entity for the Cooklang app, and handles the finish
sound + spoken timer name on a media player. This removes the need for a voice
satellite to own the timer list.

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
4. Pick a name, the media player, the `tts.*` entity and, optionally, a sound
   URL and the seconds to wait after the sound before speaking.

The integration creates `timer_list.<name>` (for example
`timer_list.cooklang`). Timers started by the Cooklang app or by any
automation land in that list, and appear on the timer list card/dialog.

## Connect the Cooklang app

```env
HA_URL=http://homeassistant.local:8123
HA_TOKEN=<long-lived token>
HA_MEDIA_PLAYER=media_player.kitchen
HA_TIMER_LIST_ENTITY=timer_list.cooklang
```

Do **not** set `HA_SOUND_URL` or `HA_TTS_ENTITY` in the app when the
integration handles the announcements — otherwise both would speak. The app
still starts, pauses, lists and removes timers through the list entity.

## Notes

- Timers live in memory: a Home Assistant restart clears active timers.
- Finished and cancelled timers stay in the list as archived items; the app
  removes them after announcing.
- Change the audio settings any time via **Configure** on the integration.
