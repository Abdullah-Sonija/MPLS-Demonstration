# MPLS Demonstration & Simulation (Version 2)

An interactive, educational network simulator comparing traditional IP Routing (Hop-by-Hop Longest Prefix Match) and MPLS (Multi-Protocol Label Switching).

The project demonstrates core concepts of MPLS, including RFC 3032 32-bit Shim Header encoding, LDP (Label Distribution Protocol), PHP (Penultimate Hop Popping), label operations (push, swap, pop), RSVP-TE with CSPF bandwidth constraint routing, dynamic link failure rerouting, TTL expiration, and lookup overhead comparisons.

Current Status: Version 2 Complete and Fully Functional. All 27 automated unit tests pass.

---

## Key Features

### 1. Dual Forwarding Engine
* Traditional IP Forwarding: Demonstrates longest prefix matching (LPM) at every intermediate router.
* MPLS Forwarding: Demonstrates ingress label push, core label swapping via LFIB, and penultimate hop popping (PHP) using IMPLICIT_NULL (label 3).

### 2. RFC 3032 32-bit MPLS Shim Header
* Implements the formal 32-bit shim header structure: Label (20 bits), Traffic Class / EXP (3 bits), Bottom of Stack S (1 bit), and TTL (8 bits).
* Bitwise packing (to_int) and unpacking (from_int) with hex representation export.

### 3. RSVP-TE and CSPF Bandwidth Signaling
* Link Bandwidth Tracking: Links track total capacity and reserved bandwidth.
* CSPF (Constrained Shortest Path First): Automatically prunes links with insufficient available bandwidth before running shortest path calculations.
* Signaling Protocol: Simulates downstream PATH messages and upstream RESV messages allocating labels and locking bandwidth.
* Call Admission Control (CAC): Rejects tunnels when network bandwidth is exhausted.

### 4. Interactive Visualization and Animation
* Step-by-Step Playback: Walk forward (Next or Space) and backward (Back or Shift+Space) through packet hops.
* Live Shim Header Inspector: Displays label, TC, S, and TTL updates at each hop.
* Bulk Load Test Generator: Simulates random packet flows to measure lookup replacement statistics.

---

## Project Structure

```text
MPLS-Demonstration/
├── engine/                 # Core network simulation engine
│   ├── models.py           # MPLSHeader, Packet, Router, and RSVPTunnel models
│   ├── network.py          # Routing, LDP, RSVP-TE, and failure handling
│   └── topology.py         # Sample 6-router topology and random graph generator
├── dashboard/              # Web-based interactive dashboard
│   ├── app.py              # Flask backend exposing REST APIs
│   └── static/             # Frontend assets (index.html, styles, canvas network)
├── tests/                  # Automated test suite (pytest)
│   ├── test_engine.py      # Tests for Dijkstra, LDP, LFIB, TTL, and 32-bit shim headers
│   └── test_rsvp.py        # Tests for CSPF, PATH/RESV signaling, CAC, and teardown
└── requirements.txt        # Python dependencies
```

---

## Getting Started and How to Run

### 1. Prerequisites

Python 3.9 or higher installed on your system.

### 2. Setup Virtual Environment (Recommended)

In PowerShell or Command Prompt:

```powershell
cd "d:\Semester 5\CN\Project\MPLS-Demonstration"
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

Install the required packages from requirements.txt:

```bash
pip install -r requirements.txt
```

---

## Running the Web Dashboard

Start the Flask development server:

```bash
python dashboard/app.py
```

Open your browser and navigate to:
```text
http://127.0.0.1:5000/
```

### Dashboard Workflows to Try

1. Normal MPLS vs Plain IP Forwarding:
   * Select a source and destination router.
   * Choose Forwarding Mode (MPLS or Plain IP).
   * Click Send Packet and view the hop-by-hop lookup comparison.

2. Step-by-Step Animation:
   * Toggle Animation from Play to Step.
   * Use Next and Back buttons, or press Space on your keyboard, to walk through each router transition.

3. RSVP-TE Traffic Engineering:
   * Enter a bandwidth requirement (such as 20 Mbps) and Tunnel ID.
   * Click Signal RSVP-TE (CSPF). The engine computes the constrained path, exchanges PATH/RESV messages, and locks link capacity.

---

## Running Automated Tests

Run the entire test suite (all 27 tests):

```bash
python -m pytest
```