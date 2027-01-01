"""Constants for the ha_irrigation_integration integration."""

DOMAIN = "ha_irrigation_integration"
CONF_MQTT_TOPIC = "mqtt_topic"
DEFAULT_MQTT_TOPIC = "zigbee2mqtt/IrrigationESP32"
SERVICE_START_WATERING = "start_watering"
SERVICE_STOP_WATERING = "stop_watering"
EVENT_REQUEST_RESULT = "irrigation_request_result"
EVENT_WATERING_FINISHED = "irrigation_watering_finished"