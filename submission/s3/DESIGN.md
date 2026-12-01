# S3 – GPU Platform Design
## Parcel Image Classification Platform

## 1. Application and Workload

The proposed application is a Parcel Image Classification platform that uses a ResNet-18 model to classify parcel images for a logistics business.

The system receives parcel images through an API, places inference tasks into a queue, and processes them using GPU-enabled inference workers.

The design workload assumptions are:

| Metric | Value |
|---|---:|
| Peak request rate | 2 requests/s |
| Peak-to-average ratio | 2 |
| Target p95 latency (SLO) | 5,000 ms |
| API replicas at peak | 1 |
| GPU inference worker replicas at peak | 1 |

The peak load of 2 requests per second represents a small enterprise demonstration workload. The 5-second p95 latency is the target service-level objective, not a measured production result.

## 2. Bottleneck Analysis

The main computational bottleneck is expected to be model inference and GPU resource availability.

The S1 experiments showed that the measured inference throughput varied depending on the pipeline configuration. The best measured configuration achieved approximately 1,568.88 images per second.

The S2 autoscaling simulation also provided evidence about scaling signals:

| Policy | p95 queue wait |
|---|---:|
| CPU-based policy | 186 seconds |
| Queue-based policy | 5 seconds |

The simulation indicates that CPU utilization alone may not reflect the amount of pending work. A queue-depth signal is more directly related to the actual workload waiting for inference.

Therefore, the proposed design uses queue depth as the GPU worker scaling signal.

These results come from the lab experiments and simulator. They should not be interpreted as production load-test results.

## 3. Capacity Planning and Sizing

The design uses one API replica and one GPU inference worker at peak load.

### API tier

The API tier is CPU-bound.

- Minimum replicas: 1
- Peak replicas: 1
- Per-replica design capacity: 10 requests/s
- Target utilization: 70%
- CPU request: 250m
- CPU limit: 1 core

The API capacity is sufficient for the assumed peak load of 2 requests per second.

### GPU inference tier

The inference worker uses one NVIDIA GPU with dedicated allocation.

The sizing calculation uses the measured S1 throughput:

- Measured GPU throughput: 1,568.88 images/s
- Target utilization: 70%
- Estimated design capacity: 313.78 requests/s

The inference worker is configured with:

- Minimum replicas: 1
- Peak replicas: 1
- One NVIDIA GPU per replica
- CPU request: 1 core
- CPU limit: 2 cores
- Memory request: 2 GiB
- Memory limit: 4 GiB

The design capacity is an estimate based on the S1 benchmark and utilization assumptions. It is not a guarantee of sustained production throughput.

## 4. Architecture

The proposed request flow is:

```text
                 +----------------------+
                 |        Client        |
                 |    Parcel Image      |
                 +----------+-----------+
                            |
                            v
                 +----------------------+
                 |     API Deployment   |
                 |      CPU-bound       |
                 |      1 replica       |
                 +----------+-----------+
                            |
                            v
                 +----------------------+
                 |         Queue        |
                 |   Pending inference  |
                 |        tasks         |
                 +----------+-----------+
                            |
                            v
                 +----------------------+
                 |  GPU Inference Worker|
                 |      ResNet-18       |
                 |    1 NVIDIA GPU      |
                 +----------+-----------+
                            |
                            v
                 +----------------------+
                 | Classification Result|
                 +----------------------+
```

The API accepts incoming requests and forwards inference tasks to the queue. GPU workers consume queued tasks, execute ResNet-18 inference, and produce classification results.

The queue separates request ingestion from GPU execution. This allows the platform to absorb temporary traffic bursts and scale the inference tier independently from the API tier.

## 5. GPU Resource Allocation

The inference tier uses NVIDIA GPUs.

Each worker replica requests and limits one GPU through the Kubernetes resource:

```yaml
nvidia.com/gpu: 1
```

The design uses dedicated GPU allocation, meaning each inference worker receives one GPU rather than sharing a GPU between multiple worker replicas.

This approach provides more predictable resource allocation and reduces interference between inference workloads.

The API tier does not require a GPU and runs on CPU resources.

## 6. Kubernetes Manifests

Two Kubernetes Deployment manifests are provided.

### API Deployment

The API manifest defines:

- One replica.
- Container port 8000.
- CPU request of 250m.
- CPU limit of 1 core.
- Memory request of 256 MiB.
- Memory limit of 512 MiB.

This tier handles incoming requests and forwards work to the inference queue.

### Inference Worker Deployment

The inference worker manifest defines:

- One replica.
- One NVIDIA GPU.
- CPU request of 1 core and limit of 2 cores.
- Memory request of 2 GiB and limit of 4 GiB.
- Startup and readiness probes.

The probes check for the existence of `/tmp/model-ready`. The worker implementation must create this file only after the ResNet-18 model has loaded successfully.

The supplied container image names use the `:design` tag as placeholders. The manifests describe the intended deployment configuration and do not by themselves demonstrate that the application has been deployed successfully.

Queue-based autoscaling is part of the proposed architecture. A production implementation would require an autoscaling component, such as KEDA or a custom controller, connected to the queue-depth metric.

## 7. Failure Handling and Reliability

The design considers three main failure scenarios.

### GPU worker crashes during inference

Detection:
- Kubernetes health and readiness checks.
- Worker health monitoring.

Response:
- Kubernetes restarts or replaces the failed replica.
- Tasks that were not completed should be retried.
- Task identifiers should be used to prevent duplicate processing.

### Queue depth increases rapidly

Detection:
- Queue-depth monitoring.
- p95 queue waiting-time monitoring.

Response:
- Scale GPU workers based on queue depth.
- Apply request limits or backpressure when the system reaches its capacity.
- Monitor the queue to ensure that pending work returns to a healthy level.

### ResNet-18 model fails to load

Detection:
- Startup and readiness probes fail because `/tmp/model-ready` is not created.

Response:
- Keep the worker out of service until the model is ready.
- Record the loading error in logs.
- Retry model initialization with a bounded retry policy.

These mechanisms are proposed reliability measures. Their successful operation requires implementation and deployment testing.

## 8. Cost Estimation and Lower-Cost Alternative

The assumed GPU hourly cost is:

| Cost parameter | Value |
|---|---:|
| GPU cost per hour | $0.35 |
| Minimum GPU hours per day | 24 |
| Peak GPU hours per day | 24 |
| Estimated GPU cost per day | $8.40 |
| Estimated GPU cost per 30-day month | $252.00 |
| Estimated cost per 1,000 requests | $0.04861 |

The estimate assumes that one GPU worker remains available continuously for 24 hours per day.

It excludes CPU nodes, memory, storage, network traffic, queue infrastructure, monitoring, and other operational costs.

### Lower-cost alternative

For a workload with low or intermittent traffic, a lower-cost alternative would be to use a shared GPU pool or scale GPU workers down when the queue becomes idle.

This could reduce idle GPU costs, but it may increase cold-start latency and reduce performance predictability.

For the current design, keeping one GPU worker available provides a simpler baseline and avoids introducing additional cold-start delays.

## Conclusion

The proposed platform separates API request handling from GPU inference through a queue-based architecture.

The design uses one CPU-based API replica and one dedicated NVIDIA GPU inference worker to support the assumed peak workload of 2 requests per second.

The S1 benchmark provides an initial throughput reference, while the S2 simulator supports the decision to use queue depth rather than CPU utilization as the primary scaling signal.

The Kubernetes manifests define the intended resource allocation and health-check configuration. Further production validation would be required to verify sustained throughput, autoscaling behavior, failure recovery, and actual operating costs.