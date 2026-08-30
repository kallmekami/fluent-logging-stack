# fluent-logging-stack

A logging pipeline I put together to get comfortable with the ELK stack plus Fluent Bit. The idea is simple: you run an app, its logs pile up somewhere, and you want them all in one searchable place where you can actually watch what's going on. This repo is that whole setup in one place — the app, the shipper, the storage, and the dashboards.

## How it works

Everything flows in one direction:

```
weather-app (Python/Flask)  ──►  container log file
                    ──►  Fluent Bit (tail, parse, ship)
                    ──►  Elasticsearch (kubernetes-logs index)
                    ──►  Kibana (search + visualize)
```

The `weather-app` is a tiny Flask app that serves the current weather for Rasht
(from wttr.in). Nobody really cares about the weather itself — the point is it
produces HTTP access logs, and those are what we collect, parse, and store.

## The files

| File | What it does |
|---|---|
| `weather-app.py` | The Flask app. Root route hits `wttr.in` and returns the weather. |
| `Dockerfile` | Image for the app: `python:3.14-slim` + Flask/requests, runs on port 5555. |
| `docker-compose.yml` | Elasticsearch, Kibana and Logstash as one stack, on a shared `elk` network. |
| `pod.yml` / `service.yml` | How the app runs in Kubernetes — pod plus a `ClusterIP` service on 5555. |
| `configmap.yaml` | Fluent Bit's whole configuration: the `fluent-bit.conf` plus `parsers.conf`. |
| `daemonset.yaml` | Fluent Bit as a `DaemonSet` so every node ships its own logs. |
| `logger.yaml` | A busybox pod that just prints JSON lines every 2 seconds — handy test traffic. |
| `.github/workflows/ci.yml` | CI that checks the YAML files, the compose file, and the Python. |

## Running the ELK stack

```bash
docker compose up -d
```

That brings up:

- Elasticsearch → http://localhost:9200
- Kibana → http://localhost:5601
- Logstash → ports 5044, 5000 (tcp/udp), plus its API on 9600

Elasticsearch runs single-node with security disabled — fine for local testing,
don't do that in production.

## Getting the app running

Build it and push to your local registry (the pod manifest expects
`localhost:5000/weather-app:latest`):

```bash
docker build -t localhost:5000/weather-app:latest .
docker push localhost:5000/weather-app:latest
curl http://localhost:5555/     # you should see something like "Rasht: ⛅ +29°C"
```

To try it without Kubernetes you can just run the container:

```bash
docker build -t weather-app .
docker run -d -p 5555:5555 weather-app
```

## Deploying on Kubernetes

```bash
kubectl apply -f pod.yml -f service.yml -f configmap.yaml -f daemonset.yaml -f logger.yaml
```

Then hit `http://<node-ip>:5555` (the pod uses `hostPort: 5555`) a few times so
there's some log traffic. The `logger` pod spams JSON every couple of seconds on
its own, so you don't even have to do anything for that.

### How Fluent Bit is configured

It tails `/var/log/containers/weather-app*.log` (where kubelet drops container
logs), parses the CRI format first to strip the container prefix, then runs the
`flask_access` parser over the payload so you get fields like `method`, `path`
and `status` instead of one big blob. Everything matched against `kube.*` goes
to Elasticsearch under the `kubernetes-logs` index.

## Checking that it actually works

```bash
curl 'http://localhost:9200/_cat/indices?v'          # look for kubernetes-logs
curl 'http://localhost:9200/kubernetes-logs/_count'  # doc count should grow
```

Then open Kibana, create a data view for `kubernetes-logs`, and browse the
Discover tab. You should see your Flask access logs with the parsed fields.

## CI

Every push/PR runs a small pipeline: it checks that all YAML files parse, that
`docker compose config` is happy, and that `weather-app.py` at least compiles.
Nothing gets auto-deployed — it's just a sanity gate.

## Gotchas I hit while building this

- **`host.docker.internal` only works on Docker Desktop.** Fluent Bit's output
  target only resolves on Mac/Windows Docker. On a normal Linux node you'll want
  to point it at a real Elasticsearch address or a Service IP instead.
- **Port 5000 fights with a local registry.** If you run your own registry on
  `localhost:5000`, Logstash can't bind its own 5000 — one of them has to move.
- **Logstash starts idle.** The bundle has an empty pipeline directory, so it
  boots but does nothing until you drop a pipeline config in
  `/docker/ELK/logstash/pipeline`.
- **Reusing old Elasticsearch data.** If the data volume has leftovers from an
  older setup, you'll see a `red` cluster health from one unassigned shard. On a
  fresh clone with an empty volume you start green.
- **`venv/` in the repo is a trap.** A virtualenv was sitting in this directory
  when I started — it's gitignored now, don't commit those.

## License

MIT-ish, use it however you like. Built for learning, nothing here pretends to be production-hardened.