# MPLS Demonstration & Simulation

An interactive educational simulator comparing traditional **IP Routing (Hop-by-Hop Longest Prefix Match)** and **MPLS (Multi-Protocol Label Switching)**.

The project demonstrates core concepts of MPLS, including **LDP (Label Distribution Protocol)**, **PHP (Penultimate Hop Popping)**, label operations (`push`, `swap`, `pop`), failure rerouting/convergence, TTL propagation/expiration, and lookup overhead comparisons.

> **Status: **Work in Progress (Basic Functionality Working)**  
> The core simulation engine, CLI demos, performance plotting, and basic web visualization dashboard are functional. Further features and UI polish are under active development.

---

## Key Features

- **Dual Forwarding Engine:**
  - **Traditional IP Forwarding:** Demonstrates longest prefix matching (LPM) at every intermediate hop.
  - **MPLS Forwarding:** Demonstrates ingress label push, core label swapping via LFIB, and penultimate hop popping (PHP) using `IMPLICIT_NULL (3)`.
- **Control Plane & Signaling:**
  - Shortest path route calculation using Dijkstra's algorithm.
  - LDP (Label Distribution Protocol) simulation with downstream-unsolicited label advertisements and message counting.
  - Convergence statistics tracking time (ms) and LDP message counts.
- **Dynamic Topology & Fault Tolerance:**
  - Preconfigured 6-router topology.
  - Random topology generator (configurable router count, links, and random seed).
  - Dynamic link failure and restoration with automatic re-convergence.
- **Diagnostics & Visualization:**
  - Hop-by-hop packet inspection (`in_label`, `out_label`, `action`, `next_hop`, `ttl`).
  - MPLS and IP Traceroute simulator.
  - Lookup overhead benchmarking (`plots.py` generates lookup comparison graphs).
  - Interactive Flask & HTML/JS web dashboard for visual testing.

---

## Project Structure

```text
MPLS-Demonstration/
├── engine/                 # Core network simulation engine
│   ├── models.py           # Packet, Router, LFIB, and FIB data structures
│   ├── network.py          # Network topology, Dijkstra routing, LDP, and forwarding
│   └── topology.py         # Sample topology (6 routers) & random graph generator
├── dashboard/              # Web-based interactive dashboard
│   ├── app.py              # Flask backend exposing REST APIs
│   └── static/             # Frontend assets (index.html, network visualization)
├── tests/                  # Automated test suite (pytest)
│   └── test_engine.py      # Unit tests for routing, labels, TTL, and failure recovery
├── demo.py                 # Quick CLI demonstration script
├── plots.py                # Generates lookup comparison plot (lookups.png)
└── requirements.txt        # Python dependencies
```

---

## Getting Started & How to Run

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

Install the required packages (`Flask`, `networkx`, `matplotlib`, and `pytest`):

```bash
pip install flask networkx matplotlib pytest
```

---

## Running the Project

### Option A: Interactive Web Dashboard (Recommended)

Start the Flask development server:

```bash
python dashboard/app.py
```

Then open your browser and navigate to:
```text
http://127.0.0.1:5000/
```

**What you can do in the dashboard:**
- Visualize the active router topology and links.
- Send packets between routers using either MPLS or Traditional IP.
- Run traceroutes with TTL analysis.
- Click on links to simulate link failures and observe real-time dynamic rerouting.
- Inspect FIB, LFIB, and label binding tables for any router.
- Generate custom random topologies.

---

### Option B: Quick CLI Demo

Run the standalone CLI script to observe forwarding path, label operations, lookup statistics, and link failure recovery:

```bash
python demo.py
```

**Example Output:**
```text
ip ['R1', 'R2', 'R3', 'R4'] ip lookups 4 label lookups 0 cost 3
  {'router': 'R1', 'action': 'forward', 'lookup': 'IP', ...}
  {'router': 'R2', 'action': 'forward', 'lookup': 'IP', ...}
mpls ['R1', 'R2', 'R3', 'R4'] ip lookups 2 label lookups 2 cost 3
  {'router': 'R1', 'action': 'push', 'lookup': 'IP', 'out_label': 17, ...}
  {'router': 'R2', 'action': 'swap', 'lookup': 'LABEL', 'in_label': 17, 'out_label': 18, ...}
  {'router': 'R3', 'action': 'pop', 'lookup': 'LABEL', 'in_label': 18, 'out_label': None, ...}
  {'router': 'R4', 'action': 'deliver', 'lookup': 'IP', ...}
```

---

### Option C: Benchmark & Generate Lookup Plots

To compare the number of IP lookups vs. label lookups across various path lengths:

```bash
python plots.py
```
This generates and saves `lookups.png` in the project root directory.

---

### Option D: Run Unit Tests

Execute the automated test suite to verify the simulation engine:

```bash
python -m pytest
```

---

## Roadmap / Ongoing Work

- [x] Basic IP & MPLS packet forwarding engine.
- [x] Shortest path calculation (Dijkstra) & LDP label distribution.
- [x] Penultimate Hop Popping (PHP) implementation.
- [x] Link failure, convergence time, and re-routing.
- [x] Web dashboard prototype.
- [ ] RSVP-TE (Traffic Engineering) & Explicit Route Objects (ERO).
- [ ] MPLS L3VPN / BGP integration simulation.
- [ ] Enhanced animated packet flow visualization in the frontend.
- [ ] Quality of Service (QoS / EXP bits) handling.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
