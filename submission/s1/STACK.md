# S1 – GPU Environment Stack

## 1. Hardware and Software Environment

The GPU environment used for this lab has the following configuration:

| Component | Specification |
|---|---|
| Operating System | Windows 11 |
| Python | 3.12.10 |
| GPU | NVIDIA GeForce GTX 1650 Ti |
| GPU Memory | 4 GB |
| Compute Capability | 7.5 (`sm_75`) |
| NVIDIA Driver | 581.15 |
| PyTorch | 2.15.0+cu132 |
| CUDA Runtime | 13.2 |
| cuDNN | 92600 |

The GTX 1650 Ti is based on the Turing architecture and has compute capability 7.5. Its 4 GB of VRAM limits the size of workloads that can be processed at once, so batch size and memory usage are important considerations when optimizing the pipeline.

## 2. GPU Execution Stack

The execution stack consists of several layers:

1. **GPU Hardware:** The NVIDIA GTX 1650 Ti performs parallel computations, such as tensor operations used in deep learning workloads.

2. **NVIDIA Driver:** The driver provides communication between the operating system, CUDA software and the physical GPU. It exposes GPU capabilities to applications.

3. **CUDA Runtime and cuDNN:** CUDA Runtime provides the APIs and runtime services needed to execute GPU operations. cuDNN provides optimized implementations of common deep learning operations, such as convolutions.

4. **PyTorch and torchvision:** PyTorch provides tensor operations, model execution and GPU acceleration through CUDA. torchvision provides additional computer vision datasets, transformations and model utilities.

5. **S1 Pipeline:** The lab pipeline uses PyTorch to execute the workload on the GPU. Its performance depends on the interaction between the model, data loading, memory transfers, batch size and GPU computation.

The overall execution flow is:

`GPU → NVIDIA Driver → CUDA Runtime / cuDNN → PyTorch / torchvision → S1 Pipeline`

## 3. CUDA Runtime and Driver Compatibility

The CUDA runtime bundled with a PyTorch wheel is different from the CUDA version reported by `nvidia-smi`.

- The CUDA runtime version indicates the CUDA version used to build the installed PyTorch package.
- The CUDA version displayed by `nvidia-smi` indicates the CUDA compatibility level supported by the installed NVIDIA driver.
- The NVIDIA driver is responsible for communicating with the physical GPU.

If a PyTorch wheel requires a CUDA runtime newer than the installed driver can support, CUDA initialization or kernel execution may fail. Possible errors include insufficient driver version or CUDA initialization errors.

NVIDIA also provides minor-version compatibility for CUDA releases within the same major version, subject to driver requirements and feature limitations.

For this environment, the NVIDIA driver is version 581.15, while the stated PyTorch build uses CUDA 13.2. The driver version should be checked against the minimum requirements of the specific CUDA runtime and PyTorch build. A successful package installation alone does not prove that every CUDA feature is supported.

## 4. GPU Architecture Compatibility: sm_75 vs sm_90

The GTX 1650 Ti has compute capability 7.5, corresponding to the `sm_75` architecture target.

An `sm_90` binary is compiled for GPUs with compute capability 9.0. If a CUDA extension or binary contains only `sm_90` machine code and does not include compatible PTX code for just-in-time compilation, the GTX 1650 Ti cannot execute its kernels.

This can result in an error such as:

`no kernel image is available for execution on the device`

To support the GTX 1650 Ti, the CUDA binary must include compatible code for `sm_75`, or suitable PTX code that the installed driver can compile for the GPU.

Therefore, GPU architecture compatibility is separate from CUDA runtime and driver compatibility. Even when the CUDA runtime and driver work correctly, a binary built exclusively for a newer GPU architecture may still fail on an older GPU.

## 5. Practical Considerations

The GTX 1650 Ti provides a real local GPU environment for experimenting with GPU acceleration, but its 4 GB VRAM capacity requires careful resource management.

Important optimization considerations include:

- Choosing a batch size that fits within available GPU memory.
- Avoiding unnecessary CPU-GPU synchronization.
- Using pinned memory and non-blocking transfers where appropriate.
- Monitoring GPU memory usage during execution.
- Measuring each optimization independently instead of assuming that a change will improve performance.

The environment configuration and GPU architecture should always be considered when interpreting benchmark results and comparing performance across different machines.