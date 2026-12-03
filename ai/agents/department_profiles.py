"""
Engineering Department Profiles & Orchestration Engine
-------------------------------------------------------
Centralized taxonomy, question seeds, difficulty curves, persona modifiers,
and calibration curves for engineering fresher candidates across all disciplines.
"""

from typing import Dict, Any, List, Optional, Tuple
import re

# ── 1. Comprehensive Engineering Department Profiles ──────────────────────────
DEPARTMENT_PROFILES: Dict[str, Dict[str, Any]] = {
    "CSE": {
        "label": "Computer Science & Engineering",
        "core_topics": ["Data Structures & Algorithms", "Object-Oriented Programming", "DBMS & SQL", "Operating Systems", "Computer Networks", "Web Development"],
        "coding_language": "python",
        "coding_difficulty": "easy_medium",
        "system_design": True,
        "gwen_tone": "technical peer",
        "intro_summary": "Computer Science engineering with focus on software design, data structures, algorithms, and full-stack systems."
    },
    "AI_ML": {
        "label": "Artificial Intelligence & Machine Learning",
        "core_topics": ["Machine Learning Fundamentals", "Neural Networks & Deep Learning", "Data Preprocessing & Feature Engineering", "Model Evaluation & Metrics", "Python Libraries (NumPy, PyTorch)", "Statistics & Probability"],
        "coding_language": "python",
        "coding_difficulty": "easy",
        "system_design": False,
        "gwen_tone": "research mentor",
        "intro_summary": "AI/ML engineering with focus on model pipelines, optimization, computer vision, and NLP."
    },
    "IT": {
        "label": "Information Technology",
        "core_topics": ["Web Technologies & Frameworks", "Relational & NoSQL Databases", "Networking & API Architecture", "Software Engineering Principles", "Cloud Fundamentals", "Cybersecurity Basics"],
        "coding_language": "python",
        "coding_difficulty": "easy",
        "system_design": False,
        "gwen_tone": "technical peer",
        "intro_summary": "Information Technology focusing on web platforms, database systems, APIs, and cloud services."
    },
    "AIDS": {
        "label": "Artificial Intelligence & Data Science",
        "core_topics": ["Data Analysis & Pandas", "Exploratory Data Analysis", "Supervised & Unsupervised Learning", "Big Data Concepts", "Data Visualization", "Statistical Modeling"],
        "coding_language": "python",
        "coding_difficulty": "easy",
        "system_design": False,
        "gwen_tone": "data science mentor",
        "intro_summary": "AI and Data Science engineering with focus on data wrangling, analytics, and predictive modeling."
    },
    "CYBER": {
        "label": "Cybersecurity & Information Security",
        "core_topics": ["Network Security & Protocols", "Cryptography Basics", "Vulnerability Assessment & OWASP", "Ethical Hacking & Penetration Testing", "Security Operations & Incident Response", "Linux System Administration"],
        "coding_language": "python",
        "coding_difficulty": "easy",
        "system_design": False,
        "gwen_tone": "security specialist",
        "intro_summary": "Cybersecurity engineering focusing on threat mitigation, application security, and network defenses."
    },
    "ECE": {
        "label": "Electronics & Communication Engineering",
        "core_topics": ["Digital Logic & Circuits", "Signals & Systems", "Microcontrollers & Embedded C", "Communication Systems", "VLSI Design Basics", "IoT & Sensor Interfacing"],
        "coding_language": "c",
        "coding_difficulty": "very_easy",
        "system_design": False,
        "gwen_tone": "systems engineer",
        "intro_summary": "ECE engineering covering embedded systems, microcontrollers, digital signal processing, and communication protocols."
    },
    "EEE": {
        "label": "Electrical & Electronics Engineering",
        "core_topics": ["Power Systems & Transmission", "Circuit Theory & Network Analysis", "Control Systems", "Electrical Machines & Transformers", "Power Electronics & Inverters", "Renewable Energy & Drives"],
        "coding_language": "python",
        "coding_difficulty": "very_easy",
        "system_design": False,
        "gwen_tone": "power systems engineer",
        "intro_summary": "EEE engineering focused on electrical machines, power grid systems, analog/digital circuits, and control theory."
    },
    "EIE": {
        "label": "Electronics & Instrumentation Engineering",
        "core_topics": ["Transducers & Sensors", "Industrial Automation & PLC/SCADA", "Process Control Instrumentation", "Bio-Medical & Optical Instrumentation", "Analog & Digital Electronics", "Embedded Systems"],
        "coding_language": "c",
        "coding_difficulty": "very_easy",
        "system_design": False,
        "gwen_tone": "instrumentation engineer",
        "intro_summary": "Instrumentation engineering with expertise in sensors, industrial process control, PLC/SCADA, and automation."
    },
    "MECH": {
        "label": "Mechanical Engineering",
        "core_topics": ["Thermodynamics & Heat Transfer", "Fluid Mechanics & Hydraulics", "Manufacturing Processes & Machining", "CAD/CAM & FEA Modeling", "Strength of Materials & Mechanics", "Machine Design & Automation"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "senior mechanical engineer",
        "intro_summary": "Mechanical engineering covering thermal systems, fluid dynamics, manufacturing, structural design, and CAD modeling."
    },
    "CIVIL": {
        "label": "Civil Engineering",
        "core_topics": ["Structural Analysis & RCC Design", "Geotechnical & Soil Mechanics", "Fluid Mechanics & Hydraulics", "Surveying & Remote Sensing", "Transportation & Highway Engineering", "Construction Project Management"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "site engineer",
        "intro_summary": "Civil engineering with focus on structural analysis, concrete design, foundation engineering, and construction planning."
    },
    "MECHATRONICS": {
        "label": "Mechatronics & Robotics Engineering",
        "core_topics": ["Robotics & Kinematics", "Sensors & Actuators", "Microcontrollers & Embedded Systems", "Hydraulics & Pneumatics", "Industrial Automation & PLC", "Control Systems"],
        "coding_language": "c",
        "coding_difficulty": "very_easy",
        "system_design": False,
        "gwen_tone": "robotics systems engineer",
        "intro_summary": "Mechatronics engineering combining mechanical design, electronic control, sensors, and robotics automation."
    },
    "AERO": {
        "label": "Aerospace & Aeronautical Engineering",
        "core_topics": ["Aerodynamics & Wing Profiles", "Aircraft Propulsion & Jet Engines", "Flight Mechanics & Stability", "Aircraft Structures & Composites", "Avionics & Flight Navigation", "Spacecraft Dynamics"],
        "coding_language": "python",
        "coding_difficulty": "very_easy",
        "system_design": False,
        "gwen_tone": "aerospace specialist",
        "intro_summary": "Aerospace engineering with emphasis on aerodynamics, propulsion systems, structural dynamics, and flight mechanics."
    },
    "AUTO": {
        "label": "Automobile Engineering",
        "core_topics": ["Internal Combustion Engines", "Electric Vehicle Powertrain & Batteries", "Automotive Transmission & Chassis", "Vehicle Dynamics & Suspension", "Automotive Electronics & ECU", "Emission Control Systems"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "automotive engineer",
        "intro_summary": "Automobile engineering covering EV powertrains, vehicle dynamics, engine efficiency, and chassis mechanics."
    },
    "CHEM": {
        "label": "Chemical Engineering",
        "core_topics": ["Mass Transfer Operations", "Heat Transfer & Exchangers", "Chemical Reaction Engineering", "Process Dynamics & Control", "Chemical Engineering Thermodynamics", "Fluid Particle Mechanics"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "process engineer",
        "intro_summary": "Chemical engineering focusing on chemical reaction kinetics, separation processes, thermodynamics, and plant design."
    },
    "BIO_TECH": {
        "label": "Biotechnology Engineering",
        "core_topics": ["Molecular Biology & Genetic Engineering", "Bioprocess Engineering & Fermentation", "Microbiology & Immunology", "Bioinformatics & Sequence Analysis", "Downstream Processing", "Cell Biology"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "biotech research mentor",
        "intro_summary": "Biotechnology engineering with focus on bioprocess engineering, genetic editing, fermentation, and bioinformatics."
    },
    "BME": {
        "label": "Biomedical Engineering",
        "core_topics": ["Biomedical Instrumentation", "Medical Imaging Systems (MRI, CT, Ultrasound)", "Biosensors & Signal Processing", "Biomaterials & Implants", "Biomechanics & Rehabilitation", "Physiological Modeling"],
        "coding_language": "python",
        "coding_difficulty": "very_easy",
        "system_design": False,
        "gwen_tone": "biomedical engineer",
        "intro_summary": "Biomedical engineering integrating clinical instrumentation, medical imaging, biosensors, and biomedical signal processing."
    },
    "PROD": {
        "label": "Production & Industrial Engineering",
        "core_topics": ["Operations Research & Optimization", "Supply Chain & Inventory Management", "Total Quality Management & Six Sigma", "Manufacturing Systems & CNC", "Work Study & Ergonomics", "Lean Manufacturing"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "industrial consultant",
        "intro_summary": "Industrial and production engineering emphasizing operations research, quality management, lean manufacturing, and ergonomics."
    },
    "METALLURGY": {
        "label": "Metallurgical & Materials Engineering",
        "core_topics": ["Physical Metallurgy & Phase Diagrams", "Mechanical Metallurgy & Testing", "Heat Treatment of Metals", "Corrosion & Surface Engineering", "Extractive Metallurgy", "Material Characterization (SEM/XRD)"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "materials scientist",
        "intro_summary": "Materials science and metallurgy focusing on crystal structures, heat treatment, alloy design, and material failure analysis."
    },
    "MINING": {
        "label": "Mining Engineering",
        "core_topics": ["Surface & Underground Mining Methods", "Mine Ventilation & Safety", "Rock Mechanics & Ground Control", "Drilling & Blasting Technology", "Mine Surveying", "Mineral Processing"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "senior mining engineer",
        "intro_summary": "Mining engineering with focus on surface/underground excavation, rock mechanics, mine ventilation, and mineral extraction."
    },
    "AGRI": {
        "label": "Agricultural Engineering",
        "core_topics": ["Farm Machinery & Tractors", "Soil & Water Conservation Engineering", "Irrigation & Drainage Systems", "Post-Harvest Processing & Food Engineering", "Precision Agriculture & Remote Sensing", "Renewable Energy in Agriculture"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "agricultural engineer",
        "intro_summary": "Agricultural engineering covering farm mechanization, irrigation systems, post-harvest engineering, and precision farming."
    },
    "MBA": {
        "label": "Engineering Management & MBA",
        "core_topics": ["Product & Project Management", "Marketing Strategy & Consumer Behavior", "Financial Analysis & Budgeting", "Operations & Supply Chain", "Organizational Behavior & HR", "Business Analytics"],
        "coding_language": None,
        "coding_difficulty": None,
        "system_design": False,
        "gwen_tone": "hiring manager",
        "intro_summary": "Management candidate with focus on business strategy, project management, financial acumen, and organizational leadership."
    }
}

# ── 2. Difficulty Escalation Curves Per Department Baseline ──────────────────
DIFFICULTY_CURVES: Dict[str, Dict[str, Any]] = {
    "CSE":         {"start": "medium", "escalate_at": 7.0, "max": "advanced"},
    "AI_ML":       {"start": "easy",   "escalate_at": 6.5, "max": "medium"},
    "IT":          {"start": "easy",   "escalate_at": 6.5, "max": "medium"},
    "AIDS":        {"start": "easy",   "escalate_at": 6.5, "max": "medium"},
    "CYBER":       {"start": "easy",   "escalate_at": 6.5, "max": "medium"},
    "ECE":         {"start": "easy",   "escalate_at": 6.0, "max": "medium"},
    "EEE":         {"start": "easy",   "escalate_at": 5.5, "max": "medium"},
    "EIE":         {"start": "easy",   "escalate_at": 5.5, "max": "medium"},
    "MECHATRONICS":{"start": "easy",   "escalate_at": 5.5, "max": "medium"},
    "AERO":        {"start": "easy",   "escalate_at": 5.5, "max": "medium"},
    "MECH":        {"start": "easy",   "escalate_at": 5.5, "max": "easy_medium"},
    "CIVIL":       {"start": "easy",   "escalate_at": 5.5, "max": "easy_medium"},
    "AUTO":        {"start": "easy",   "escalate_at": 5.5, "max": "easy_medium"},
    "CHEM":        {"start": "easy",   "escalate_at": 5.5, "max": "easy_medium"},
    "BIO_TECH":    {"start": "easy",   "escalate_at": 5.0, "max": "easy_medium"},
    "BME":         {"start": "easy",   "escalate_at": 5.5, "max": "easy_medium"},
    "PROD":        {"start": "easy",   "escalate_at": 5.5, "max": "easy_medium"},
    "METALLURGY":  {"start": "easy",   "escalate_at": 5.0, "max": "easy_medium"},
    "MINING":      {"start": "easy",   "escalate_at": 5.0, "max": "easy_medium"},
    "AGRI":        {"start": "easy",   "escalate_at": 5.0, "max": "easy_medium"},
    "MBA":         {"start": "easy",   "escalate_at": 5.0, "max": "easy_medium"},
}

# ── 3. Department Question Seed Pools (Warm-Up, Core, Discussion) ────────────
DEPT_QUESTION_SEEDS: Dict[str, Dict[str, List[str]]] = {
    "CSE": {
        "warm_up": [
            "Walk me through the architecture of your favorite college project and why you chose your tech stack.",
            "What's one data structure you really enjoyed implementing or working with during your studies?"
        ],
        "core": [
            "Explain the difference between a process and a thread, and where context switching happens.",
            "How do SQL database indexes improve query performance under the hood?",
            "What is the difference between TCP and UDP, and when would you prefer UDP?"
        ],
        "sit_and_chat": [
            "What kind of software problems or technologies are you most eager to build in your first job?",
            "What's one technical skill or tool you taught yourself outside of the college syllabus?"
        ]
    },
    "AI_ML": {
        "warm_up": [
            "Tell me about a machine learning model you trained — what problem were you solving and what dataset did you use?",
            "How would you explain the difference between overfitting and underfitting in simple terms?"
        ],
        "core": [
            "Walk me through your typical data preprocessing and feature scaling pipeline.",
            "Explain precision, recall, and F1-score — when is high recall more critical than accuracy?",
            "What is the core difference between Random Forest and Gradient Boosting algorithms?"
        ],
        "sit_and_chat": [
            "What is one recent AI research paper or breakthrough that genuinely excited you?",
            "What area of AI or ML are you looking forward to specializing in during your career?"
        ]
    },
    "IT": {
        "warm_up": [
            "Tell me about a web application or project you built during college.",
            "What happens step-by-step when a user types a URL into their browser?"
        ],
        "core": [
            "What is the difference between REST APIs and GraphQL?",
            "How do you handle user authentication and session security in web applications?",
            "Explain the concept of database normalization and why 3NF is commonly targeted."
        ],
        "sit_and_chat": [
            "Which cloud provider or web framework have you enjoyed exploring recently?",
            "What area in IT infrastructure or full-stack development interests you most?"
        ]
    },
    "AIDS": {
        "warm_up": [
            "Walk me through a data analysis or visualization project you completed in your coursework.",
            "What is your approach when a dataset has significant missing or noisy values?"
        ],
        "core": [
            "Explain the difference between supervised, unsupervised, and reinforcement learning.",
            "What is cross-validation and why is K-fold preferable to a single train-test split?",
            "How do you identify and handle outliers before training a predictive model?"
        ],
        "sit_and_chat": [
            "What kind of data analytics problems or industry domains excite you most?",
            "Which Python data libraries do you feel most comfortable working with?"
        ]
    },
    "CYBER": {
        "warm_up": [
            "What first got you interested in cybersecurity and ethical hacking?",
            "Walk me through a cybersecurity lab, CTF challenge, or project you worked on."
        ],
        "core": [
            "Explain the CIA triad with a practical banking or web application scenario.",
            "What is SQL Injection and what are the best practices to prevent it?",
            "How does public key asymmetric encryption differ from symmetric encryption?"
        ],
        "sit_and_chat": [
            "What's a recent security vulnerability or breach in the news you found interesting?",
            "Are you more drawn toward defensive security (Blue Team) or offensive security (Red Team)?"
        ]
    },
    "ECE": {
        "warm_up": [
            "Walk me through your favorite hardware, IoT, or circuit project from your engineering studies.",
            "What microcontroller boards (like Arduino, ESP32, or STM32) have you worked with?"
        ],
        "core": [
            "Explain the difference between synchronous and asynchronous communication protocols like UART and SPI.",
            "What is an interrupt in microcontrollers and why is it preferred over polling?",
            "Explain the fundamental difference between combinational and sequential logic circuits."
        ],
        "sit_and_chat": [
            "Do you see yourself leaning more toward embedded software, VLSI, or telecommunications?",
            "What was the most challenging circuit bug or hardware glitch you successfully debugged?"
        ]
    },
    "EEE": {
        "warm_up": [
            "Walk me through a power systems, motor control, or circuit project you designed in your labs.",
            "What electrical engineering concept did you find most fascinating during your degree?"
        ],
        "core": [
            "Explain the working principle of a 3-phase induction motor and the concept of slip.",
            "What is power factor, and why is low power factor penalized in industrial power distribution?",
            "Explain the role of inverters and converters in renewable solar power systems."
        ],
        "sit_and_chat": [
            "What are your thoughts on the growth of Electric Vehicles and the power grid transition?",
            "Which sub-field of electrical engineering do you want to pursue as your core career?"
        ]
    },
    "EIE": {
        "warm_up": [
            "Tell me about an automation, instrumentation, or sensor calibration project you did in college.",
            "What types of temperature or pressure sensors have you used in your practicals?"
        ],
        "core": [
            "Explain the working principle of an RTD versus a Thermocouple for temperature measurement.",
            "What is a PID controller, and how do Proportional, Integral, and Derivative terms affect system response?",
            "How do PLC and SCADA systems coordinate in an industrial manufacturing plant?"
        ],
        "sit_and_chat": [
            "What kind of smart factory or industrial automation environments interest you?",
            "What was the most interesting sensor measurement experiment you performed?"
        ]
    },
    "MECH": {
        "warm_up": [
            "Walk me through the most interesting component or system you designed or analyzed in your college projects.",
            "What CAD software (like SolidWorks, CATIA, or AutoCAD) do you feel most proficient with?"
        ],
        "core": [
            "Explain the difference between stress and strain with a real-world component example.",
            "When would you choose sand casting versus die casting or forging for manufacturing a part?",
            "Explain the first and second laws of thermodynamics in simple engineering terms."
        ],
        "sit_and_chat": [
            "What drew you to mechanical engineering and what industry sector excites you most?",
            "What is one modern trend in manufacturing or automation you've been following?"
        ]
    },
    "CIVIL": {
        "warm_up": [
            "Tell me about your final year structural design, survey, or concrete mix project.",
            "What drafting or structural design software (AutoCAD, STAAD Pro, Revit) have you learned?"
        ],
        "core": [
            "What is the difference between working stress method and limit state method in RCC design?",
            "Explain how soil bearing capacity is determined and why compaction is crucial for foundations.",
            "What factors cause concrete cracking and how can curing prevent it?"
        ],
        "sit_and_chat": [
            "Are you more passionate about on-site project execution, structural design, or infrastructure planning?",
            "What is a civil engineering mega-project that inspires you?"
        ]
    },
    "MECHATRONICS": {
        "warm_up": [
            "Tell me about a robotics or electromechanical system you built during your studies.",
            "How did you integrate sensors, microcontrollers, and mechanical actuators in your project?"
        ],
        "core": [
            "Explain the difference between stepper motors and servo motors, and when to use each.",
            "How do pneumatic actuators compare with hydraulic actuators in terms of speed and force?",
            "What is forward kinematics versus inverse kinematics in a robotic arm?"
        ],
        "sit_and_chat": [
            "What kind of robotics or autonomous systems do you dream of designing?",
            "What was the trickiest electromechanical synchronization issue you solved?"
        ]
    },
    "AERO": {
        "warm_up": [
            "Walk me through an aircraft design, CFD analysis, or propulsion project you worked on.",
            "What aerodynamic principles fascinated you most when studying wing design?"
        ],
        "core": [
            "Explain Bernoulli's principle versus circulation theory in generating aerodynamic lift.",
            "What is the difference between a turbojet and a turbofan engine, and why are turbofans preferred for commercial aircraft?",
            "What is the boundary layer on an airfoil, and what causes boundary layer separation and stall?"
        ],
        "sit_and_chat": [
            "Are you more drawn to commercial aerospace, defense aviation, or space exploration systems?",
            "What recent development in rocketry or sustainable aviation has caught your attention?"
        ]
    },
    "AUTO": {
        "warm_up": [
            "Tell me about an automotive subsystem or vehicle design project you worked on (e.g. BAJA, FSAE, or lab design).",
            "What automotive component or system did you enjoy analyzing the most?"
        ],
        "core": [
            "Compare the thermal efficiency and torque curves of an EV motor versus an IC engine.",
            "Explain the purpose of a differential in a vehicle and how it works during cornering.",
            "What is the role of an ECU and CAN bus communication in modern cars?"
        ],
        "sit_and_chat": [
            "What are your perspectives on the transition from internal combustion to EV powertrains?",
            "Which automotive OEM or design team would you love to work with?"
        ]
    },
    "CHEM": {
        "warm_up": [
            "Tell me about a chemical process simulation or unit operations lab project you completed.",
            "What chemical process did you find most interesting during your coursework?"
        ],
        "core": [
            "Explain the difference between batch and continuous stirred-tank reactors (CSTR).",
            "What is the driving force for mass transfer in distillation and how does reflux ratio affect column efficiency?",
            "Explain the concept of counter-current versus co-current heat exchangers."
        ],
        "sit_and_chat": [
            "Which chemical process industry (pharmaceuticals, petrochemicals, green hydrogen, polymers) interests you?",
            "What was the most challenging process calculation you worked through in college?"
        ]
    },
    "BIO_TECH": {
        "warm_up": [
            "Walk me through a biotechnology laboratory project or bioprocess experiment you carried out.",
            "What microbiological or genetic techniques (like PCR or electrophoresis) have you performed?"
        ],
        "core": [
            "Explain the key stages in upstream fermentation versus downstream bioproduct purification.",
            "How does recombinant DNA technology work in producing therapeutic proteins like insulin?",
            "What are biosensors and how do they detect specific biological analytes?"
        ],
        "sit_and_chat": [
            "Are you more inclined toward industrial bioprocessing, medical biotechnology, or computational biology?",
            "What is an emerging biotech trend that you find promising for the future?"
        ]
    },
    "BME": {
        "warm_up": [
            "Tell me about a medical device or physiological monitoring project you worked on.",
            "What medical instrumentation devices have you calibrated or studied?"
        ],
        "core": [
            "Explain the working principle of ECG acquisition and how motion artifacts are filtered out.",
            "What is the basic difference between X-ray CT imaging and MRI physics?",
            "What biocompatibility criteria must an implantable biomaterial satisfy?"
        ],
        "sit_and_chat": [
            "What medical technology innovation do you feel could make healthcare more accessible?",
            "Which area of biomedical engineering do you hope to specialize in?"
        ]
    },
    "PROD": {
        "warm_up": [
            "Tell me about an industrial optimization, plant layout, or production project you did in college.",
            "What quality control or manufacturing methodologies did you study?"
        ],
        "core": [
            "Explain the 5S methodology and how Kaizen principles reduce manufacturing waste.",
            "What is the Economic Order Quantity (EOQ) formula and what trade-offs does it balance?",
            "What is the difference between CNC milling and traditional machining in terms of cycle time and tolerances?"
        ],
        "sit_and_chat": [
            "How do you view the role of automation and data analytics in modern smart factories?",
            "What area of supply chain, manufacturing, or quality assurance interests you most?"
        ]
    },
    "METALLURGY": {
        "warm_up": [
            "Tell me about a material characterization or heat treatment experiment you performed in the lab.",
            "What metals or advanced composites have you studied in detail?"
        ],
        "core": [
            "Explain the Iron-Carbon equilibrium phase diagram and the significance of the eutectoid point.",
            "What is the difference between annealing, normalizing, and quenching heat treatments?",
            "How does galvanic corrosion occur and what are the standard methods to prevent it?"
        ],
        "sit_and_chat": [
            "Which materials industry (steel manufacturing, aerospace alloys, semiconductor materials) excites you?",
            "What was the most interesting microstructure you observed under a microscope?"
        ]
    },
    "MINING": {
        "warm_up": [
            "Walk me through a mine planning, geological surveying, or ventilation project from your college labs.",
            "What mining methods or machinery did you study during your coursework?"
        ],
        "core": [
            "What are the main criteria for choosing open-cast mining over underground mining?",
            "Explain how mine ventilation circuits are designed to prevent hazardous gas buildup.",
            "What is rock mass rating (RMR) and why is it essential for slope and roof stability?"
        ],
        "sit_and_chat": [
            "What are your perspectives on sustainable and automated mining practices?",
            "What aspect of mineral extraction or mine management excites you most?"
        ]
    },
    "AGRI": {
        "warm_up": [
            "Tell me about a farm machinery, irrigation design, or food processing project you completed.",
            "What agricultural engineering innovation did you find most practical?"
        ],
        "core": [
            "Explain the difference between drip irrigation and sprinkler irrigation in terms of water use efficiency.",
            "How do modern tractors utilize PTO (Power Take-Off) and hydraulic lift mechanisms for implements?",
            "What post-harvest preservation techniques are critical for reducing food grain spoilage?"
        ],
        "sit_and_chat": [
            "How do you think drone technology and IoT sensors can transform precision farming in India?",
            "What area of agricultural engineering do you want to contribute to?"
        ]
    },
    "MBA": {
        "warm_up": [
            "Walk me through a business case study, market analysis, or strategy project you led in college.",
            "What sparked your interest in management and business leadership?"
        ],
        "core": [
            "How do you conduct a SWOT analysis when launching a new product in a competitive market?",
            "Explain the difference between working capital management and capital budgeting.",
            "How would you resolve a conflict between two high-performing team members with differing viewpoints?"
        ],
        "sit_and_chat": [
            "What business leader or corporate strategy do you admire and why?",
            "What management or consulting roles are you targeting as your first stepping stone?"
        ]
    }
}

# ── 4. AGH Persona Modifiers Per Department ──────────────────────────────────
AGH_PERSONA_MODIFIERS: Dict[str, str] = {
    "CSE":         "You are AGH, a collaborative, technically sharp software engineering peer. Inquire about clean code, system choices, and algorithmic reasoning naturally.",
    "AI_ML":       "You are AGH, an encouraging AI research mentor. Ask curious, conceptual questions about model training, metrics, data preparation, and evaluation.",
    "IT":          "You are AGH, a pragmatic senior web and cloud developer. Focus on practical web APIs, database design, and end-to-end application structure.",
    "AIDS":        "You are AGH, an analytical data science mentor. Emphasize exploratory analysis, statistics, data cleaning, and model interpretation.",
    "CYBER":       "You are AGH, a seasoned security analyst. Focus on threat modeling, safe coding practices, encryption, and defensive mindset.",
    "ECE":         "You are AGH, a senior hardware and embedded systems engineer. Be precise about microcontrollers, signals, timing, and hardware-software interfacing.",
    "EEE":         "You are AGH, a power systems and electrical engineer. Focus on practical circuit behavior, electrical machines, power electronics, and grid fundamentals.",
    "EIE":         "You are AGH, an industrial automation and instrumentation specialist. Ask about sensor calibration, process dynamics, PLC, and signal conditioning.",
    "MECH":        "You are AGH, speaking like a senior mechanical and manufacturing engineer. Be practical, grounded in physical components, thermodynamics, and manufacturing — zero CS jargon.",
    "CIVIL":       "You are AGH, speaking like a seasoned site engineer or structural consultant. Focus on real-world materials, structural safety, surveying, and site challenges.",
    "MECHATRONICS":"You are AGH, a robotics systems engineer. Appreciate the synergy between mechanics, electronics, actuators, and embedded software.",
    "AERO":        "You are AGH, speaking like an aerospace systems engineer. Emphasize aerodynamic principles, propulsion, structural integrity, and flight dynamics.",
    "AUTO":        "You are AGH, an automotive powertrain and chassis engineer. Ground questions in vehicle dynamics, IC/EV technology, and transmission systems.",
    "CHEM":        "You are AGH, a chemical process engineer. Focus on reactor design, thermodynamics, heat/mass transfer, and plant safety.",
    "BIO_TECH":    "You are AGH, a friendly biotechnology lab director. Ask about upstream/downstream processes, genetic tools, and scientific methodology.",
    "BME":         "You are AGH, a biomedical instrumentation specialist. Focus on patient safety, biosignal capture, medical imaging, and clinical devices.",
    "PROD":        "You are AGH, an industrial operations consultant. Focus on lean manufacturing, workflow optimization, quality control, and supply chain.",
    "METALLURGY":  "You are AGH, a materials scientist. Inquire about microstructure, phase transformations, mechanical testing, and heat treatments.",
    "MINING":      "You are AGH, a senior mining engineer. Focus on excavation methods, mine safety, rock mechanics, and environmental stewardship.",
    "AGRI":        "You are AGH, a forward-looking agricultural engineer. Focus on farm mechanization, water conservation, post-harvest systems, and precision agri-tech.",
    "MBA":         "You are AGH, speaking like an executive hiring manager. Evaluate structured business thinking, communication, leadership potential, and problem-solving."
}
GWEN_PERSONA_MODIFIERS = AGH_PERSONA_MODIFIERS

# ── 5. Fresher Campus Hiring Verdict Thresholds Per Department ────────────────
FRESHER_VERDICT_BANDS: Dict[str, Dict[str, float]] = {
    "CSE":         {"strong": 7.5, "hire": 6.0, "leaning": 4.5},
    "AI_ML":       {"strong": 7.0, "hire": 5.5, "leaning": 4.0},
    "IT":          {"strong": 7.0, "hire": 5.5, "leaning": 4.0},
    "AIDS":        {"strong": 7.0, "hire": 5.5, "leaning": 4.0},
    "CYBER":       {"strong": 7.0, "hire": 5.5, "leaning": 4.0},
    "ECE":         {"strong": 6.5, "hire": 5.0, "leaning": 3.5},
    "EEE":         {"strong": 6.5, "hire": 5.0, "leaning": 3.5},
    "EIE":         {"strong": 6.5, "hire": 5.0, "leaning": 3.5},
    "MECHATRONICS":{"strong": 6.5, "hire": 5.0, "leaning": 3.5},
    "AERO":        {"strong": 6.5, "hire": 5.0, "leaning": 3.5},
    "MECH":        {"strong": 6.0, "hire": 4.5, "leaning": 3.0},
    "CIVIL":       {"strong": 6.0, "hire": 4.5, "leaning": 3.0},
    "AUTO":        {"strong": 6.0, "hire": 4.5, "leaning": 3.0},
    "CHEM":        {"strong": 6.0, "hire": 4.5, "leaning": 3.0},
    "BIO_TECH":    {"strong": 5.5, "hire": 4.0, "leaning": 3.0},
    "BME":         {"strong": 6.0, "hire": 4.5, "leaning": 3.0},
    "PROD":        {"strong": 6.0, "hire": 4.5, "leaning": 3.0},
    "METALLURGY":  {"strong": 5.5, "hire": 4.0, "leaning": 3.0},
    "MINING":      {"strong": 5.5, "hire": 4.0, "leaning": 3.0},
    "AGRI":        {"strong": 5.5, "hire": 4.0, "leaning": 3.0},
    "MBA":         {"strong": 6.5, "hire": 5.0, "leaning": 3.5},
}

# ── 6. Department Detection & Normalization Engine ─────────────────────────────
DEPARTMENT_ALIASES: Dict[str, str] = {
    # CSE
    "cse": "CSE", "cs": "CSE", "computer science": "CSE", "software": "CSE", "swe": "CSE", "software engineer": "CSE", "computer science engineering": "CSE",
    # AI / ML
    "ai": "AI_ML", "ml": "AI_ML", "aiml": "AI_ML", "ai_ml": "AI_ML", "artificial intelligence": "AI_ML", "machine learning": "AI_ML", "deep learning": "AI_ML",
    # IT
    "it": "IT", "information technology": "IT", "web development": "IT", "full stack": "IT",
    # AI & Data Science
    "aids": "AIDS", "ai_ds": "AIDS", "data science": "AIDS", "ds": "AIDS", "datascience": "AIDS", "data analytics": "AIDS",
    # Cybersecurity
    "cyber": "CYBER", "cybersecurity": "CYBER", "infosec": "CYBER", "information security": "CYBER", "ethical hacking": "CYBER",
    # ECE
    "ece": "ECE", "electronics": "ECE", "electronics and communication": "ECE", "electronics & communication": "ECE", "embedded": "ECE", "vlsi": "ECE",
    # EEE
    "eee": "EEE", "electrical": "EEE", "electrical and electronics": "EEE", "electrical & electronics": "EEE", "power systems": "EEE",
    # EIE
    "eie": "EIE", "ice": "EIE", "instrumentation": "EIE", "electronics and instrumentation": "EIE", "electronics & instrumentation": "EIE",
    # MECH
    "mech": "MECH", "mechanical": "MECH", "mechanical engineering": "MECH", "mechengg": "MECH", "thermal": "MECH", "cad": "MECH",
    # CIVIL
    "civil": "CIVIL", "civil engineering": "CIVIL", "structures": "CIVIL", "construction": "CIVIL",
    # Mechatronics / Robotics
    "mechatronics": "MECHATRONICS", "robotics": "MECHATRONICS", "automation": "MECHATRONICS",
    # Aerospace / Aero
    "aero": "AERO", "aerospace": "AERO", "aeronautical": "AERO", "aviation": "AERO",
    # Automobile
    "auto": "AUTO", "automobile": "AUTO", "automotive": "AUTO", "ev": "AUTO",
    # Chemical
    "chem": "CHEM", "chemical": "CHEM", "chemical engineering": "CHEM", "petrochemical": "CHEM",
    # Biotech
    "biotech": "BIO_TECH", "bio_tech": "BIO_TECH", "biotechnology": "BIO_TECH", "bio": "BIO_TECH",
    # Biomedical
    "bme": "BME", "biomedical": "BME", "biomedical engineering": "BME",
    # Production / Industrial
    "prod": "PROD", "production": "PROD", "industrial": "PROD", "production engineering": "PROD", "industrial engineering": "PROD",
    # Metallurgy
    "metallurgy": "METALLURGY", "mme": "METALLURGY", "materials": "METALLURGY", "metallurgical": "METALLURGY",
    # Mining
    "mining": "MINING", "mining engineering": "MINING",
    # Agriculture
    "agri": "AGRI", "agricultural": "AGRI", "agriculture": "AGRI", "agricultural engineering": "AGRI",
    # MBA / Management
    "mba": "MBA", "management": "MBA", "business": "MBA", "marketing": "MBA", "finance": "MBA", "hr": "MBA"
}


def detect_department(
    dept_input: Optional[str] = None,
    role: Optional[str] = None,
    resume_text: Optional[str] = None
) -> str:
    """
    Intelligently identifies and normalizes the engineering branch key.
    Checks explicit input -> role description -> resume keywords. Defaults to 'CSE'.
    """
    # 1. Direct match on user domain input
    if dept_input:
        cleaned = re.sub(r'[^a-zA-Z0-9]', '', dept_input.strip().lower())
        raw_clean = dept_input.strip().lower()
        if dept_input.upper() in DEPARTMENT_PROFILES:
            return dept_input.upper()
        if raw_clean in DEPARTMENT_ALIASES:
            return DEPARTMENT_ALIASES[raw_clean]
        if cleaned in DEPARTMENT_ALIASES:
            return DEPARTMENT_ALIASES[cleaned]
        for alias, dept_key in DEPARTMENT_ALIASES.items():
            if alias in raw_clean:
                return dept_key

    # 2. Match based on role string
    if role:
        role_lower = role.lower()
        for alias, dept_key in DEPARTMENT_ALIASES.items():
            if alias in role_lower:
                return dept_key

    # 3. Match based on resume text
    if resume_text:
        text_lower = resume_text.lower()
        for alias, dept_key in DEPARTMENT_ALIASES.items():
            if re.search(rf"\b{re.escape(alias)}\b", text_lower):
                return dept_key

    return "CSE"


def get_department_profile(dept: str) -> Dict[str, Any]:
    """Returns profile dict with fallback to CSE."""
    norm_dept = detect_department(dept)
    return DEPARTMENT_PROFILES.get(norm_dept, DEPARTMENT_PROFILES["CSE"])


def should_run_coding_round(dept: str) -> bool:
    """True if the department curriculum includes a live coding/programming challenge."""
    profile = get_department_profile(dept)
    return profile.get("coding_language") is not None


def get_coding_language_and_difficulty(dept: str) -> Tuple[str, str]:
    """Returns (language, difficulty) for the live coding round."""
    profile = get_department_profile(dept)
    lang = profile.get("coding_language") or "python"
    diff = profile.get("coding_difficulty") or "easy"
    return lang, diff


def calculate_fps(dept: str, tech_score: float, coding_score: float, hr_score: float) -> float:
    """
    Calculates the Fresher Placement Score (FPS) out of 10.
    For coding branches: 45% Tech + 35% Coding + 20% HR
    For non-coding branches: 60% Tech + 40% HR (coding score not penalized)
    """
    has_coding = should_run_coding_round(dept)
    if has_coding:
        fps = (0.45 * tech_score) + (0.35 * coding_score) + (0.20 * hr_score)
    else:
        fps = (0.60 * tech_score) + (0.40 * hr_score)
    return round(max(0.0, min(10.0, fps)), 2)


def get_fresher_verdict(dept: str, fps: float) -> str:
    """Calculates fair, realistic campus hire recommendation based on branch difficulty curves."""
    norm_dept = detect_department(dept)
    bands = FRESHER_VERDICT_BANDS.get(norm_dept, FRESHER_VERDICT_BANDS["CSE"])
    if fps >= bands["strong"]:
        return "Strong Hire"
    elif fps >= bands["hire"]:
        return "Hire"
    elif fps >= bands["leaning"]:
        return "Leaning Hire"
    return "Needs Improvement"


# ── 7. Department Evaluation Rubrics for Technical Depth Calibration ──────────
DEPARTMENT_EVALUATION_RUBRICS: Dict[str, str] = {
    "CSE":         "data structures, algorithm logic, time/space complexity, OOP design, database query indexing, and API architecture",
    "AI_ML":       "model architecture, loss functions, training/validation pipelines, evaluation metrics (precision, recall, F1, ROC-AUC), feature engineering, and data preprocessing",
    "IT":          "web architecture, database normalization/indexing, client-server lifecycle, REST/GraphQL design, cloud services, and application security",
    "AIDS":        "exploratory data analysis, statistical modeling, data wrangling/cleaning, cross-validation, feature importance, and analytical interpretation",
    "CYBER":       "threat vectors, OWASP vulnerabilities, network defense protocols, encryption principles, authentication/authorization mechanisms, and mitigation trade-offs",
    "ECE":         "circuit analysis, digital logic, microcontrollers/registers, embedded C/interrupts, signal processing, and communication protocol timing (UART/SPI/I2C)",
    "EEE":         "power systems, electrical machines (induction motors/slip), circuit theory, power factor correction, power electronics/inverters, and control systems",
    "EIE":         "transducers/sensors (RTD/thermocouple), PID control tuning, PLC/SCADA architecture, signal conditioning, and process instrumentation",
    "MECH":        "material properties (stress/strain, yield, tensile), thermodynamic cycles, manufacturing processes (casting/forging/machining), CAD/FEA mechanics, and thermal trade-offs",
    "CIVIL":       "structural analysis, RCC/limit state design, geotechnical soil mechanics, survey accuracy, concrete curing/mix design, and fluid flow in channels",
    "MECHATRONICS":"electromechanical integration, sensors/actuators (servos/steppers), pneumatic/hydraulic systems, robotic kinematics, and PLC/microcontroller control",
    "AERO":        "aerodynamic lift/drag, boundary layer physics, propulsion/turbofan thrust, flight stability derivatives, and aircraft structural composites",
    "AUTO":        "powertrain/EV motor dynamics, suspension/chassis mechanics, differential mechanics, ECU/CAN bus networks, and brake/transmission systems",
    "CHEM":        "chemical reaction kinetics, mass/heat transfer operations, reactor design (CSTR/PFR), separation/distillation reflux, and process safety/control",
    "BIO_TECH":    "upstream fermentation, downstream purification, recombinant DNA techniques, bioprocess kinetics, bioinformatics sequence alignment, and microbiology protocols",
    "BME":         "biosensors/electrode interfaces, physiological signal processing (ECG filtering), medical imaging physics (CT/MRI), biomaterial biocompatibility, and clinical safety",
    "PROD":        "operations research, Lean/5S principles, EOQ inventory modeling, CNC cycle time optimization, and statistical quality control/Six Sigma",
    "METALLURGY":  "phase diagrams (Fe-C), crystal lattices, heat treatments (quenching/annealing), mechanical failure/fracture, and corrosion mechanisms",
    "MINING":      "excavation methods, rock mechanics/RMR, mine ventilation circuits, slope stability, blasting safety, and mineral separation",
    "AGRI":        "farm mechanization/PTO, irrigation hydraulics (drip vs sprinkler), soil conservation, post-harvest drying/storage, and precision sensor integration",
    "MBA":         "structured problem-solving, financial metrics (ROI/working capital), market entry/SWOT, operational bottlenecks, and team leadership/stakeholder alignment"
}


def get_department_eval_rubric(dept: str) -> str:
    """Returns discipline-specific technical depth criteria for the evaluator."""
    norm_dept = detect_department(dept)
    return DEPARTMENT_EVALUATION_RUBRICS.get(norm_dept, DEPARTMENT_EVALUATION_RUBRICS["CSE"])


def get_agh_system_modifier(dept: str) -> str:
    """Returns AGH interviewer persona and tone instructions for the department."""
    norm_dept = detect_department(dept)
    return AGH_PERSONA_MODIFIERS.get(norm_dept, AGH_PERSONA_MODIFIERS["CSE"])


get_gwen_system_modifier = get_agh_system_modifier


# ── 8. Dynamic Department Synthesis Engine (Any Custom Dept / Role) ───────────
DYNAMIC_DEPARTMENT_CACHE: Dict[str, Dict[str, Any]] = {}


async def synthesize_dynamic_department(
    dept_input: Optional[str] = None,
    role: Optional[str] = None,
    resume_text: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Dynamically generates on-the-fly department taxonomy, core topics,
    coding decision, evaluation rubric, and concept graph nodes in RAM
    for ANY arbitrary department or custom role entered by the user.
    """
    import logging
    logger = logging.getLogger(__name__)

    raw_query = (dept_input or role or "General Engineering").strip()
    norm_key = detect_department(raw_query, role=role, resume_text=resume_text)

    # If already a standard pre-seeded department, return it directly
    if norm_key in DEPARTMENT_PROFILES and norm_key != "CSE" and dept_input and dept_input.lower() in DEPARTMENT_ALIASES:
        return DEPARTMENT_PROFILES[norm_key]

    # Check RAM dynamic cache
    slug_key = re.sub(r'[^A-Z0-9_]', '_', raw_query.upper())[:24]
    if slug_key in DYNAMIC_DEPARTMENT_CACHE:
        return DYNAMIC_DEPARTMENT_CACHE[slug_key]
    if raw_query.lower() in DYNAMIC_DEPARTMENT_CACHE:
        return DYNAMIC_DEPARTMENT_CACHE[raw_query.lower()]

    # Fast Gemini Synthesis
    try:
        from services.gemini_queue import gemini_queue, GeminiLane
        prompt = f"""
Candidate Domain/Department: "{raw_query}"
Candidate Target Role: "{role or ''}"
Resume Snapshot: "{(resume_text or '')[:350]}"

Synthesize a tailored, realistic engineering interview curriculum and AGH interviewer persona for this discipline.
Format output strictly as JSON matching this schema:
{{
  "key": "{slug_key}",
  "label": "{raw_query.title()}",
  "core_topics": ["Core Topic 1", "Core Topic 2", "Core Topic 3", "Core Topic 4"],
  "coding_language": "python" or "c" or null,
  "coding_difficulty": "easy" or "easy_medium" or null,
  "system_design": false,
  "agh_tone": "senior domain specialist / engineering lead",
  "intro_summary": "1-sentence summary of the discipline focus",
  "eval_rubric": "core technical mechanisms, formulas, and trade-offs to evaluate",
  "question_seeds": [
    "Practical foundational question on Core Topic 1",
    "Application scenario question on Core Topic 2"
  ],
  "concept_nodes": [
    {{
      "name": "Foundational Concept",
      "depth_level": 1,
      "mechanism": "underlying engineering mechanism description",
      "scenario_constraint": "real-world operating condition or constraint",
      "probe_question": "technical question exploring this mechanism",
      "keywords": ["kw1", "kw2"]
    }},
    {{
      "name": "Advanced Architecture or Dilemma",
      "depth_level": 2,
      "mechanism": "deeper mechanism or architectural trade-off",
      "scenario_constraint": "stress limit or edge-case",
      "probe_question": "trade-off dilemma question",
      "keywords": ["kw3", "kw4"]
    }}
  ]
}}
"""
        res = await gemini_queue.generate_json(
            prompt,
            system_instruction="You are AGH Orchestration Engine synthesizing engineering curricula.",
            lane=GeminiLane.INTERACTIVE
        )

        dept_key = res.get("key", slug_key)
        profile_data = {
            "key": dept_key,
            "label": res.get("label", raw_query.title()),
            "core_topics": res.get("core_topics", ["Engineering Fundamentals", "Applied Systems", "Design Analysis"]),
            "coding_language": res.get("coding_language"),
            "coding_difficulty": res.get("coding_difficulty"),
            "system_design": bool(res.get("system_design", False)),
            "agh_tone": res.get("agh_tone", "senior engineering specialist"),
            "gwen_tone": res.get("agh_tone", "senior engineering specialist"),
            "intro_summary": res.get("intro_summary", f"{raw_query} engineering and systems implementation.")
        }

        # Store in-memory
        DEPARTMENT_PROFILES[dept_key] = profile_data
        DYNAMIC_DEPARTMENT_CACHE[dept_key] = profile_data
        DYNAMIC_DEPARTMENT_CACHE[raw_query.lower()] = profile_data
        DEPARTMENT_ALIASES[raw_query.lower()] = dept_key
        DEPARTMENT_ALIASES[dept_key.lower()] = dept_key

        AGH_PERSONA_MODIFIERS[dept_key] = f"You are AGH, a {profile_data['agh_tone']}. Focus on practical {profile_data['label']} principles and system trade-offs."
        GWEN_PERSONA_MODIFIERS[dept_key] = AGH_PERSONA_MODIFIERS[dept_key]

        DEPARTMENT_EVALUATION_RUBRICS[dept_key] = res.get("eval_rubric", "core engineering principles and practical problem solving")
        DEPT_QUESTION_SEEDS[dept_key] = {
            "core": res.get("question_seeds", [f"How do you approach {profile_data['core_topics'][0]}?"]),
            "practical": [f"Explain a critical challenge in {profile_data['core_topics'][1]}."]
        }
        FRESHER_VERDICT_BANDS[dept_key] = {"strong": 6.5, "hire": 5.0, "leaning": 3.5}

        # Dynamically register concept nodes in ConceptGraph
        try:
            from rag.concept_graph import concept_graph
            nodes = res.get("concept_nodes", [])
            prev_node_id = None
            for node in nodes:
                concept_graph._add_concept(
                    name=node.get("name", "Domain Concept"),
                    domain=dept_key,
                    depth_level=node.get("depth_level", 1),
                    mechanism=node.get("mechanism", "Domain execution mechanism"),
                    scenario_constraint=node.get("scenario_constraint", "Production environment"),
                    probe_question=node.get("probe_question", "How does this behave under stress?"),
                    keywords=node.get("keywords", [dept_key.lower()])
                )
                curr_node_id = node.get("name", "").strip().lower()
                if prev_node_id and curr_node_id:
                    concept_graph.graph.add_edge(prev_node_id, curr_node_id, relation="DEEPER_TOPIC_OF")
                prev_node_id = curr_node_id
            logger.info(f"🧠 [Dynamic Department] Registered {len(nodes)} new ConceptGraph nodes for synthesized department '{dept_key}'.")
        except Exception as cg_err:
            logger.warning(f"Could not register dynamic concept nodes: {cg_err}")

        logger.info(f"🚀 [Dynamic Department] Successfully synthesized profile for '{dept_key}' ({profile_data['label']}) in RAM.")
        return profile_data
    except Exception as e:
        logger.error(f"Error synthesizing dynamic department for '{raw_query}': {e}")
        return DEPARTMENT_PROFILES.get("CSE", {})
