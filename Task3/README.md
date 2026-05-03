# Task 3.1 — Трейсинг с OpenTelemetry и Jaeger

## Требования

- Docker
- Kubernetes (minikube или kind)
- kubectl

## Запуск

### 1. Запустить кластер (minikube)

```bash
minikube start
```

### 2. Загрузить образы в minikube

```bash
# Собрать образы
docker build -t service-a:latest ./service-a
docker build -t service-b:latest ./service-b

# Загрузить в minikube (для imagePullPolicy: Never)
minikube image load service-a:latest
minikube image load service-b:latest
```

### 3. Задеплоить все компоненты

```bash
kubectl apply -f k8s/jaeger.yaml
kubectl apply -f k8s/service-b.yaml
kubectl apply -f k8s/service-a.yaml
```

### 4. Дождаться готовности подов

```bash
kubectl wait --for=condition=ready pod -l app=jaeger --timeout=60s
kubectl wait --for=condition=ready pod -l app=service-a --timeout=60s
kubectl wait --for=condition=ready pod -l app=service-b --timeout=60s
```

### 5. Сделать вызов service-a (который вызовет service-b)

```bash
kubectl exec -it $(kubectl get pods -l app=service-a -o jsonpath='{.items[0].metadata.name}') \
  -- wget -qO- http://service-a:8080
```

### 6. Открыть Jaeger UI

```bash
kubectl port-forward svc/simplest-query 16686:16686
```

Открыть в браузере: http://localhost:16686

В поле **Service** выбрать `service-a` → нажать **Find Traces**.

Трейс будет содержать два span-а:
- `GET /` в service-a
- `service-a.calculate-price`
- `GET /` в service-b (дочерний)
- `service-b.create-order`

## Архитектура

```
Запрос → service-a → service-b
              ↓           ↓
          OTel SDK    OTel SDK
              ↓           ↓
              └─────┬──────┘
                    ↓
              Jaeger (OTLP)
```

## Скриншот

Скриншот трейса в Jaeger UI находится в файле `jaeger-trace-screenshot.png`.
