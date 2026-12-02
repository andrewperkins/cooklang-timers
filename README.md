# Cooklang Timers

A Home Assistant integration that provides a `timer_list` entity for the
[Cooklang recipe app](https://github.com/andrewperkins), and plays a sound and a
spoken timer name on the media player you choose.

Requires Home Assistant **2026.12** or newer.

## Install with HACS

1. Open **HACS → three-dot menu → Custom repositories**.
2. Repository: `https://github.com/andrewperkins/cooklang-timers`
   Category: **Integration** → **Add**.
3. Search for **Cooklang Timers** in HACS and choose **Download**.
4. Restart Home Assistant.

## Set it up

1. **Settings → Devices & services → Add integration → Cooklang Timers**.
2. Choose a name, the media player, the `tts.*` entity, an optional sound URL
   and how long to wait after the sound before speaking.
3. The integration creates `timer_list.<name>` (for example
   `timer_list.cooklang`). Change the audio settings later with **Configure**.

## Connect the Cooklang app

```env
HA_URL=http://homeassistant.local:8123
HA_TOKEN=<long-lived token>
HA_MEDIA_PLAYER=media_player.kitchen
HA_TIMER_LIST_ENTITY=timer_list.cooklang
```

Leave `HA_SOUND_URL` and `HA_TTS_ENTITY` unset in the app so the integration is
the only thing that speaks. The app starts, pauses, lists and removes timers
through the list entity.

## Notes

- Timers live in Home Assistant memory; a restart clears active timers.
- Finished and cancelled timers stay in the list as archived items until the
  app removes them.
