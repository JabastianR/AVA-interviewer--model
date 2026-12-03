"""
ConceptGraph — In-Memory Concept Dependency Graph for Agentic Orchestration
=============================================================================
Built on Python's NetworkX (DiGraph) with 0 ms query latency in RAM.

Implements the 5 Graph Question Archetypes:
1. MECHANISM_PROBE (DEEPER_TOPIC_OF): Tests deep engine internals when score >= 7.0.
2. TRADEOFF_DILEMMA (TRADE_OFF_WITH): Tests conflicting system architecture trade-offs.
3. FAILURE_MODE (FAILURE_MODE_OF): Tests edge cases, crash recovery, and stress limits.
4. CONTRAST_PROBE (CONTRASTS_WITH): Tests conceptual disambiguation (e.g. Process vs Thread).
5. EMPATHETIC_FALLBACK (PREREQUISITE_OF / PREDECESSOR): Gracefully bridges back when score < 4.5.
"""

import logging
import re
from typing import Dict, Any, List, Optional, Set, Tuple
import networkx as nx

logger = logging.getLogger(__name__)


class ConceptGraph:
    """
    Singleton In-Memory Directed Knowledge Graph representing engineering domains,
    internal computer science mechanisms, and architectural dilemmas.
    """
    _instance: Optional["ConceptGraph"] = None

    def __init__(self):
        self.graph = nx.DiGraph()
        self._build_graph()
        logger.info(f"🧠 [ConceptGraph] Initialized with {self.graph.number_of_nodes()} concept nodes and {self.graph.number_of_edges()} dependency edges.")

    @classmethod
    def get_instance(cls) -> "ConceptGraph":
        if cls._instance is None:
            cls._instance = ConceptGraph()
        return cls._instance

    def _add_concept(
        self,
        name: str,
        domain: str,
        depth_level: int,
        mechanism: str,
        scenario_constraint: str,
        probe_question: str,
        keywords: Optional[List[str]] = None,
    ):
        """Helper to register a concept node with structured engineering metadata."""
        node_id = name.strip().lower()
        self.graph.add_node(
            node_id,
            display_name=name,
            domain=domain,
            depth_level=depth_level,
            mechanism=mechanism,
            scenario_constraint=scenario_constraint,
            probe_question=probe_question,
            keywords=[k.lower() for k in (keywords or [name])],
        )

    def _build_graph(self):
        """Builds out the graph with domains: CSE, AI/DS, Web Architecture, and Distributed Systems."""
        
        # =====================================================================
        # 1. DATABASES & STORAGE ENGINES
        # =====================================================================
        self._add_concept(
            name="SQL Databases & Relational Schemas",
            domain="CSE",
            depth_level=1,
            mechanism="Table normalization, primary & foreign keys, declarative query execution",
            scenario_constraint="E-commerce checkout with 1,000 orders/minute",
            probe_question="How do you decide between third normal form and selective denormalization when read latency dominates?",
            keywords=["sql", "relational", "rdbms", "postgresql", "mysql", "sqlite", "database"]
        )

        self._add_concept(
            name="B-Tree Indexing",
            domain="CSE",
            depth_level=2,
            mechanism="Self-balancing multi-way tree minimizing disk page read I/Os from O(N) to O(log N)",
            scenario_constraint="Table with 10 million rows and heavy filtered range queries",
            probe_question="Under the hood, why do relational databases utilize B+ Trees instead of Hash Tables or Binary Search Trees for range scans?",
            keywords=["indexing", "index", "b-tree", "b+tree", "index scan", "sequential scan"]
        )

        self._add_concept(
            name="Composite Indexes & ESR Rule",
            domain="CSE",
            depth_level=3,
            mechanism="Multi-column index sort order following Equality first, Sort second, and Range last",
            scenario_constraint="Query filtering by status (active), sorting by created_at, and range on price",
            probe_question="If your query filters by user_id and ranges over created_at, what happens if the composite index is declared in reverse order?",
            keywords=["composite index", "compound index", "esr rule", "covering index"]
        )

        self._add_concept(
            name="Write Amplification & Storage Overhead",
            domain="CSE",
            depth_level=3,
            mechanism="Every INSERT/UPDATE requires updating all secondary B-tree indexes on disk",
            scenario_constraint="High-frequency telemetry logging at 50,000 writes/second",
            probe_question="Adding 6 indexes dropped query time to 5ms, but ingestion write throughput dropped by 60%. How do you diagnose and resolve this disk I/O bottleneck?",
            keywords=["write amplification", "write overhead", "disk i/o", "storage overhead"]
        )

        self._add_concept(
            name="Database Transactions & ACID",
            domain="CSE",
            depth_level=2,
            mechanism="Atomicity and Durability enforced via Write-Ahead Logging (WAL) and undo/redo buffers",
            scenario_constraint="Banking transfer between accounts during an abrupt server crash",
            probe_question="How does Write-Ahead Logging (WAL) mathematically ensure transactions remain durable without flushing every disk block synchronously?",
            keywords=["acid", "transactions", "commit", "rollback", "wal", "atomicity"]
        )

        self._add_concept(
            name="Transaction Isolation & MVCC",
            domain="CSE",
            depth_level=3,
            mechanism="Multi-Version Concurrency Control creating snapshot row versions to prevent read-write locks",
            scenario_constraint="Simultaneous balance withdrawals occurring at the exact same millisecond",
            probe_question="What is the subtle difference between a Non-Repeatable Read and a Phantom Read, and why does Repeatable Read isolation not always prevent serialization anomalies?",
            keywords=["isolation levels", "phantom read", "dirty read", "repeatable read", "serializable", "mvcc"]
        )

        # Edges for Databases
        self.graph.add_edge("sql databases & relational schemas", "b-tree indexing", relation="PREREQUISITE_OF")
        self.graph.add_edge("b-tree indexing", "composite indexes & esr rule", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("b-tree indexing", "write amplification & storage overhead", relation="TRADE_OFF_WITH")
        self.graph.add_edge("composite indexes & esr rule", "write amplification & storage overhead", relation="FAILURE_MODE_OF")
        self.graph.add_edge("sql databases & relational schemas", "database transactions & acid", relation="PREREQUISITE_OF")
        self.graph.add_edge("database transactions & acid", "transaction isolation & mvcc", relation="DEEPER_TOPIC_OF")

        # =====================================================================
        # 2. WEB ARCHITECTURE, ASYNC & REALTIME
        # =====================================================================
        self._add_concept(
            name="REST API & HTTP Architecture",
            domain="WEB",
            depth_level=1,
            mechanism="Stateless request-response lifecycle, HTTP status semantics, cache headers (ETag, max-age)",
            scenario_constraint="Public API client retrying failed network requests",
            probe_question="Why is HTTP PUT strictly idempotent while POST is not, and how do you design payment endpoints to avoid double-charging on network retries?",
            keywords=["rest", "rest api", "http", "endpoints", "get", "post", "put", "idempotent"]
        )

        self._add_concept(
            name="FastAPI & Asyncio Event Loop",
            domain="WEB",
            depth_level=2,
            mechanism="Cooperative single-threaded multitasking running on non-blocking I/O epoll/kqueue selectors",
            scenario_constraint="10,000 concurrent client connections downloading files or querying slow APIs",
            probe_question="What happens if a developer runs a CPU-bound pandas computation inside an async def route, and how do you prevent starving the main event loop?",
            keywords=["fastapi", "asyncio", "async", "event loop", "uvicorn", "starlette", "concurrency"]
        )

        self._add_concept(
            name="Event Loop Starvation & ThreadPool Saturation",
            domain="WEB",
            depth_level=3,
            mechanism="Blocking system calls or long-running CPU loops blocking the event loop tick cycle",
            scenario_constraint="Web application latency p99 spiking from 20ms to 4,000ms under load",
            probe_question="When using run_in_executor to offload tasks, what happens when thread pool max_workers is saturated, and how do you mitigate task queue buildup?",
            keywords=["thread starvation", "event loop starvation", "threadpool", "blocking call"]
        )

        self._add_concept(
            name="WebSockets & Duplex Streaming",
            domain="WEB",
            depth_level=2,
            mechanism="Single persistent full-duplex TCP socket upgraded from HTTP 1.1 handshake",
            scenario_constraint="Live collaborative document editing or real-time trading feed",
            probe_question="How do WebSockets differ from HTTP/2 Server-Sent Events (SSE), and when would you prefer SSE over WebSockets?",
            keywords=["websocket", "websockets", "duplex", "realtime", "socket", "sse"]
        )

        # Edges for Web
        self.graph.add_edge("rest api & http architecture", "fastapi & asyncio event loop", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("fastapi & asyncio event loop", "event loop starvation & threadpool saturation", relation="FAILURE_MODE_OF")
        self.graph.add_edge("fastapi & asyncio event loop", "websockets & duplex streaming", relation="RELATED_TO")
        self.graph.add_edge("rest api & http architecture", "websockets & duplex streaming", relation="CONTRASTS_WITH")

        # =====================================================================
        # 3. AI, MACHINE LEARNING, LLMS & RAG
        # =====================================================================
        self._add_concept(
            name="Supervised ML & Loss Minimization",
            domain="AI_DS",
            depth_level=1,
            mechanism="Gradient descent optimization minimizing cost functions, train/val/test splits, overfitting vs underfitting",
            scenario_constraint="Training on a severely imbalanced dataset with 99.5% negative samples",
            probe_question="When predicting rare credit card fraud, why is accuracy a misleading metric, and how would you adjust class weights or loss functions?",
            keywords=["machine learning", "supervised learning", "classification", "regression", "f1-score", "precision", "recall"]
        )

        self._add_concept(
            name="Neural Networks & Backpropagation",
            domain="AI_DS",
            depth_level=2,
            mechanism="Recursive multivariate chain rule computing partial derivatives of loss with respect to layer weights",
            scenario_constraint="Training a 50-layer deep neural network with sigmoid activations",
            probe_question="What mathematical mechanism causes gradients to vanish in deep networks, and why do residual skip connections (ResNet) prevent vanishing gradients?",
            keywords=["deep learning", "neural network", "backprop", "backpropagation", "pytorch", "gradient descent", "resnet"]
        )

        self._add_concept(
            name="Transformers & Multi-Head Self-Attention",
            domain="AI_DS",
            depth_level=3,
            mechanism="Scaled dot-product attention Q*K^T / sqrt(d_k) allowing constant path length and token parallelism",
            scenario_constraint="Long document sequence scaling where O(N^2) memory blows up GPU VRAM",
            probe_question="Why is attention divided by the square root of d_k, and what happens to Softmax gradients when dot products grow extremely large?",
            keywords=["transformer", "transformers", "self attention", "attention", "multi head attention", "bert", "gpt", "llm"]
        )

        self._add_concept(
            name="RAG Pipelines & Semantic Retrieval",
            domain="AI_DS",
            depth_level=2,
            mechanism="Dense embedding generation, bi-encoder similarity, vector index nearest neighbor search, prompt augmentation",
            scenario_constraint="Answering technical questions across 50,000 private engineering PDFs",
            probe_question="What causes embedding retrieval to fetch semantically similar but factually irrelevant chunks, and how does hybrid search (BM25 + Dense) fix this?",
            keywords=["rag", "retrieval augmented", "vector db", "chromadb", "embeddings", "hybrid search"]
        )

        self._add_concept(
            name="Vector Indexing & HNSW Graph Traversal",
            domain="AI_DS",
            depth_level=3,
            mechanism="Multi-layer geometric graphs enabling O(log N) approximate nearest neighbor (ANN) search",
            scenario_constraint="Real-time vector search across 10 million 1536-dimensional embeddings with < 15ms latency",
            probe_question="How does Hierarchical Navigable Small World (HNSW) trade off index construction RAM and write time against query recall compared to IVF-PQ?",
            keywords=["hnsw", "approximate nearest neighbor", "ann", "cosine similarity", "vector index", "ivf"]
        )

        self._add_concept(
            name="YOLO & Real-Time Object Detection",
            domain="AI_DS",
            depth_level=2,
            mechanism="Single-shot spatial grid regression predicting bounding boxes and class probabilities with Non-Maximum Suppression (NMS)",
            scenario_constraint="Edge device processing 30 FPS video with crowded overlapping objects",
            probe_question="Walk me through how Non-Maximum Suppression (NMS) resolves overlapping bounding boxes, and what occurs when the IoU threshold is set too low?",
            keywords=["yolo", "object detection", "computer vision", "bounding box", "nms", "iou", "opencv"]
        )

        # Edges for AI/DS
        self.graph.add_edge("supervised ml & loss minimization", "neural networks & backpropagation", relation="PREREQUISITE_OF")
        self.graph.add_edge("neural networks & backpropagation", "transformers & multi-head self-attention", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("neural networks & backpropagation", "yolo & real-time object detection", relation="RELATED_TO")
        self.graph.add_edge("transformers & multi-head self-attention", "rag pipelines & semantic retrieval", relation="PREREQUISITE_OF")
        self.graph.add_edge("rag pipelines & semantic retrieval", "vector indexing & hnsw graph traversal", relation="DEEPER_TOPIC_OF")

        # =====================================================================
        # 4. CYBERSECURITY & NETWORK SYSTEMS
        # =====================================================================
        self._add_concept(
            name="TCP Handshake & Transport Protocols",
            domain="CYBER",
            depth_level=1,
            mechanism="SYN-SYN/ACK-ACK 3-way connection establishment, sequence/ack numbers, flow control window",
            scenario_constraint="SYN flood DDoS attack with 200,000 spoofed connection requests/sec",
            probe_question="How does TCP SYN cookies protect servers from SYN queue exhaustion without allocating half-open state in kernel memory?",
            keywords=["tcp", "udp", "handshake", "syn flood", "ddos", "networking", "transport layer"]
        )

        self._add_concept(
            name="Symmetric vs Asymmetric Cryptography",
            domain="CYBER",
            depth_level=2,
            mechanism="Block ciphers (AES-GCM) with shared keys vs modular exponentiation/elliptic curves (RSA/ECDH) for key exchange",
            scenario_constraint="Encrypting high-throughput 10 Gbps video stream with low CPU latency",
            probe_question="Why do modern protocols use asymmetric cryptography strictly for ephemeral key exchange, while delegating payload encryption to AES-GCM?",
            keywords=["cryptography", "encryption", "aes", "rsa", "ecc", "public key", "cipher"]
        )

        self._add_concept(
            name="TLS 1.3 Handshake & PKI Verification",
            domain="CYBER",
            depth_level=3,
            mechanism="0-RTT / 1-RTT handshake, Diffie-Hellman key agreement, X.509 certificate chain validation",
            scenario_constraint="Man-in-the-Middle (MITM) corporate proxy inspecting encrypted egress traffic",
            probe_question="How does TLS 1.3 prevent replay attacks during 0-RTT early data transmission, and how does certificate pinning safeguard clients?",
            keywords=["tls", "ssl", "https", "certificate", "pki", "mitm", "handshake"]
        )

        self._add_concept(
            name="OWASP Top 10 & Injection Mitigation",
            domain="CYBER",
            depth_level=2,
            mechanism="Input sanitization, parameterized queries, Content Security Policy (CSP), CORS preflight headers",
            scenario_constraint="Candidate endpoint vulnerable to blind SQL injection and reflected XSS",
            probe_question="Under the hood, why do parameterized prepared statements make SQL injection mathematically impossible regardless of user input characters?",
            keywords=["owasp", "sql injection", "xss", "csrf", "security", "vulnerability", "cors"]
        )

        self.graph.add_edge("tcp handshake & transport protocols", "symmetric vs asymmetric cryptography", relation="PREREQUISITE_OF")
        self.graph.add_edge("symmetric vs asymmetric cryptography", "tls 1.3 handshake & pki verification", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("symmetric vs asymmetric cryptography", "owasp top 10 & injection mitigation", relation="RELATED_TO")
        self.graph.add_edge("tls 1.3 handshake & pki verification", "owasp top 10 & injection mitigation", relation="TRADE_OFF_WITH")

        # =====================================================================
        # 5. ELECTRONICS, EMBEDDED & VLSI (ECE / EEE / EIE)
        # =====================================================================
        self._add_concept(
            name="Digital Logic & CMOS Switching",
            domain="ECE",
            depth_level=1,
            mechanism="Complementary PMOS pull-up and NMOS pull-down networks, dynamic and static power dissipation",
            scenario_constraint="Clock frequency scaling from 1 GHz to 3.5 GHz causing thermal throttling",
            probe_question="Why does dynamic power consumption in CMOS scale quadratically with supply voltage (P = C*V^2*f), and what is sub-threshold leakage?",
            keywords=["cmos", "digital logic", "nmos", "pmos", "logic gates", "propagation delay", "vlsi"]
        )

        self._add_concept(
            name="Embedded C & Interrupt Service Routines (ISR)",
            domain="ECE",
            depth_level=2,
            mechanism="Hardware interrupt vectoring, context saving, atomic operations, volatile variable qualifiers",
            scenario_constraint="Safety-critical airbag deployment microcontroller receiving multiple nested interrupts",
            probe_question="Why must shared variables between an ISR and main loop be declared volatile, and what causes race conditions in non-atomic 32-bit reads on an 8-bit MCU?",
            keywords=["embedded", "embedded c", "isr", "interrupt", "microcontroller", "stm32", "arduino", "volatile"]
        )

        self._add_concept(
            name="Serial Bus Protocols: I2C vs SPI vs UART",
            domain="ECE",
            depth_level=2,
            mechanism="Open-drain multi-master 2-wire with pull-up resistors (I2C) vs 4-wire synchronous full-duplex with Chip Select (SPI)",
            scenario_constraint="Interfacing 8 high-speed sensor chips with a limited pin-count microcontroller",
            probe_question="What causes I2C bus lockup when a slave device pulls SDA low during clock stretching, and how does SPI avoid bus addressing collisions?",
            keywords=["i2c", "spi", "uart", "serial bus", "protocols", "baud rate", "clock stretching"]
        )

        self._add_concept(
            name="Synchronous Timing & Setup/Hold Violations",
            domain="ECE",
            depth_level=3,
            mechanism="Flip-flop setup time (t_setup) and hold time (t_hold), clock skew, critical path propagation delay",
            scenario_constraint="Synthesizing an FPGA core operating at 200 MHz under variable operating temperature",
            probe_question="How does clock jitter cause hold time violations, and why can a hold time violation NOT be resolved simply by lowering the clock frequency?",
            keywords=["setup time", "hold time", "timing violation", "clock skew", "fpga", "verilog", "sta"]
        )

        self._add_concept(
            name="Power Electronics: Buck-Boost & PWM Switching",
            domain="EEE",
            depth_level=2,
            mechanism="High-frequency inductor energy storage, MOSFET gate driving, continuous vs discontinuous conduction mode",
            scenario_constraint="DC-DC converter stepping 48V battery voltage down to 5V with 92% efficiency",
            probe_question="What causes inductor core saturation under high peak currents, and how do you calculate minimum inductance to prevent discontinuous conduction?",
            keywords=["buck converter", "boost converter", "pwm", "power electronics", "inverter", "mosfet", "inductor"]
        )

        self.graph.add_edge("digital logic & cmos switching", "embedded c & interrupt service routines (isr)", relation="PREREQUISITE_OF")
        self.graph.add_edge("embedded c & interrupt service routines (isr)", "serial bus protocols: i2c vs spi vs uart", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("digital logic & cmos switching", "synchronous timing & setup/hold violations", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("synchronous timing & setup/hold violations", "serial bus protocols: i2c vs spi vs uart", relation="TRADE_OFF_WITH")
        self.graph.add_edge("embedded c & interrupt service routines (isr)", "power electronics: buck-boost & pwm switching", relation="RELATED_TO")

        # =====================================================================
        # 6. MECHANICAL, THERMAL & AUTOMOBILE SYSTEMS (MECH / AUTO / AERO)
        # =====================================================================
        self._add_concept(
            name="Thermodynamic Laws & Heat Cycles",
            domain="MECH",
            depth_level=1,
            mechanism="First and second laws of thermodynamics, Carnot cycle theoretical limit, entropy generation",
            scenario_constraint="Gas turbine power plant operating between 1200°C combustion and 300°C exhaust",
            probe_question="Why can no heat engine exceed the Carnot efficiency limit, and how does reheating or regeneration improve Rankine cycle thermal efficiency?",
            keywords=["thermodynamics", "carnot", "rankine", "entropy", "heat transfer", "enthalpy", "thermal efficiency"]
        )

        self._add_concept(
            name="Finite Element Analysis & Von Mises Yield Criterion",
            domain="MECH",
            depth_level=2,
            mechanism="Discretized mesh matrix stiffness equations, distortion energy theory, equivalent stress vs material yield strength",
            scenario_constraint="Automotive suspension control arm subjected to 3G cornering and bump load shock",
            probe_question="Under what stress state does Von Mises criterion predict yielding in ductile metals, and how does mesh refinement near sharp fillets eliminate stress singularities?",
            keywords=["fea", "von mises", "stress", "strain", "ansys", "cad", "solidworks", "yield strength"]
        )

        self._add_concept(
            name="Fluid Mechanics: Boundary Layer & Navier-Stokes",
            domain="MECH",
            depth_level=2,
            mechanism="Viscous shear stress, laminar-to-turbulent transition, boundary layer separation, pressure drag vs friction drag",
            scenario_constraint="Airfoil operating at high angle of attack experiencing sudden aerodynamic stall",
            probe_question="Physically, what causes adverse pressure gradients to produce boundary layer separation, and how do vortex generators delay aerodynamic stall?",
            keywords=["fluid mechanics", "navier-stokes", "boundary layer", "aerodynamics", "drag", "lift", "reynolds number"]
        )

        self._add_concept(
            name="EV Battery Thermal Management & Thermal Runaway",
            domain="AUTO",
            depth_level=3,
            mechanism="Lithium-ion SEI layer breakdown, exothermic self-heating reactions, liquid cooling plate heat rejection, cell-to-cell thermal propagation",
            scenario_constraint="Electric vehicle fast-charging at 250 kW in 45°C ambient desert temperature",
            probe_question="At what threshold temperature does the SEI layer decompose, and what design countermeasures in the BMS prevent single-cell failure from triggering catastrophic pack runaway?",
            keywords=["ev", "battery", "thermal runaway", "bms", "lithium-ion", "electric vehicle", "cooling"]
        )

        self.graph.add_edge("thermodynamic laws & heat cycles", "fluid mechanics: boundary layer & navier-stokes", relation="PREREQUISITE_OF")
        self.graph.add_edge("thermodynamic laws & heat cycles", "finite element analysis & von mises yield criterion", relation="RELATED_TO")
        self.graph.add_edge("thermodynamic laws & heat cycles", "ev battery thermal management & thermal runaway", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("finite element analysis & von mises yield criterion", "ev battery thermal management & thermal runaway", relation="FAILURE_MODE_OF")

        # =====================================================================
        # 7. CIVIL & STRUCTURAL ENGINEERING (CIVIL)
        # =====================================================================
        self._add_concept(
            name="Reinforced Concrete & Limit State Design",
            domain="CIVIL",
            depth_level=1,
            mechanism="Composite action between compressive concrete and tensile steel rebar, cracked section analysis, factor of safety",
            scenario_constraint="Multi-story residential frame beam subject to live and dead gravity loads",
            probe_question="Why is under-reinforced concrete intentionally specified over over-reinforced sections in building codes?",
            keywords=["concrete", "rcc", "rebar", "structural design", "civil", "compressive strength"]
        )

        self._add_concept(
            name="Structural Analysis: Bending Moment & Shear Deflection",
            domain="CIVIL",
            depth_level=2,
            mechanism="Equilibrium equations, shear force diagrams (SFD), bending moment diagrams (BMD), second moment of area (I)",
            scenario_constraint="Bridge girder subjected to moving vehicular axle loads and point impact forces",
            probe_question="Where does maximum bending moment occur relative to the shear force diagram, and how do you calculate deflections using the moment-area theorem?",
            keywords=["bending moment", "shear force", "sfd", "bmd", "deflection", "structures", "cantilever"]
        )

        self._add_concept(
            name="Soil Mechanics: Terzaghi's Bearing Capacity",
            domain="CIVIL",
            depth_level=3,
            mechanism="Mohr-Coulomb shear strength criterion (c + sigma*tan(phi)), general shear failure under shallow foundations",
            scenario_constraint="Constructing a high-rise foundation on saturated cohesive clay with a high water table",
            probe_question="How does a rising ground water table reduce the ultimate bearing capacity of a shallow foundation by almost 50%?",
            keywords=["soil mechanics", "bearing capacity", "geotechnical", "foundation", "terzaghi", "settlement"]
        )

        self.graph.add_edge("reinforced concrete & limit state design", "structural analysis: bending moment & shear deflection", relation="DEEPER_TOPIC_OF")
        self.graph.add_edge("reinforced concrete & limit state design", "soil mechanics: terzaghi's bearing capacity", relation="RELATED_TO")
        self.graph.add_edge("structural analysis: bending moment & shear deflection", "soil mechanics: terzaghi's bearing capacity", relation="TRADE_OFF_WITH")

        # =====================================================================
        # 8. MECHATRONICS & CONTROL SYSTEMS (MECHATRONICS)
        # =====================================================================
        self._add_concept(
            name="PID Control & Loop Tuning",
            domain="MECHATRONICS",
            depth_level=1,
            mechanism="Proportional error correction, Integral steady-state error elimination, Derivative dampening against overshoot",
            scenario_constraint="High-speed robotic arm positioning an optical lens with zero overshoot tolerance",
            probe_question="What causes integral windup during sustained actuator saturation, and how does anti-windup clamping stabilize the loop?",
            keywords=["pid", "control systems", "tuning", "overshoot", "steady-state error", "robotics"]
        )

        self._add_concept(
            name="Robot Kinematics: Forward & Inverse Kinematics",
            domain="MECHATRONICS",
            depth_level=2,
            mechanism="Denavit-Hartenberg (D-H) matrix transformations, Jacobian velocity mapping, kinematic singularities",
            scenario_constraint="6-DOF industrial manipulator welding a curved automotive seam in real time",
            probe_question="What mathematical singularity occurs when two robot joint axes align, and why does inverse kinematics struggle near singularity boundaries?",
            keywords=["kinematics", "inverse kinematics", "dh parameters", "jacobian", "singularity", "robot arm"]
        )

        self.graph.add_edge("pid control & loop tuning", "robot kinematics: forward & inverse kinematics", relation="DEEPER_TOPIC_OF")

        # =====================================================================
        # 9. CHEMICAL & BIOTECHNOLOGY (CHEM / BIO_TECH)
        # =====================================================================
        self._add_concept(
            name="Chemical Reaction Kinetics: CSTR vs PFR",
            domain="CHEM",
            depth_level=1,
            mechanism="Material balances, reaction rate equations (Arrhenius equation), conversion efficiency per reactor volume",
            scenario_constraint="Exothermic second-order chemical synthesis requiring 95% reactant conversion",
            probe_question="Why does a Plug Flow Reactor (PFR) require smaller volume than a Continuous Stirred Tank Reactor (CSTR) for positive-order kinetics at high conversions?",
            keywords=["cstr", "pfr", "chemical reaction", "reaction kinetics", "arrhenius", "reactor design"]
        )

        self._add_concept(
            name="Bioreactor Mass Transfer & kLa Scaling",
            domain="BIO_TECH",
            depth_level=2,
            mechanism="Volumetric mass transfer coefficient (kLa), oxygen uptake rate (OUR), impeller shear stress on cell membranes",
            scenario_constraint="Scaling mammalian cell culture from 5L benchtop bioreactor to 2,000L production vessel",
            probe_question="How do you increase oxygen transfer rate (kLa) without generating shear stresses that cause cellular lysis?",
            keywords=["bioreactor", "kla", "fermentation", "mass transfer", "biotech", "cell culture"]
        )

        self.graph.add_edge("chemical reaction kinetics: cstr vs pfr", "bioreactor mass transfer & kla scaling", relation="DEEPER_TOPIC_OF")

    # =========================================================================
    # CONCEPT RESOLUTION & FUZZY MATCHING
    # =========================================================================

    def match_concept_node(self, text: str) -> Optional[str]:
        """Resolves any arbitrary user skill or topic title into a canonical Graph node ID."""
        if not text:
            return None
        norm_text = text.lower().strip()

        # 1. Exact node match
        if norm_text in self.graph:
            return norm_text

        # 2. Keyword substring match
        for node_id, data in self.graph.nodes(data=True):
            keywords = data.get("keywords", [])
            for kw in keywords:
                if kw in norm_text or norm_text in kw:
                    return node_id

        # 3. Token overlap match
        best_match = None
        highest_score = 0
        text_words = set(re.findall(r'\w+', norm_text))

        for node_id, data in self.graph.nodes(data=True):
            node_words = set(re.findall(r'\w+', node_id))
            overlap = len(text_words.intersection(node_words))
            if overlap > highest_score:
                highest_score = overlap
                best_match = node_id

        return best_match if highest_score >= 1 else None

    # =========================================================================
    # THE 5 GRAPH QUESTION GENERATION ARCHETYPES
    # =========================================================================

    def generate_graph_question_blueprint(
        self,
        candidate_name: str,
        role: str,
        active_topic_title: str,
        last_answer: str,
        last_score: float,
        visited_nodes: Set[str],
    ) -> Dict[str, Any]:
        """
        Dynamically executes graph reasoning to determine:
        1. The exact traversal edge archetype (MECHANISM_PROBE, TRADEOFF, FAILURE_MODE, CONTRAST, FALLBACK).
        2. The target engineering concept & underlying computer science mechanism.
        3. Real-world scenario constraint (e.g. 50k writes/sec, crash recovery, memory limit).
        4. Structured blueprint for AGH's prompt synthesis.
        """
        current_node_id = self.match_concept_node(active_topic_title)

        # Default fallback if topic is outside pre-seeded graph
        if not current_node_id:
            return {
                "archetype": "GENERAL_PROBE",
                "node_id": None,
                "display_name": active_topic_title,
                "depth_level": 2,
                "edge_type": "INDEPENDENT",
                "mechanism": "Core system design principles and software execution",
                "scenario_constraint": "Production service under high concurrency",
                "prompt_instruction": f"Ask a sharp, practical engineering question about {active_topic_title} focusing on implementation trade-offs."
            }

        node_data = self.graph.nodes[current_node_id]
        current_display = node_data["display_name"]

        # ── Archetype 1: EMPATHETIC_FALLBACK (Score < 4.5) ──────────────────
        if last_score < 4.5 and last_score > 0.0:
            predecessors = list(self.graph.predecessors(current_node_id))
            if predecessors:
                fallback_id = predecessors[0]
                fallback_data = self.graph.nodes[fallback_id]
                return {
                    "archetype": "EMPATHETIC_FALLBACK",
                    "node_id": fallback_id,
                    "display_name": fallback_data["display_name"],
                    "depth_level": fallback_data["depth_level"],
                    "edge_type": "PREREQUISITE_OF",
                    "mechanism": fallback_data["mechanism"],
                    "scenario_constraint": fallback_data["scenario_constraint"],
                    "graph_bridge": f"Candidate struggled with advanced {current_display}. Bridge back gracefully to foundational {fallback_data['display_name']} to rebuild confidence.",
                    "prompt_instruction": f"Start with a warm, encouraging human bridge ('No worries at all, let's look at the foundational idea'). Then ask a clear, friendly question on {fallback_data['mechanism']}."
                }

        # ── Archetype 2: FAILURE_MODE (Senior candidate or depth level 2/3) ──
        # Check outgoing FAILURE_MODE_OF edges
        for successor in self.graph.successors(current_node_id):
            edge_data = self.graph.get_edge_data(current_node_id, successor) or {}
            if edge_data.get("relation") == "FAILURE_MODE_OF" and successor not in visited_nodes:
                target_data = self.graph.nodes[successor]
                return {
                    "archetype": "FAILURE_MODE",
                    "node_id": successor,
                    "display_name": target_data["display_name"],
                    "depth_level": 3,
                    "edge_type": "FAILURE_MODE_OF",
                    "mechanism": target_data["mechanism"],
                    "scenario_constraint": target_data["scenario_constraint"],
                    "graph_bridge": f"Candidate understands {current_display}. Now stress-test their operational thinking with production failure: {target_data['display_name']}.",
                    "prompt_instruction": f"Acknowledge their explanation. Then pose a real production incident scenario under {target_data['scenario_constraint']}: how does {target_data['mechanism']} break and how do they fix it?"
                }

        # ── Archetype 3: TRADEOFF_DILEMMA (Score >= 6.5) ────────────────────
        for neighbor in self.graph.neighbors(current_node_id):
            edge_data = self.graph.get_edge_data(current_node_id, neighbor) or {}
            if edge_data.get("relation") == "TRADE_OFF_WITH" and neighbor not in visited_nodes:
                target_data = self.graph.nodes[neighbor]
                return {
                    "archetype": "TRADEOFF_DILEMMA",
                    "node_id": neighbor,
                    "display_name": target_data["display_name"],
                    "depth_level": 3,
                    "edge_type": "TRADE_OFF_WITH",
                    "mechanism": target_data["mechanism"],
                    "scenario_constraint": target_data["scenario_constraint"],
                    "graph_bridge": f"Test architectural balance between {current_display} and conflicting trade-off {target_data['display_name']}.",
                    "prompt_instruction": f"Acknowledge the benefits of {current_display}, but challenge them with the direct system trade-off: {target_data['mechanism']} under {target_data['scenario_constraint']}."
                }

        # ── Archetype 4: MECHANISM_PROBE (Score >= 7.0) ─────────────────────
        # Probe deeper into child nodes
        for successor in self.graph.successors(current_node_id):
            edge_data = self.graph.get_edge_data(current_node_id, successor) or {}
            if edge_data.get("relation") == "DEEPER_TOPIC_OF" and successor not in visited_nodes:
                target_data = self.graph.nodes[successor]
                return {
                    "archetype": "MECHANISM_PROBE",
                    "node_id": successor,
                    "display_name": target_data["display_name"],
                    "depth_level": target_data["depth_level"],
                    "edge_type": "DEEPER_TOPIC_OF",
                    "mechanism": target_data["mechanism"],
                    "scenario_constraint": target_data["scenario_constraint"],
                    "graph_bridge": f"Candidate gave a strong answer on {current_display}. Escalate depth to internal mechanics: {target_data['display_name']}.",
                    "prompt_instruction": f"Briefly validate their answer, then ask a crisp question probing the deeper underlying mechanism: {target_data['mechanism']} with {target_data['scenario_constraint']}."
                }

        # ── Archetype 5: CONTRAST_PROBE / HORIZONTAL CONTINUITY ─────────────
        for successor in self.graph.successors(current_node_id):
            edge_data = self.graph.get_edge_data(current_node_id, successor) or {}
            if edge_data.get("relation") == "CONTRASTS_WITH" and successor not in visited_nodes:
                target_data = self.graph.nodes[successor]
                return {
                    "archetype": "CONTRAST_PROBE",
                    "node_id": successor,
                    "display_name": target_data["display_name"],
                    "depth_level": 2,
                    "edge_type": "CONTRASTS_WITH",
                    "mechanism": target_data["mechanism"],
                    "scenario_constraint": target_data["scenario_constraint"],
                    "graph_bridge": f"Test conceptual clarity by contrasting {current_display} with {target_data['display_name']}.",
                    "prompt_instruction": f"Ask them to contrast {current_display} with {target_data['display_name']} in a concrete scenario: when would they strictly choose one over the other?"
                }

        # Standard Mechanism Probe on Current Node
        return {
            "archetype": "MECHANISM_PROBE",
            "node_id": current_node_id,
            "display_name": current_display,
            "depth_level": node_data["depth_level"],
            "edge_type": "SELF_EXPLORE",
            "mechanism": node_data["mechanism"],
            "scenario_constraint": node_data["scenario_constraint"],
            "graph_bridge": f"Explore practical implementation of {current_display}.",
            "prompt_instruction": f"Ask an engaging question about {node_data['mechanism']} under {node_data['scenario_constraint']}."
        }


# Global singleton instance
concept_graph = ConceptGraph.get_instance()
