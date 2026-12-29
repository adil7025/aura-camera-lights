# Aura Camera Lights

Turns your lights on when a camera sees a person, and turns them off again a little while after nobody is seen. Part of Aura.

- Works with any camera that Home Assistant shows as an on/off detection sensor: Hikvision, ONVIF cameras, Frigate, Reolink, UniFi Protect and others.
- Set up from the screen. No YAML.
- Make one zone per area (Front door, Driveway, Garden), each with its own cameras and lights.
- Only when it's dark, between two times, or always.
- Leaves lights alone if someone already switched them on by hand.
- Each zone gets a **Camera lights** switch to pause it, and a **Lights held on** sensor for dashboards.

Needs Home Assistant 2024.12 or newer.

---

## 1. Install

### Option A: copy it in by hand (works today)

1. Download `aura_camera_lights-1.0.0.zip`.
2. Open your Home Assistant `config` folder. The easiest way is the **File editor** or **Samba share** app, or `scp` over SSH.
3. Unzip the file inside `config`. You should end up with:
   ```
   config/custom_components/aura_camera_lights/manifest.json
   ```
4. Restart Home Assistant: **Settings > System > Restart**.

### Option B: HACS (once the code is on GitHub)

1. In HACS, open the menu (three dots) and choose **Custom repositories**.
2. Paste the GitHub address of the Aura Camera Lights repository and pick type **Integration**.
3. Search for **Aura Camera Lights**, tap **Download**, then restart Home Assistant.

## 2. Set up a zone

1. Go to **Settings > Devices & services > Add integration** and search for **Aura Camera Lights**.
2. Fill in the form:

| Field | What to pick |
| --- | --- |
| Zone name | A name for the area, for example `Front door` |
| Person detection sensors | The camera sensors that turn on when a **person** is seen |
| Motion sensors (optional) | Plain motion sensors, if you also want those to count |
| Lights to turn on | Lights or light switches (Tuya, Sonoff, Zigbee, anything) |
| When should it work? | Always, only when it's dark, or between two times |
| Start / end time | Only used for "Between two times". Can run past midnight |
| Keep lights on after the last detection | Seconds to wait before turning off (default 120) |
| Brightness | For dimmable lights (default 100%) |
| Person only | Ignore the motion sensors, only people count |

3. Press **Submit**. Repeat for every area.

To change a zone later: **Settings > Devices & services > Aura Camera Lights > Configure**.

## 3. Pointing it at your cameras

First add the camera to Home Assistant with its own integration. Then use the sensor it creates here.

### Hikvision

- Add the camera with Home Assistant's **Hikvision** or **ONVIF** integration.
- On the camera's own web page, open the smart event you use (for example **Intrusion Detection** or **Line Crossing**, or **Motion Detection** on AcuSense models), and set the target to **Human**. Now that event only fires for people.
- In the zone, pick that event's binary sensor under **Person detection sensors**.
- Not sure which sensor it is? Open **Settings > Devices & services > Entities**, search for the camera's name, walk in front of it, and watch which sensor turns on.

### Cameras without person detection: Frigate

- Install Frigate and the Frigate integration. Frigate finds people in the video itself.
- Frigate creates a sensor per camera called `binary_sensor.<camera>_person_occupancy`. Pick that under **Person detection sensors**.
- On a Raspberry Pi, Frigate works best with an AI accelerator such as a Coral or Hailo.

### Other brands

Reolink, UniFi Protect and many others create "person detected" sensors too. Any binary sensor that goes on and off works.

## How it behaves

1. A selected sensor turns on. If the zone is switched on and it's the right time, the lights that are off turn on.
2. While anyone is still seen, the lights stay on.
3. When every sensor has been clear for the delay you set, the lights it turned on go off. Lights someone switched on by hand stay on.

## Troubleshooting

- **Nothing happens:** check the zone's **Camera lights** switch is on, and the time setting (in "only when it's dark" mode nothing happens in daytime). Then check the camera's sensor really turns on: see step 3.
- **Lights go off too soon:** raise "Keep lights on after the last detection".
- **Wind or headlights set it off:** turn on **Person only**, or set the camera's event target to Human.
- To see what it's doing, add this to `configuration.yaml` and restart:
  ```yaml
  logger:
    logs:
      custom_components.aura_camera_lights: debug
  ```

## For developers

```
pip install pytest-homeassistant-custom-component
pytest
```
