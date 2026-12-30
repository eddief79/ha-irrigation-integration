# HA Irrigation Integration

Development project for a Home Assistant custom irrigation integration.

## Setup

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

## Test

```powershell
.venv\Scripts\python.exe -m pytest
```

## Test in Home Assistant

1. Install and configure the MQTT integration in Home Assistant.
2. Start Zigbee2MQTT and confirm the irrigation controller publishes JSON state
   to `zigbee2mqtt/<friendly_name>` and accepts commands on
   `zigbee2mqtt/<friendly_name>/set`.
3. Copy the `custom_components/ha_irrigation_integration` directory to the
   Home Assistant configuration directory under
   `custom_components/ha_irrigation_integration`.
4. Restart Home Assistant.
5. Open **Settings > Devices & services > Add integration**, search for
   **HA Irrigation Integration**, and enter the controller's Zigbee2MQTT base
   topic, for example `zigbee2mqtt/IrrigationESP32`.
6. Repeat step 5 for every irrigation controller using a different base topic.
7. Check **Settings > Devices & services > Devices** for the controller device,
   five sensors, and six zone switches.

For development, you can avoid manually copying files each time by mounting
this repository's `custom_components` directory into a Home Assistant
development or container configuration directory.

Example service call from **Developer tools > Services**:

```yaml
service: ha_irrigation_integration.start_watering
target:
  device_id: <controller-device-id>
data:
  zone: 1
  target_type: time
  target_value: 300
```

Select the controller in the target picker when running the service. With
multiple configured controllers, omitting the target is rejected when more
than one controller is available.

Use **Settings > System > Logs** to inspect integration errors. Enable debug
logging for the integration by adding this to `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.ha_irrigation_integration: debug
```

The integration's MQTT state subscription expects the controller state topic
to contain JSON. If state or switches do not appear, confirm the exact
Zigbee2MQTT friendly name and publish a test state update to
`zigbee2mqtt/<friendly_name>`.
