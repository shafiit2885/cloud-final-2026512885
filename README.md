# SenseCloud S01: Tomato greenhouse
Name: Shafi Abdur Raj, ID: 2026512885. Customer: a farm co-op in Gimhae.

## Architecture
```mermaid
flowchart LR
W[Wokwi ESP32-S3 + DHT22] -->|MQTT| H[IoT Hub]
H -->|route| B[Blob Storage]
H -->|events endpoint| P[processTelemetry]
P --> C[(Cosmos DB)]
P --> S[SignalR] --> D[Dashboard]
C --> A[getReadings / getHistory] --> D
N[negotiate] --> D
H --> E[Event Grid] --> L[Logic App] --> M[Email]
H --> Z[Azure Monitor alert] --> M
```
## Resources (tags on all: course=cloud-final, scenario=S01)
| Name | Type | Tier/plan | Region | Tags |
|---|---|---|---|---|
| TODO | | | | |

## VPD and status
svp = 0.6108 × exp(17.27T / (T + 237.3)); vpd = svp × (1 − RH/100), rounded to 2 decimals.
Below 0.4 TOO HUMID; 0.4 to <1.2 OPTIMAL; 1.2 to <1.6 DRY; 1.6+ STRESS.

| T | RH | vpd | status |
|---|---|---|---|
| 24 | 75 | 0.75 | OPTIMAL |
| 30 | 45 | 2.33 | STRESS |

## Extension: C3 history API and chart
`getHistory?from=&to=` (UTC ISO times) runs a time-range Cosmos DB query (newest 1000 readings at most). The dashboard converts the picked local times to UTC and draws a VPD line chart.
Why: growers need to see how long the greenhouse stayed outside the optimal band, not only the current value.

## App settings (values stay in Azure)
IoTHubEvents, IOTHUB_EVENTHUB_NAME, IOTHUB_CONSUMER_GROUP, CosmosConnection, COSMOS_DB, COSMOS_CONTAINER, AzureSignalRConnectionString

## Problems and solutions
TODO: three problems you actually met.

## Demo video
TODO

workwi link: https://wokwi.com/projects/483415853936483329
clude link: cloud-final-2026512885-production-73808038.up.railway.app
