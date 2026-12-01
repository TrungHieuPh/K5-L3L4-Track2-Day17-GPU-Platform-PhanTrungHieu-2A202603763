# S1 – GPU Pipeline Optimization Report

## 1. Baseline Profiling

Before optimizing the pipeline, I measured the baseline performance and inspected the GPU profile to identify potential bottlenecks.

The baseline profile showed:

| Component | Time per step |
|---|---:|
| Data waiting | 5.5 ms |
| Data movement + computation | 25.4 ms |

The GPU spent approximately 5.5 ms per step waiting for data, while data movement and computation accounted for 25.4 ms per step.

This suggests that the pipeline has both data-loading overhead and GPU execution cost. Therefore, I tested several changes independently to understand their impact on training and inference performance.

## 2. Optimization Experiments

Each experiment was assigned a separate tag. I measured the baseline first, then changed one factor at a time and measured again.

| Tag | Change | Train img/s | Infer img/s | p95 | Agreement | Observation |
|---|---|---:|---:|---:|---:|---|
| baseline | Initial configuration | 682 | 1454 | 9.57 ms | 1.000 | Reference measurement |
| train_sync | Changed the loss collection method | 718 | 1569 | 7.75 ms | 1.000 | Improved compared with baseline |
| loader2 | Increased `NUM_WORKERS` from 0 to 2 | 726 | 1442 | 12.91 ms | 1.000 | Training improved slightly, but inference and p95 worsened |
| pinned | Enabled pinned memory and non-blocking data transfers | 721 | 1402 | 10.57 ms | 1.000 | Did not improve the selected inference and latency objectives |

All experiments maintained an agreement score of 1.000, indicating that the measured predictions remained consistent with the reference output under the benchmark's agreement metric.

## 3. Analysis of Each Experiment

### 3.1 Baseline

The baseline provided a reference point for all subsequent experiments.

The profile indicated that data waiting consumed 5.5 ms per step. Data movement and computation took 25.4 ms per step.

This showed that reducing data-loading overhead could be worth investigating, but GPU computation and memory transfers also represented a significant portion of execution time.

### 3.2 Experiment: train_sync

The train_sync experiment changed the loss collection method.

Compared with baseline:

- Training throughput increased from 682 to 718 img/s.
- Inference throughput increased from 1454 to 1569 img/s.
- p95 latency decreased from 9.57 ms to 7.75 ms.
- Agreement remained at 1.000.

This was a positive result across all three performance measurements.

One possible explanation is that the modified loss collection method reduced unnecessary synchronization or measurement overhead. The exact reason depends on the implementation change in the pipeline.

### 3.3 Experiment: loader2

The loader2 experiment increased `NUM_WORKERS` from 0 to 2.

Compared with train_sync:

- Training throughput increased slightly from 718 to 726 img/s.
- Inference throughput decreased from 1569 to 1442 img/s.
- p95 latency increased from 7.75 ms to 12.91 ms.
- Agreement remained at 1.000.

Although training throughput improved slightly, the inference throughput and p95 latency became worse.

Increasing the number of data-loading workers does not always improve performance. Worker processes introduce scheduling, communication and memory-management overhead. For a relatively small workload, these costs may outweigh the benefit of parallel data loading.

This experiment demonstrates that adding workers is not automatically beneficial.

### 3.4 Experiment: pinned

The pinned experiment enabled pinned memory and non-blocking data transfers.

Compared with loader2:

- Training throughput decreased from 726 to 721 img/s.
- Inference throughput decreased from 1442 to 1402 img/s.
- p95 latency improved from 12.91 ms to 10.57 ms.
- Agreement remained at 1.000.

This change reduced p95 latency compared with loader2, but did not improve throughput.

Pinned memory can help accelerate host-to-device transfers, while non-blocking transfers allow the CPU to continue without waiting immediately for the transfer to finish. However, the benefit depends on workload size, transfer volume and whether data transfer can overlap with GPU computation.

In this experiment, the measured results did not show a throughput improvement. Therefore, this configuration was not clearly beneficial for the selected throughput objective.

## 4. Overall Comparison

The experiments produced different trade-offs between training throughput, inference throughput and p95 latency.

The train_sync configuration achieved the highest inference throughput and the lowest p95 latency among the measured configurations.

The loader2 configuration achieved the highest training throughput, but its inference throughput and p95 latency worsened.

The pinned configuration improved p95 latency compared with loader2, but both training and inference throughput decreased slightly.

These results show that optimization should be evaluated against the actual performance objective rather than relying on a single metric.

## 5. Conclusion

The experiments demonstrated the importance of profiling before optimization and measuring each change independently.

The main observations are:

1. The baseline profile identified data waiting and data movement/computation as relevant parts of the execution pipeline.
2. The train_sync experiment produced the strongest overall result in the measurements provided.
3. Increasing data-loader workers improved training throughput only slightly and worsened inference throughput and p95 latency.
4. Pinned memory and non-blocking transfers did not improve throughput in this workload, although p95 latency improved compared with loader2.
5. All measured configurations maintained an agreement score of 1.000.

The main lesson is that GPU optimization is workload-dependent. A technique that is beneficial in one configuration may introduce additional overhead in another. Profiling and controlled experiments are necessary to determine whether an optimization actually improves the intended objective.