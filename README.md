# MPLS Demonstration & Simulation (Version 2)

An interactive, educational network simulator comparing traditional **IP Routing (Hop-by-Hop Longest Prefix Match)** and **MPLS (Multi-Protocol Label Switching)**.

The project demonstrates core concepts of MPLS, including **RFC 3032 32-bit Shim Header encoding**, **LDP (Label Distribution Protocol)**, **PHP (Penultimate Hop Popping)**, label operations (`push`, `swap`, `pop`), **Traffic Engineering (Explicit LSPs)**, **Quality of Service (QoS / EXP bits)**, failure rerouting/convergence tracking, TTL expiration, and lookup overhead comparisons.

> **Status:** 🚀 **Version 2 Active**  
> Complete with an interactive dashboard, step-by-step animation controls, live 32-bit shim header inspection, traffic engineering explicit paths, QoS DiffServ traffic classes, and automated test coverage.

---

## 🌟 Key Features

- **Dual Forwarding Engine:**
  - **Traditional IP Forwarding:** Demonstrates longest prefix matching (LPM) at every intermediate hop.
  - **MPLS Forwarding:** Demonstrates ingress label push, core label swapping via LFIB, and penultimate hop popping (PHP) using `IMPLICIT_NULL (3)`.
- **RFC 3032 32-bit MPLS Shim Header:**
  - Formal bit-level header structure: `Label (20 bits)` | `Traffic Class / EXP (3 bits)` | `Bottom of Stack S (1 bit)` | `TTL (8 bits)`.
  - Bitwise packing (`to_int`) and decoding (`from_int`) with hex export (e.g. `0x00012B3F`).
- **Quality of Service (QoS / EXP Bits):**
  - DiffServ traffic classification: `VOICE` (EXP 5 - EF Strict Priority), `VIDEO` (EXP 4 - AF41), and `BEST_EFFORT` (EXP 0 - BE).
  - Interactive traffic class selector in the dashboard with live TC inspection in the header widget.
- **Traffic Engineering (Explicit LSPs):**
  - Manually configure non-shortest explicit label-switched paths (e.g., `R1 - R5 - R6 - R4`) that bypass default Dijkstra IGP routing.
  - Comparison of forced vs. shortest path costs and hops.
- **Control Plane & Signaling:**
  - Dijkstra shortest path route computation.
  - Downstream-unsolicited LDP label distribution with message counting.
  - Real-time convergence timeline logging latency (ms) and route change tracking.
- **Dynamic Topology & Fault Tolerance:**
  - Preconfigured 6-router topology + random topology generator (custom router count, links, and random seeds).
  - Click-to-fail and click-to-restore links with automatic re-convergence.
- **Interactive Visualization & Animation:**
  - **Step-by-Step Playback:** Walk forward (`Next` / `Space`) and backward (`Back` / `Shift+Space`) through hops.
  - **Live Shim Header Inspector:** Visualizes label changes, TC, S bit, and TTL at each router.
  - Bulk load test generator (up to 500 packets) calculating IP lookup replacement percentages.

---

## 📁 Project Structure

```text
MPLS-Demonstration/
├── engine/                 # Core network simulation engine
│   ├── models.py           # MPLSHeader (RFC 3032), Packet, Router, and QoS classes
│   ├── network.py          # Dijkstra, LDP, Explicit LSPs, forwarding, and failure handling
│   └── topology.py         # 6-router sample network & random graph generator
├── dashboard/              # Web-based interactive dashboard
│   ├── app.py              # Flask backend exposing REST APIs (/api/send, /api/te, /api/load)
│   └── static/             # Modern frontend (index.html, vis-network, themes, step animation)
├── tests/                  # Automated test suite (pytest)
│   ├── test_engine.py      # Tests for routing, labels, TTL, bit boundaries, and recovery
│   └── test_qos.py         # Tests for DiffServ mapping, EXP bits, and QoS forwarding
├── plan/                   # Technical roadmaps and feature implementation plans
└── requirements.txt        # Python dependencies
```

---

## 🚀 Getting Started & How to Run

### 1. Prerequisites

Make sure you have **Python 3.9+** installed on your system.

### 2. Setup Virtual Environment (Recommended)

In PowerShell / Command Prompt:

```powershell
# Navigate into the project folder
cd "d:\Semester 5\CN\Project\MPLS-Demonstration"

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
.\venv\Scripts\activate.bat
# On Linux/macOS:
source venv/bin/activate
```

### 3. Install Dependencies

Install the required packages from `requirements.txt`:

```bash
pip install -r requirements.txt
```

*(Requirements: `flask`, `networkx`, `matplotlib`, `pytest`)*

---

## 🎮 Running the Project

### Interactive Web Dashboard

Start the Flask development server:

```bash
python dashboard/app.py
```

Then open your browser and navigate to:
```text
http://127.0.0.1:5000/
```

**Dashboard Features to Try:**
1. **Send a Packet with QoS:**
   - Select Source and Destination routers.
   - Choose a **Traffic class** (`Voice (EXP 5)`, `Video (EXP 4)`, or `Best Effort (EXP 0)`).
   - Click **Send packet** and watch the live **32-bit shim header widget** update the `TC` box and `raw_hex` value!
2. **Step Animation Mode:**
   - Toggle Animation from **Play** to **Step**.
   - Use the `Next` / `Back` buttons (or press `Space` on your keyboard) to step through each router hop individually.
3. **Simulate Link Failures:**
   - Click on any active link in the graph to fail it.
   - Observe the real-time re-convergence, updated LDP message counter, and timeline entry.
4. **Traffic Engineering LSP:**
   - Go to the **Traffic engineering LSP** card.
   - Enter an explicit path (e.g. `R1 - R5 - R6 - R4`) and click **Set explicit LSP**.
   - Send an MPLS packet and see it follow your forced path instead of the shortest path.
5. **Run Bulk Load Test:**
   - Simulate 40+ random packet pairs to measure lookup savings and hop statistics.

---

### Running Automated Tests

Run the full pytest suite (all 22 tests):

```bash
python -m pytest
```

---

## 🛣️ Roadmap & Feature Status

- [x] Basic IP & MPLS packet forwarding engine.
- [x] Shortest path calculation (Dijkstra) & LDP label distribution.
- [x] Penultimate Hop Popping (PHP) implementation.
- [x] Link failure, convergence time, and re-routing.
- [x] RFC 3032 32-bit MPLS Shim Header with bitwise encoding.
- [x] Quality of Service (QoS / EXP bits) handling & dashboard selector.
- [x] Step-by-step packet inspection animation & live shim widget.
- [x] Traffic Engineering explicit path forcing (`set_explicit`).
- [ ] RSVP-TE signaling (`PATH`/`RESV` messages) & CSPF bandwidth constraints.
- [ ] MPLS L3VPN / BGP integration simulation (RFC 4364 VRFs & 2-label stack).

---

## 📜 License

This project is licensed under the MIT License.
