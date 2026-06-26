# AttendancePro — Biometric Recognition System

[![FastAPI](https://img.shields.io/badge/API_Framework-FastAPI-green.svg)](https://fastapi.tiangolo.com/)
[![InsightFace](https://img.shields.io/badge/Computer_Vision-InsightFace_--_ONNX-blue.svg)](https://github.com/deepinsight/insightface)
[![SQLAlchemy](https://img.shields.io/badge/ORM-SQLAlchemy-red.svg)](https://www.sqlalchemy.org/)

A production-grade, biometric attendance tracking portal built for institutional settings. The system leverages state-of-the-art computer vision models via the InsightFace engine to extract high-dimensional facial embeddings, mapping facial vectors using cosine spatial similarity over optimized relational structures.

## 🔑 Key Engineering Architecture

### 1. High-Dimensional Spatial Embeddings

Instead of raw image comparisons, **AttendancePro** runs an edge-optimized ONNX runtime using the `buffalo_l` model array. Faces are parsed into **512-dimensional vector spaces** normalized using L2 Euclidean vector constraints ($||\vec{v}|| = 1$). Checking alignment is executed via optimized scalar projections using NumPy matrix algebra:

$$\text{Similarity}(\vec{a}, \vec{b}) = \frac{\vec{a} \cdot \vec{b}}{\|\vec{a}\| \|\vec{b}\|}$$

### 2. Async Threadpool Worker Delegation

Camera interaction devices block execution routines due to hardware standard buffer constraints. To safeguard backend loop throughput and prevent endpoint freezing, blocking I/O OpenCV sequences (`cv2.VideoCapture`) are explicitly offloaded to external asynchronous execution containers using Starlette's `run_in_threadpool` worker model.

### 3. Hybrid Verification State Machine

To minimize fraud (e.g., leaving a session immediately after an early morning check-in), the system implements a **Hybrid Verification Model**:

- **Baseline Scan:** Executed at the beginning of the lecture block.
- **Random Intermittent Scan:** Triggered on-demand at unannounced intervals.

The database maps state variables across a composite check constraint matrix to classify student presence states:

- `Baseline (True) + Random (True)` $\rightarrow$ **PRESENT**
- `Baseline (True) + Random (False)` $\rightarrow$ **LEFT_EARLY**
- `Baseline (False) + Random (True)` $\rightarrow$ **LATE**
- `Baseline (False) + Random (False)` $\rightarrow$ **ABSENT**

---

## 📂 System File Hierarchy

```text
backend/
├── main.py            # API Orchestration Layer & Endpoint Routines
├── face_service.py    # Hardware Drivers & InsightFace ONNX Inference
├── matcher.py         # Spatial Vector Cosine Similarity Engine
├── crud.py            # Isolated Persistence Execution Blocks
├── models.py          # Relational Database Schema Definitions
├── database.py        # SQLAlchemy Connection Pools & Engines
├── requirements.txt   # Pinpointed System Dependencies
├── static/            # Native Design System Layout Assets
└── templates/         # UI View Component Interfaces
```
