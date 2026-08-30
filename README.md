# fluent-logging-stack

A DevOps logging stack demo: collect container logs with **Fluent Bit**, ship them to **Elasticsearch**, and visualize them in **Kibana** — all orchestrated with Docker Compose and Kubernetes manifests.

## Stack

| Component    | Role                                          |
|--------------|-----------------------------------------------|
| `weather-app`| Sample Flask app generating HTTP access logs   |
| Fluent Bit   | Log shipper (Kubernetes `DaemonSet`)           |
| Elasticsearch| Log storage / search                           |
| Kibana       | Visualization                                 |
| Logstash     | Optional log processing pipeline              |

## Quick start

### ELK stack (Docker Compose)

```bash
docker compose up -d
```

- Elasticsearch: http://localhost:9200
- Kibana: http://localhost:5601
- Logstash: TCP/UDP 5044, 5000; API 9600

> Note: Logstash is idle until you add a pipeline under `/docker/ELK/logstash/pipeline`.

### Weather-app (get some traffic)

```bash
docker build -t localhost:5000/weather-app:latest .
docker push localhost:5000/weather-app:latest   # via your local registry
curl http://localhost:5555/
```

## Kubernetes

Applies `weather-app` pod/service, the Fluent Bit `DaemonSet` with its `ConfigMap`, and a `logger` test pod that emits JSON logs every 2s:

```bash
kubectl apply -f pod.yml -f service.yml -f configmap.yaml -f daemonset.yaml -f logger.yaml
```

Fluent Bit tails `/var/log/containers/weather-app*.log`, parses CRI + Flask access log
formats, and writes to the `kubernetes-logs` index on `host.docker.internal:9200`.

## Layout

```
.
├── weather-app.py          # sample Flask app
├── Dockerfile              # weather-app image
├── docker-compose.yml      # ES + Kibana + Logstash
├── pod.yml / service.yml   # weather-app on k8s
├── configmap.yaml          # fluent-bit.conf + parsers.conf
├── daemonset.yaml          # fluent-bit log shipper
├── logger.yaml             # busybox test log source
└── .github/workflows/ci.yml# CI: YAML + compose + python checks
```

## CI

GitHub Actions validates every push/PR: YAML syntax of all manifests, `docker compose config`, and Python syntax of `weather-app.py`.

## Caveats

- `host.docker.internal` in the Fluent Bit output only resolves on Docker Desktop; point it to a real ES address (or a Service IP) on regular K8s nodes.
- Elasticsearch data is persisted under `/docker/ELK/elasticsearch_data`.