"""Deterministically generate realistic fictional datasets for BookWise AI.

Outputs:
1. library_recommendation_dataset.csv  (180 titles across 12 categories; used by TF-IDF pipeline)
2. member_interactions_dataset.csv     (fictional chronological interactions for holdout ML evaluation)

All records are synthetic/fictional academic demonstration data.
No real student PII and no invented real ISBNs are generated.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_CSV = ROOT_DIR / "library_recommendation_dataset.csv"
INTERACTIONS_CSV = ROOT_DIR / "member_interactions_dataset.csv"

CATEGORIES: list[tuple[str, str, str, str, str]] = [
    ("Computer Science", "CS", "A1", "#1E3A5F", "Algorithms, systems, software engineering, and distributed computing."),
    ("Artificial Intelligence & ML", "AI", "A2", "#0F766E", "Machine learning, deep learning, NLP, computer vision, and AI ethics."),
    ("Data Science & Statistics", "DS", "A3", "#0284C7", "Statistical inference, probability, data visualization, and analytics."),
    ("Mathematics", "MA", "B1", "#4338CA", "Linear algebra, calculus, discrete math, optimization, and topology."),
    ("Physics & Astronomy", "PH", "B2", "#7C3AED", "Classical mechanics, quantum theory, thermodynamics, and astrophysics."),
    ("Electrical & Electronics", "EE", "B3", "#0D9488", "Circuits, signal processing, embedded systems, and communication theory."),
    ("Mechanical Engineering", "ME", "C1", "#B45309", "Thermodynamics, fluid mechanics, robotics, CAD, and materials science."),
    ("Business & Economics", "EC", "C2", "#15803D", "Microeconomics, macroeconomics, finance, strategy, and operations."),
    ("Psychology & Cognitive Science", "PS", "C3", "#BE123C", "Behavioral psychology, memory, perception, decision-making, and well-being."),
    ("Literature & World Fiction", "LT", "D1", "#9333EA", "Contemporary fiction, literary classics, essays, and speculative novels."),
    ("History & Philosophy", "HP", "D2", "#475569", "World history, history of science, ethics, logic, and political thought."),
    ("Environmental Science", "EV", "D3", "#059669", "Climate systems, ecology, renewable energy, and sustainable engineering."),
]

# Curated catalog: 15 rich, semantically distinct books per category = 180 titles.
# Tuple: (title, author, year, publisher, language, description, keywords)
CATALOG_BLUEPRINTS: dict[str, list[tuple[str, str, int, str, str, str, str]]] = {
    "Computer Science": [
        ("Foundations of Algorithms and Data Structures", "Rohan Kulkarni", 2023, "Meridian Academic Press", "English",
         "Comprehensive guide to arrays, balanced trees, graphs, dynamic programming, greedy methods, and amortized complexity analysis with Python illustrations.",
         "algorithms data-structures graphs dynamic-programming complexity python interview"),
        ("Designing Distributed Systems at Scale", "Maya Deshmukh", 2024, "Northbridge Technical", "English",
         "Explores consensus protocols, replication, sharding, event-driven microservices, fault tolerance, and observability for reliable cloud backends.",
         "distributed-systems cloud microservices consensus replication scalability architecture"),
        ("Modern Operating Systems Architecture", "Vikramaditya Rao", 2022, "Clarion University Press", "English",
         "Covers process scheduling, virtual memory, concurrency, deadlocks, file systems, kernel isolation, and Linux container internals.",
         "operating-systems concurrency memory scheduling kernel linux containers"),
        ("Relational Database Internals and SQL Mastery", "Ananya Banerjee", 2023, "Meridian Academic Press", "English",
         "Deep dive into B-trees, query optimization, ACID transactions, isolation levels, indexing strategies, and schema normalization.",
         "databases sql acid transactions indexing query-optimization b-tree"),
        ("Clean Software Architecture and Design Patterns", "Daniel Okafor", 2021, "Harbor Computing Press", "English",
         "Practical principles for maintainable codebases covering SOLID, hexagonal architecture, refactoring, dependency injection, and automated testing.",
         "software-engineering design-patterns architecture refactoring testing solid clean-code"),
        ("Computer Networks and Internet Protocols", "Priya Nair", 2022, "Northbridge Technical", "English",
         "Systematic introduction to TCP/IP, routing algorithms, DNS, HTTP/3, TLS cryptography, congestion control, and socket programming.",
         "networking tcp-ip http dns routing sockets security protocols"),
        ("Practical Cryptography and Information Security", "Karthik Subramanian", 2024, "Sentinel Academic", "English",
         "Explains symmetric and asymmetric encryption, hashing, digital signatures, PKI, zero-trust design, and common web vulnerability defenses.",
         "cybersecurity cryptography encryption authentication web-security zero-trust"),
        ("Compiler Design and Programming Language Theory", "Elena Petrova", 2020, "Clarion University Press", "English",
         "Introduces lexical analysis, parsing, abstract syntax trees, type systems, intermediate representations, and code generation optimizations.",
         "compilers parsing type-systems interpreters ast languages"),
        ("Web Application Engineering with Python", "Siddharth Joshi", 2024, "Harbor Computing Press", "English",
         "End-to-end engineering of APIs, authentication, caching, background workers, automated integration testing, and cloud deployment using Python.",
         "python web-development api rest backend deployment testing"),
        ("Cloud-Native DevOps and Continuous Delivery", "Nadia Al-Mansoor", 2023, "Northbridge Technical", "English",
         "Covers Git workflows, CI/CD pipelines, Docker containers, infrastructure as code, monitoring, and site reliability engineering practices.",
         "devops ci-cd docker kubernetes sre automation git"),
        ("Human-Computer Interaction and UX Engineering", "Kavita Menon", 2022, "DesignLogic Academic", "English",
         "Bridges usability heuristics, accessibility standards, information architecture, prototyping, and empirical user testing for digital products.",
         "hci ux ui-design accessibility usability prototyping research"),
        ("Parallel Computing and GPU Programming", "Arjun Malhotra", 2023, "Clarion University Press", "English",
         "Examines multi-core threading, SIMD vectorization, CUDA memory hierarchies, profiling bottlenecks, and scientific high-performance computing.",
         "parallel-computing gpu cuda hpc multithreading performance"),
        ("Graph Theory for Computer Scientists", "Tessa Lindholm", 2021, "Meridian Academic Press", "English",
         "Applies shortest paths, network flows, spanning trees, graph coloring, matching, and spectral methods to real computing problems.",
         "graphs network-flow shortest-path discrete-math optimization algorithms"),
        ("Software Testing, Quality Assurance, and Reliability", "Harish Verma", 2022, "Harbor Computing Press", "English",
         "Teaches unit testing, property-based testing, mutation testing, mocking, regression suites, and defect prevention in agile teams.",
         "testing qa pytest reliability automation agile verification"),
        ("Embedded Linux and IoT Systems Engineering", "Ritesh Patil", 2024, "Sentinel Academic", "English",
         "Guides readers through cross-compilation, device drivers, MQTT messaging, edge telemetry, low-power firmware, and secure OTA updates.",
         "iot embedded-linux mqtt edge-computing firmware sensors"),
    ],
    "Artificial Intelligence & ML": [
        ("Foundations of Machine Learning with Scikit-Learn", "Dr. Meera Iyer", 2024, "NeuralPath Press", "English",
         "Hands-on introduction to supervised and unsupervised learning, feature engineering, regularization, cross-validation, pipelines, and model evaluation.",
         "machine-learning scikit-learn regression classification clustering feature-engineering"),
        ("Deep Learning and Neural Network Architectures", "Aarav Sethi", 2024, "NeuralPath Press", "English",
         "Covers backpropagation, convolutional networks, residual blocks, recurrent models, normalization layers, and regularization strategies for deep nets.",
         "deep-learning neural-networks backpropagation cnn rnn pytorch optimization"),
        ("Natural Language Processing and Text Mining", "Shruti Chawla", 2023, "Meridian Academic Press", "English",
         "Detailed treatment of tokenization, TF-IDF vectorization, word embeddings, topic modeling, sequence labeling, and transformer encoders.",
         "nlp text-mining tf-idf embeddings cosine-similarity transformers sentiment"),
        ("Recommender Systems: Algorithms and Evaluation", "Nikhil Bhatia", 2024, "NeuralPath Press", "English",
         "Explores content-based filtering, collaborative filtering, matrix factorization, cold-start handling, diversity, and offline ranking metrics like Precision@K.",
         "recommender-systems collaborative-filtering content-based tf-idf cosine-similarity ranking"),
        ("Computer Vision and Visual Recognition", "Claire Beaumont", 2023, "Northbridge Technical", "English",
         "From image filtering and edge detection to object detection, semantic segmentation, vision transformers, and visual representation learning.",
         "computer-vision image-processing object-detection segmentation cnn"),
        ("Transformer Models and Representation Learning", "Devansh Kapoor", 2024, "NeuralPath Press", "English",
         "Explains self-attention, positional encoding, pretraining objectives, fine-tuning strategies, distillation, and efficient inference techniques.",
         "transformers attention representation-learning fine-tuning nlp"),
        ("Reinforcement Learning: Theory and Control", "Samuel Park", 2022, "Clarion University Press", "English",
         "Covers Markov decision processes, dynamic programming, Q-learning, policy gradients, actor-critic methods, and exploration-exploitation tradeoffs.",
         "reinforcement-learning mdp q-learning policy-gradient control agents"),
        ("Responsible AI, Fairness, and Model Governance", "Neha Kulkarni", 2024, "Sentinel Academic", "English",
         "Addresses algorithmic bias, explainability, SHAP and LIME interpretations, privacy-preserving learning, documentation, and ethical deployment.",
         "ai-ethics fairness explainability governance bias privacy interpretability"),
        ("Feature Engineering for Tabular Data", "Raghavendra Singh", 2022, "Harbor Computing Press", "English",
         "Practical strategies for encoding categoricals, scaling, handling missing data, temporal features, leakage prevention, and target encoding.",
         "feature-engineering tabular-data preprocessing leakage pipelines ml"),
        ("Applied Time Series Forecasting with ML", "Hannah Lindqvist", 2023, "Meridian Academic Press", "English",
         "Combines classical ARIMA and exponential smoothing with gradient boosting, seasonality decomposition, and rolling-origin cross-validation.",
         "time-series forecasting arima seasonality demand-prediction ml"),
        ("Probabilistic Graphical Models and Bayesian AI", "Omar Farooq", 2021, "Clarion University Press", "English",
         "Introduces Bayesian networks, Markov random fields, variational inference, expectation-maximization, and uncertainty quantification.",
         "bayesian probabilistic-models inference uncertainty graphical-models"),
        ("MLOps: Deploying Reliable ML Systems", "Tanvi Gokhale", 2024, "Northbridge Technical", "English",
         "Covers experiment tracking, model registries, drift monitoring, reproducible pipelines, A/B testing, and serving latency optimization.",
         "mlops deployment monitoring pipelines reproducibility drift"),
        ("Graph Neural Networks and Network Intelligence", "Kenji Takahashi", 2023, "NeuralPath Press", "English",
         "Explores message passing, node embeddings, link prediction, knowledge graphs, and molecular property prediction using graph learning.",
         "gnn graph-learning embeddings knowledge-graphs networks"),
        ("Search, Planning, and Classical AI", "Aditi Deshpande", 2021, "Clarion University Press", "English",
         "Studies heuristic search, A*, constraint satisfaction, adversarial game trees, propositional logic, and automated planning.",
         "classical-ai search planning heuristics logic game-trees"),
        ("Speech Processing and Audio Intelligence", "Varun Krishnan", 2023, "Harbor Computing Press", "English",
         "Covers spectrograms, MFCC features, acoustic modeling, speech recognition pipelines, speaker verification, and audio denoising.",
         "speech-processing audio mfcc recognition deep-learning signal"),
    ],
    "Data Science & Statistics": [
        ("Statistical Thinking for Data Scientists", "Dr. Aparna Rao", 2023, "QuantPress Academic", "English",
         "Builds intuition for sampling distributions, confidence intervals, hypothesis testing, p-values, effect sizes, and bootstrap resampling.",
         "statistics hypothesis-testing sampling inference bootstrap data-science"),
        ("Data Visualization and Analytical Storytelling", "Ishaan Mehta", 2024, "DesignLogic Academic", "English",
         "Teaches effective chart selection, visual hierarchy, color accessibility, interactive dashboards with Plotly, and executive communication.",
         "visualization plotly dashboards storytelling charts analytics ux"),
        ("Pandas and NumPy for High-Performance Analytics", "Sonal Agarwal", 2023, "Harbor Computing Press", "English",
         "Practical guide to vectorized computation, groupby aggregations, window functions, joins, memory optimization, and tidy data workflows.",
         "pandas numpy python vectorization data-wrangling analytics"),
        ("Bayesian Data Analysis in Practice", "Lucas Meyer", 2022, "QuantPress Academic", "English",
         "Covers prior specification, conjugate updates, hierarchical modeling, MCMC diagnostics, and posterior predictive checks.",
         "bayesian statistics mcmc priors inference hierarchical"),
        ("Experimental Design and A/B Testing", "Divya Menon", 2024, "QuantPress Academic", "English",
         "Explains randomization, statistical power, sample size planning, multiple hypothesis correction, and causal inference from experiments.",
         "ab-testing experimentation causal-inference power-analysis product-analytics"),
        ("Causal Inference: From Graphs to Decisions", "Rafael Morales", 2023, "Clarion University Press", "English",
         "Studies DAGs, confounding, instrumental variables, difference-in-differences, propensity matching, and heterogeneous treatment effects.",
         "causal-inference dags econometrics matching confounding policy"),
        ("Multivariate Statistical Methods", "Meghna Sengupta", 2021, "QuantPress Academic", "English",
         "Covers PCA, factor analysis, canonical correlation, MANOVA, discriminant analysis, and high-dimensional clustering techniques.",
         "multivariate pca factor-analysis clustering statistics dimensionality"),
        ("Applied Probability and Stochastic Processes", "Kunal Sharma", 2022, "Meridian Academic Press", "English",
         "Introduces conditional probability, random variables, Markov chains, Poisson processes, martingales, and queueing systems.",
         "probability markov-chains stochastic queueing random-variables"),
        ("SQL for Analytics and Business Intelligence", "Farah Siddiqui", 2023, "Northbridge Technical", "English",
         "Master window functions, CTEs, cohort retention queries, funnel metrics, dimensional modeling, and warehouse reporting.",
         "sql analytics bi cohort warehouse dimensional-modeling"),
        ("Data Quality, Wrangling, and Governance", "Gaurav Tiwari", 2022, "Sentinel Academic", "English",
         "Establishes validation checks, schema contracts, deduplication, lineage tracking, and privacy anonymization for analytical datasets.",
         "data-quality governance wrangling validation anonymization etl"),
        ("Survey Methodology and Sampling Theory", "Anjali Mukherjee", 2020, "QuantPress Academic", "English",
         "Details stratified sampling, cluster designs, non-response bias, questionnaire construction, and weighted estimation.",
         "sampling survey-design bias statistics research-methods"),
        ("Geospatial Data Science and Mapping", "Mateo Alvarez", 2023, "Meridian Academic Press", "English",
         "Applies spatial joins, coordinate projections, kriging, clustering, and interactive choropleth visualization to geographic datasets.",
         "geospatial gis mapping spatial-analysis clustering python"),
        ("Survival Analysis and Reliability Modeling", "Shweta Hegde", 2021, "QuantPress Academic", "English",
         "Covers censoring, Kaplan-Meier estimators, Cox proportional hazards, and time-to-event prediction for healthcare and churn.",
         "survival-analysis reliability hazard-model statistics churn"),
        ("Quantitative Risk Analytics and Simulation", "Nitin Bansal", 2023, "QuantPress Academic", "English",
         "Uses Monte Carlo simulation, stress testing, tail risk measures, and sensitivity analysis for engineering and finance.",
         "risk simulation monte-carlo quantitative-analytics finance"),
        ("Text Analytics for Social and Business Research", "Rina Chatterjee", 2024, "Meridian Academic Press", "English",
         "Applies corpus preprocessing, keyword extraction, topic modeling, and comparative content analysis to qualitative datasets.",
         "text-analytics corpus tf-idf topic-modeling qualitative nlp"),
    ],
    "Mathematics": [
        ("Linear Algebra for Science and Machine Learning", "Prof. Arvind Narayanan", 2023, "Euler House Press", "English",
         "Connects vector spaces, eigenvalues, SVD, matrix decompositions, orthogonality, and projections directly to data and ML applications.",
         "linear-algebra matrices eigenvalues svd vectors optimization ml"),
        ("Multivariable Calculus and Vector Analysis", "Claire Novak", 2022, "Euler House Press", "English",
         "Rigorous yet visual presentation of gradients, Jacobians, Hessians, line integrals, divergence, curl, and Stokes theorem.",
         "calculus gradients vectors integrals multivariable differential"),
        ("Discrete Mathematics and Proof Techniques", "Suresh Padmanabhan", 2021, "Meridian Academic Press", "English",
         "Covers logic, induction, set theory, relations, combinatorics, recurrence relations, and elementary number theory.",
         "discrete-math logic proofs combinatorics induction sets"),
        ("Convex Optimization and Variational Methods", "Yuki Watanabe", 2023, "Euler House Press", "English",
         "Studies convex sets, duality, KKT conditions, gradient descent, Newton methods, and proximal algorithms for large-scale problems.",
         "optimization convex duality gradient-descent kkt algorithms"),
        ("Ordinary and Partial Differential Equations", "Dr. Thomas Lind", 2022, "Clarion University Press", "English",
         "Explores Laplace transforms, Fourier series, heat and wave equations, stability theory, and numerical boundary-value solvers.",
         "differential-equations pde ode fourier laplace modeling"),
        ("Numerical Methods and Scientific Computing", "Deepak Kulkarni", 2023, "Northbridge Technical", "English",
         "Covers root finding, interpolation, numerical quadrature, LU factorization, iterative solvers, and floating-point error analysis.",
         "numerical-methods scientific-computing linear-systems error-analysis"),
        ("Abstract Algebra: Groups, Rings, and Fields", "Miriam Cohen", 2020, "Euler House Press", "English",
         "Introduces symmetry groups, homomorphisms, polynomial rings, Galois intuition, and applications to coding theory and cryptography.",
         "abstract-algebra groups rings fields cryptography math"),
        ("Real Analysis and Metric Spaces", "Raghavendra Rao", 2021, "Euler House Press", "English",
         "Deepens rigor in sequences, completeness, compactness, continuity, uniform convergence, and Riemann-Stieltjes integration.",
         "real-analysis topology metric-spaces convergence proofs"),
        ("Number Theory and Modern Ciphers", "Tariq Rahman", 2022, "Sentinel Academic", "English",
         "Explores primes, modular arithmetic, Euler theorem, elliptic curves, and primality testing behind modern public-key encryption.",
         "number-theory primes modular-arithmetic cryptography elliptic-curves"),
        ("Combinatorics and Enumerative Methods", "Pooja Krishnan", 2023, "Euler House Press", "English",
         "Covers generating functions, inclusion-exclusion, Catalan numbers, Ramsey theory, and combinatorial designs.",
         "combinatorics generating-functions counting discrete-math"),
        ("Game Theory and Strategic Mathematics", "Henrik Solberg", 2022, "Meridian Academic Press", "English",
         "Analyzes Nash equilibria, mixed strategies, cooperative games, mechanism design, and auctions with rigorous examples.",
         "game-theory nash-equilibrium auctions strategy economics"),
        ("Operations Research and Linear Programming", "Madhavi Joshi", 2023, "QuantPress Academic", "English",
         "Teaches simplex method, integer programming, transportation models, scheduling, and network optimization.",
         "operations-research linear-programming simplex scheduling optimization"),
        ("Information Theory and Coding", "Zainab Hussein", 2022, "Clarion University Press", "English",
         "Introduces Shannon entropy, mutual information, KL divergence, data compression, and error-correcting codes.",
         "information-theory entropy compression coding kl-divergence"),
        ("Topology and Geometric Intuition", "Jonas Weber", 2021, "Euler House Press", "English",
         "Visual journey through connectedness, homotopy, manifolds, Euler characteristic, and persistent homology.",
         "topology geometry manifolds homology math"),
        ("Mathematical Modeling for Real-World Systems", "Smita Deshmukh", 2024, "Meridian Academic Press", "English",
         "Demonstrates dimensional analysis, epidemic dynamics, population growth, traffic flow, and optimization case studies.",
         "modeling differential-equations simulation systems applied-math"),
    ],
    "Physics & Astronomy": [
        ("Classical Mechanics: From Newton to Lagrange", "Dr. Rajeshwar Nair", 2022, "Orion Scientific", "English",
         "Develops Newtonian dynamics, conservation laws, rigid body motion, oscillations, Lagrangian and Hamiltonian formulations.",
         "classical-mechanics lagrangian hamiltonian dynamics physics"),
        ("Quantum Mechanics: Concepts and Applications", "Eleanor Wright", 2023, "Orion Scientific", "English",
         "Introduces wave-particle duality, Schrödinger equation, operators, spin, entanglement, perturbation theory, and atomic spectra.",
         "quantum-mechanics wavefunctions spin entanglement physics"),
        ("Electromagnetism and Maxwell Equations", "Sandeep Kulkarni", 2021, "Clarion University Press", "English",
         "Covers electrostatics, magnetostatics, induction, electromagnetic waves, waveguides, and radiation physics.",
         "electromagnetism maxwell waves optics physics"),
        ("Thermodynamics and Statistical Physics", "Ingrid Halvorsen", 2022, "Orion Scientific", "English",
         "Connects entropy, heat engines, ensembles, partition functions, phase transitions, and quantum gases.",
         "thermodynamics entropy statistical-mechanics heat physics"),
        ("Modern Astrophysics and Stellar Evolution", "Kabir Sen", 2024, "Orion Scientific", "English",
         "Explores star formation, nucleosynthesis, compact objects, exoplanet detection, galaxies, and observational techniques.",
         "astrophysics astronomy stars galaxies exoplanets cosmos"),
        ("Cosmology: The Expanding Universe", "Fiona Gallagher", 2023, "Orion Scientific", "English",
         "Accessible graduate-ready overview of general relativity basics, cosmic microwave background, dark matter, and inflation.",
         "cosmology relativity dark-matter universe astronomy"),
        ("Optics, Photonics, and Laser Physics", "Manish Tiwari", 2022, "Northbridge Technical", "English",
         "Studies interference, diffraction, polarization, fiber optics, laser resonators, and modern photonic devices.",
         "optics photonics lasers diffraction fibers physics"),
        ("Solid State Physics and Semiconductors", "Kenzo Sato", 2023, "Clarion University Press", "English",
         "Covers crystal lattices, band theory, phonons, superconductivity, and carrier dynamics in silicon electronics.",
         "solid-state semiconductors crystals band-theory electronics"),
        ("Nuclear and Particle Physics Essentials", "Amrita Roy", 2021, "Orion Scientific", "English",
         "Introduces nuclear binding, radioactive decay, detectors, quarks, bosons, and the Standard Model of particles.",
         "nuclear particle-physics standard-model detectors physics"),
        ("Relativity: Special and General Foundations", "David Morales", 2022, "Euler House Press", "English",
         "Explains Lorentz transformations, spacetime diagrams, equivalence principle, black holes, and gravitational waves.",
         "relativity spacetime black-holes gravity einstein"),
        ("Computational Physics with Python", "Neha Sharma", 2024, "Harbor Computing Press", "English",
         "Simulates chaotic pendulums, orbital mechanics, Ising models, and PDE wavefields using NumPy and visualization tools.",
         "computational-physics python simulation numpy numerical"),
        ("Fluid Dynamics and Turbulence", "Martin Richter", 2020, "Clarion University Press", "English",
         "Examines Navier-Stokes equations, boundary layers, vorticity, compressible flow, and atmospheric circulation.",
         "fluid-dynamics turbulence navier-stokes flow physics"),
        ("Acoustics, Vibrations, and Wave Phenomena", "Lakshmi Narain", 2021, "Orion Scientific", "English",
         "Covers harmonic oscillators, resonance, normal modes, standing waves, ultrasound, and architectural acoustics.",
         "acoustics waves vibration resonance physics"),
        ("Biophysics: Physics of Living Systems", "Dr. Chloe Park", 2023, "Orion Scientific", "English",
         "Applies diffusion, molecular motors, membrane potentials, and polymer mechanics to cellular biology.",
         "biophysics diffusion membranes biology thermodynamics"),
        ("History of Physical Discoveries", "Rohan Bannerjee", 2022, "Heritage Academic", "English",
         "Traces experimental breakthroughs from Galileo and Faraday to quantum computing and gravitational observatories.",
         "history-of-science physics experiments discoveries astronomy"),
    ],
    "Electrical & Electronics": [
        ("Electric Circuits and Network Analysis", "Prof. Mahesh Iyer", 2022, "VoltPress Academic", "English",
         "Covers Ohm and Kirchhoff laws, Thevenin equivalents, phasors, resonance, transient response, and two-port networks.",
         "circuits network-analysis ac-dc phasors electrical"),
        ("Analog Electronics and Operational Amplifiers", "Suhani Patel", 2023, "VoltPress Academic", "English",
         "Practical study of diodes, BJTs, MOSFETs, feedback amplifiers, active filters, oscillators, and PCB noise mitigation.",
         "analog electronics mosfet op-amp filters amplifiers"),
        ("Digital Logic Design and Computer Organization", "Vivek Deshpande", 2023, "VoltPress Academic", "English",
         "Teaches Boolean algebra, Karnaugh maps, state machines, ALUs, pipelining, caches, and Verilog hardware description.",
         "digital-logic verilog fpga computer-architecture gates"),
        ("Signals, Systems, and Fourier Analysis", "Anirudh Menon", 2022, "Northbridge Technical", "English",
         "Unifies convolution, Laplace, Fourier, and Z-transforms for continuous and discrete-time system analysis.",
         "signals-systems fourier z-transform convolution dsp"),
        ("Digital Signal Processing Applications", "Ritu Sharma", 2024, "VoltPress Academic", "English",
         "Covers sampling theorem, FFT algorithms, FIR and IIR filter design, spectral estimation, and audio processing.",
         "dsp fft filters sampling signal-processing"),
        ("Microcontrollers and Embedded Systems Design", "Kiran Rao", 2023, "Harbor Computing Press", "English",
         "Hands-on ARM Cortex architecture, GPIO, ADC, PWM, SPI/I2C buses, interrupts, and real-time firmware debugging.",
         "microcontrollers embedded arm firmware iot sensors"),
        ("Control Systems Engineering", "Stefan Muller", 2022, "Clarion University Press", "English",
         "Studies transfer functions, PID controllers, root locus, Bode plots, Nyquist stability, and state-space control.",
         "control-systems pid feedback stability state-space"),
        ("Wireless Communications and 5G Networks", "Ayesha Khan", 2024, "Northbridge Technical", "English",
         "Explores modulation, MIMO, OFDM, fading channels, error correction, antenna arrays, and cellular architectures.",
         "wireless 5g communications ofdm mimo modulation"),
        ("Power Systems and Smart Grid Engineering", "Rajiv Kulkarni", 2023, "VoltPress Academic", "English",
         "Covers generation, transmission, load flow, fault analysis, power electronics, and renewable grid integration.",
         "power-systems smart-grid renewables transformers energy"),
        ("VLSI Design and CMOS Circuits", "Bhavna Nair", 2022, "VoltPress Academic", "English",
         "Introduces transistor sizing, timing closure, static power, layout verification, and ASIC fabrication flows.",
         "vlsi cmos semiconductors asic digital-design"),
        ("Sensors, Instrumentation, and Measurement", "Arunabh Ghosh", 2021, "VoltPress Academic", "English",
         "Explains transducers, strain gauges, signal conditioning, calibration, uncertainty budgets, and industrial telemetry.",
         "sensors instrumentation measurement calibration telemetry"),
        ("Power Electronics and Motor Drives", "Prashant Verma", 2023, "VoltPress Academic", "English",
         "Analyzes buck-boost converters, inverters, PWM switching, thermal management, and electric vehicle drive control.",
         "power-electronics converters inverters ev motor-drives"),
        ("Antenna Theory and RF Engineering", "Nadia Kowalski", 2021, "Northbridge Technical", "English",
         "Covers impedance matching, Smith charts, microstrip patches, phased arrays, and microwave measurement tools.",
         "rf antennas microwave smith-chart wireless"),
        ("PCB Layout and Hardware Prototyping", "Harshvardhan Joshi", 2024, "Harbor Computing Press", "English",
         "Guides beginners through schematic capture, stackups, grounding, EMC compliance, soldering, and bring-up testing.",
         "pcb hardware prototyping emc schematic electronics"),
        ("Biomedical Electronics and Wearables", "Shreya Banerjee", 2023, "VoltPress Academic", "English",
         "Explores ECG/EEG front-ends, low-power wireless biosensors, safety standards, and signal artifact removal.",
         "biomedical sensors wearables ecg electronics"),
    ],
    "Mechanical Engineering": [
        ("Engineering Thermodynamics and Heat Cycles", "Prof. Ashok Kulkarni", 2022, "ForgePress Academic", "English",
         "Analyzes energy balance, Rankine, Brayton, and refrigeration cycles, psychrometrics, and exergy efficiency.",
         "thermodynamics heat-cycles energy entropy mechanical"),
        ("Strength of Materials and Structural Mechanics", "Neha Deshmukh", 2023, "ForgePress Academic", "English",
         "Covers stress, strain, torsion, bending moments, deflection, buckling, fatigue, and Mohr circle analysis.",
         "mechanics materials stress bending structural fatigue"),
        ("Fluid Mechanics and Hydraulic Machines", "Sagar Patil", 2022, "ForgePress Academic", "English",
         "Teaches hydrostatics, Bernoulli principle, pipe flow, drag, lift, pumps, and turbine performance.",
         "fluid-mechanics hydraulics pumps turbines flow"),
        ("Heat and Mass Transfer Fundamentals", "Elena Georgiou", 2021, "Clarion University Press", "English",
         "Explores conduction, convection, radiation, heat exchangers, fins, boiling, and diffusion processes.",
         "heat-transfer conduction convection radiation exchangers"),
        ("CAD/CAM and Parametric Solid Modeling", "Rohan Joshi", 2024, "ForgePress Academic", "English",
         "Practical engineering drawings, GD&T tolerances, assembly constraints, toolpath planning, and CNC workflows.",
         "cad cam modeling gdt cnc manufacturing"),
        ("Finite Element Analysis for Engineers", "Vikram Bhat", 2023, "Northbridge Technical", "English",
         "Introduces meshing, stiffness matrices, structural and thermal simulations, convergence checks, and validation.",
         "fea simulation meshing stress-analysis computational"),
        ("Robotics Kinematics and Automation", "Aisha Siddiqui", 2024, "ForgePress Academic", "English",
         "Covers homogeneous transforms, forward and inverse kinematics, Jacobians, trajectory planning, and grippers.",
         "robotics kinematics automation actuators mechatronics"),
        ("Materials Science and Metallurgy", "Pradeep Nair", 2022, "ForgePress Academic", "English",
         "Studies crystal structures, phase diagrams, steel heat treatment, polymers, composites, and corrosion resistance.",
         "materials metallurgy composites polymers heat-treatment"),
        ("Manufacturing Processes and Industry 4.0", "Gopal Verma", 2023, "ForgePress Academic", "English",
         "Covers casting, machining, welding, additive manufacturing, 3D printing, metrology, and smart factory sensors.",
         "manufacturing 3d-printing machining industry4 quality"),
        ("Machine Design and Mechanical Components", "Kalyani Rao", 2022, "ForgePress Academic", "English",
         "Designs shafts, gears, bearings, springs, clutches, and fasteners under static and cyclic loading.",
         "machine-design gears bearings shafts design"),
        ("Automotive Systems and Electric Vehicles", "Sameer Khan", 2024, "ForgePress Academic", "English",
         "Compares internal combustion powertrains with battery packs, thermal management, suspension, and regenerative braking.",
         "automotive ev batteries powertrain suspension"),
        ("Mechanical Vibrations and Acoustics", "Tomasz Nowak", 2021, "Clarion University Press", "English",
         "Analyzes single- and multi-degree systems, damping, resonance isolation, balancing, and modal testing.",
         "vibrations damping modal resonance mechanical"),
        ("Mechatronics and System Integration", "Ritika Verma", 2023, "Harbor Computing Press", "English",
         "Unites actuators, encoders, PLC controllers, sensors, and embedded software for automated machines.",
         "mechatronics plc sensors automation control"),
        ("Aerospace Propulsion and Aerodynamics", "Arjun Khanna", 2022, "Orion Scientific", "English",
         "Covers airfoil theory, compressibility, jet engines, rocket nozzles, and stability fundamentals.",
         "aerodynamics propulsion rockets aerospace fluids"),
        ("Lean Production and Industrial Engineering", "Meenal Gupta", 2023, "QuantPress Academic", "English",
         "Applies Kaizen, value stream mapping, inventory theory, ergonomics, and quality control charts.",
         "industrial-engineering lean quality inventory operations"),
    ],
    "Business & Economics": [
        ("Principles of Microeconomics and Market Design", "Dr. Nandini Rao", 2023, "Summit Economics Press", "English",
         "Examines supply and demand, elasticity, consumer choice, market structures, externalities, and welfare economics.",
         "microeconomics markets pricing elasticity welfare economics"),
        ("Macroeconomics, Growth, and Monetary Policy", "Julian Brooks", 2024, "Summit Economics Press", "English",
         "Covers GDP accounting, inflation, central banking, interest rates, fiscal stimulus, and international trade balances.",
         "macroeconomics inflation monetary-policy fiscal gdp trade"),
        ("Corporate Finance and Valuation", "Siddharth Kapoor", 2023, "Summit Economics Press", "English",
         "Explores discounted cash flows, cost of capital, capital structure, dividends, and financial statement analysis.",
         "finance valuation dcf corporate-finance investing"),
        ("Econometrics and Applied Economic Modeling", "Laura Kim", 2022, "QuantPress Academic", "English",
         "Connects OLS regression, panel data, instrumental variables, and time-series tests to real policy datasets.",
         "econometrics regression panel-data causal economics"),
        ("Entrepreneurship and Venture Building", "Raghav Malhotra", 2024, "Harbor Business Press", "English",
         "Guides founders through customer discovery, unit economics, MVP validation, fundraising, and scaling teams.",
         "entrepreneurship startup mvp business-model fundraising"),
        ("Strategic Management and Competitive Advantage", "Claire Henderson", 2023, "Summit Economics Press", "English",
         "Analyzes industry forces, differentiation, platform economics, mergers, and global strategic execution.",
         "strategy management competition business leadership"),
        ("Marketing Analytics and Consumer Behavior", "Pallavi Deshpande", 2024, "DesignLogic Academic", "English",
         "Covers segmentation, customer lifetime value, pricing psychology, digital attribution, and brand positioning.",
         "marketing analytics consumer-behavior segmentation branding"),
        ("Supply Chain and Operations Analytics", "Vikram Menon", 2023, "QuantPress Academic", "English",
         "Studies demand forecasting, inventory policies, logistics routing, sourcing resilience, and warehouse optimization.",
         "supply-chain operations logistics inventory forecasting"),
        ("Financial Accounting and Reporting Essentials", "Ananya Kulkarni", 2022, "Summit Economics Press", "English",
         "Demystifies balance sheets, income statements, cash flows, ratios, audits, and revenue recognition.",
         "accounting financial-statements audit ratios finance"),
        ("Behavioral Economics and Decision Science", "Daniel Weber", 2023, "MindScape Press", "English",
         "Explores cognitive biases, prospect theory, nudges, intertemporal choice, and policy applications.",
         "behavioral-economics biases nudges decision-making psychology"),
        ("Digital Economy and Platform Strategy", "Tanya Sharma", 2024, "Harbor Business Press", "English",
         "Studies network effects, two-sided markets, SaaS metrics, fintech ecosystems, and competition regulation.",
         "digital-economy platforms saas fintech network-effects"),
        ("Project Management for Technology Teams", "Ramesh Nair", 2022, "Harbor Computing Press", "English",
         "Balances Agile, Scrum, Kanban, risk registers, stakeholder alignment, and delivery estimation.",
         "project-management agile scrum kanban delivery leadership"),
        ("International Trade and Development Economics", "Sofia Alvarez", 2021, "Summit Economics Press", "English",
         "Covers comparative advantage, tariffs, exchange rates, emerging markets, poverty alleviation, and institutions.",
         "trade development global-economics tariffs currency"),
        ("Business Ethics and Sustainable Governance", "Karan Bhat", 2023, "Sentinel Academic", "English",
         "Examines ESG reporting, corporate responsibility, stakeholder theory, compliance, and ethical leadership.",
         "ethics governance esg sustainability corporate"),
        ("Personal Finance and Quantitative Investing", "Meera Sethi", 2024, "Summit Economics Press", "English",
         "Teaches compounding, diversification, index funds, tax planning, behavioral traps, and risk tolerance.",
         "investing personal-finance portfolios diversification risk"),
    ],
    "Psychology & Cognitive Science": [
        ("Introduction to Cognitive Psychology", "Dr. Kavita Rao", 2023, "MindScape Press", "English",
         "Covers perception, attention, working memory, long-term encoding, language processing, and problem solving.",
         "cognitive-psychology memory attention perception learning"),
        ("Behavioral Neuroscience and Brain Systems", "Marcus Chen", 2022, "MindScape Press", "English",
         "Explores neurons, synapses, neurotransmitters, sleep, emotion circuits, plasticity, and neuroimaging.",
         "neuroscience brain plasticity sleep memory biology"),
        ("Social Psychology: Groups, Identity, and Influence", "Riya Kapoor", 2023, "MindScape Press", "English",
         "Examines conformity, persuasion, stereotypes, empathy, cooperation, and group decision dynamics.",
         "social-psychology influence groups empathy behavior"),
        ("Developmental Psychology Across the Lifespan", "Anna Kowalska", 2021, "MindScape Press", "English",
         "Traces cognitive, emotional, and social development from early childhood attachment through adulthood.",
         "development attachment lifespan childhood psychology"),
        ("Decision-Making, Judgment, and Heuristics", "Siddhant Kulkarni", 2024, "MindScape Press", "English",
         "Synthesizes dual-process theory, uncertainty reasoning, framing effects, calibration, and debiasing tools.",
         "decision-making heuristics biases judgment reasoning"),
        ("Positive Psychology and Academic Resilience", "Sneha Iyer", 2023, "MindScape Press", "English",
         "Evidence-based strategies for motivation, habit formation, stress management, flow states, and growth mindset.",
         "resilience habits motivation wellbeing focus"),
        ("Research Methods in Psychology", "Owen Hughes", 2022, "QuantPress Academic", "English",
         "Covers experimental design, psychometrics, reliability, validity, replication crisis, and research ethics.",
         "research-methods psychometrics ethics experiments statistics"),
        ("Clinical Foundations and Mental Health Literacy", "Dr. Pooja Menon", 2023, "MindScape Press", "English",
         "Overview of stress disorders, depression, anxiety, cognitive-behavioral frameworks, and supportive communities.",
         "mental-health cbt clinical wellbeing psychology"),
        ("Educational Psychology and Effective Learning", "Nikhil Joshi", 2024, "MindScape Press", "English",
         "Applies spaced repetition, retrieval practice, interleaving, metacognition, and feedback to student learning.",
         "learning education memory metacognition study-skills"),
        ("Human Memory: Encoding, Retrieval, and Forgetting", "Beatrice Laurent", 2021, "MindScape Press", "English",
         "Deep look at episodic and semantic memory, false memories, consolidation, and mnemonic architectures.",
         "memory retrieval forgetting neuroscience cognition"),
        ("Psycholinguistics and Language Acquisition", "Amir Hassan", 2022, "MindScape Press", "English",
         "Studies speech perception, syntax processing, bilingualism, reading comprehension, and semantic networks.",
         "psycholinguistics language bilingualism reading cognition"),
        ("Organizational Psychology and Team Dynamics", "Tara Deshmukh", 2023, "Harbor Business Press", "English",
         "Explores psychological safety, leadership styles, burnout prevention, feedback culture, and workplace motivation.",
         "organizational leadership teams safety culture"),
        ("Perception, Sensation, and Attention", "Gavin Reid", 2020, "MindScape Press", "English",
         "Explains visual pathways, auditory illusions, multisensory integration, and selective attention bottlenecks.",
         "perception vision attention sensation neuroscience"),
        ("Emotion Science and Self-Regulation", "Nandini Bose", 2024, "MindScape Press", "English",
         "Connects appraisal theory, affective neuroscience, mindfulness research, and constructive conflict regulation.",
         "emotion self-regulation mindfulness psychology"),
        ("Consciousness and Philosophy of Mind", "Helena Berg", 2022, "Heritage Academic", "English",
         "Examines theories of subjective experience, attention schemas, embodied cognition, and AI consciousness debates.",
         "consciousness philosophy-of-mind cognition ai"),
    ],
    "Literature & World Fiction": [
        ("The Quiet Cartographer", "Ananya Chatterjee", 2023, "Banyan Tree Fiction", "English",
         "A literary novel following a mapmaker restoring vanishing coastal towns while piecing together her grandfather's letters.",
         "fiction literary memory coastal family novel"),
        ("Glass Harbors of Monsoon", "Arvind Subramanian", 2022, "Banyan Tree Fiction", "English",
         "Interwoven stories set in a bustling port city exploring friendship, ambition, migration, and quiet reinvention.",
         "fiction short-stories port migration friendship"),
        ("Echoes from the Observatory", "Clara Lind", 2024, "Meridian Fiction", "English",
         "Speculative novel about an astronomer and a linguist deciphering archival radio signals across three generations.",
         "sci-fi speculative astronomy mystery novel"),
        ("The Library of Unfinished Things", "Rohan Kulkarni", 2023, "Banyan Tree Fiction", "English",
         "Charming tale of a university caretaker who discovers marginalia connecting decades of curious students and forgotten books.",
         "fiction books library university warmth novel"),
        ("Letters Across the Deccan", "Farhana Begum", 2021, "Heritage Literary", "English",
         "Historical fiction illuminating scholars, weavers, and travelers navigating changing empires through intimate correspondence.",
         "historical-fiction letters culture heritage novel"),
        ("Clockwork Orchard", "Julian Ortiz", 2022, "Meridian Fiction", "English",
         "Inventive fable blending botany, mechanical wonder, and environmental stewardship in a walled hillside valley.",
         "fiction fable ecology speculative imagination"),
        ("Notes on Small Mornings", "Meera Nair", 2023, "Banyan Tree Fiction", "English",
         "Collection of reflective essays on city walks, train journeys, reading habits, music, and everyday attention.",
         "essays memoir reflective travel reading"),
        ("The Silver Loom", "Sadhana Joshi", 2020, "Heritage Literary", "English",
         "Multi-generational saga tracing silk artisans adapting traditional crafts to modern global commerce.",
         "fiction saga craft family culture"),
        ("Paper Lanterns in Winter", "Kenji Mori", 2022, "Pacific Literary", "English",
         "Subtle, lyrical story about an architect returning to a snowy mountain village to restore an old wooden cinema.",
         "fiction lyrical architecture village nostalgia"),
        ("Signal and Silence", "Devon Brooks", 2024, "Meridian Fiction", "English",
         "Thoughtful near-future thriller examining algorithmic curation, civic memory, and human connection.",
         "sci-fi thriller technology society future"),
        ("Myth and Modernity: Retold Tales", "Kavya Rao", 2021, "Banyan Tree Fiction", "English",
         "Fresh literary reinterpretations of classic folklore emphasizing wit, moral ambiguity, and community resilience.",
         "folklore mythology retelling literary fiction"),
        ("The Botanical Detective", "Iris Holloway", 2023, "Meridian Fiction", "English",
         "Cozy mystery in which a retired herbarium curator solves museum thefts using pollen, ink, and historical ledgers.",
         "mystery botanical museum detective cozy"),
        ("Anthology of Contemporary Indian Poetry", "Various Authors", 2023, "Heritage Literary", "English",
         "Curated voices writing about cities, monsoon seasons, science, memory, and belonging in contemporary verse.",
         "poetry anthology literature culture modern"),
        ("Travelers of the Spice Coast", "Nikhil Varma", 2022, "Heritage Literary", "English",
         "Atmospheric novel chronicling medieval navigators, astronomers, and storytellers across maritime trade routes.",
         "historical-fiction maritime travel history"),
        ("Small Universes: Science Fiction Stories", "Various Authors", 2024, "Meridian Fiction", "English",
         "Twelve short stories imagining ethical AI companions, lunar libraries, climate cities, and deep-time archives.",
         "sci-fi anthology short-stories future ai"),
    ],
    "History & Philosophy": [
        ("A Concise History of World Civilizations", "Dr. Raghavendra Menon", 2022, "Heritage Academic", "English",
         "Balanced survey of Mesopotamia, Indus Valley, Mediterranean empires, Silk Road exchanges, and modern global history.",
         "world-history civilizations empires trade culture"),
        ("Philosophy of Science and Scientific Method", "Martin Halvorsen", 2023, "Heritage Academic", "English",
         "Explores induction, falsification, paradigm shifts, realism, reproducibility, and the social context of discovery.",
         "philosophy-of-science epistemology logic method history"),
        ("Indian History: Trade, Science, and Ideas", "Aditi Kulkarni", 2023, "Heritage Academic", "English",
         "Chronicles mathematical astronomy, maritime guilds, university traditions, architecture, and intellectual debates.",
         "indian-history science culture architecture trade"),
        ("Ethics in the Age of Technology", "Grace Osei", 2024, "Sentinel Academic", "English",
         "Examines utilitarianism, virtue ethics, rights, privacy, automation, and civic responsibility in digital societies.",
         "ethics technology philosophy ai privacy society"),
        ("Critical Thinking and Formal Logic", "Prof. Vivek Rao", 2022, "Euler House Press", "English",
         "Teaches argument mapping, deductive validity, informal fallacies, Bayesian reasoning, and clear analytical writing.",
         "logic critical-thinking reasoning rhetoric philosophy"),
        ("History of Computing: Abacus to AI", "Samira Patel", 2024, "Heritage Academic", "English",
         "Engaging narrative spanning mechanical calculators, Babbage, Turing, transistors, the Internet, and modern ML.",
         "history-of-computing turing internet ai technology"),
        ("Political Thought and Constitutional Foundations", "Arthur Davies", 2021, "Heritage Academic", "English",
         "Introduces classical and modern political philosophy covering justice, representation, liberty, and institutions.",
         "political-philosophy justice democracy institutions history"),
        ("The Silk Road: Networks of Exchange", "Leila Haddad", 2022, "Heritage Academic", "English",
         "Studies caravans, textiles, paper-making, astronomy, languages, and cultural diffusion across Eurasia.",
         "silk-road trade history culture networks"),
        ("Stoicism and Practical Ancient Philosophy", "Marcus Lind", 2023, "Heritage Academic", "English",
         "Accessible comparison of Greek, Roman, and Asian philosophical traditions on equanimity, duty, and good living.",
         "stoicism philosophy ancient wisdom ethics"),
        ("Modern World History: 1900 to Present", "Neha Sen", 2023, "Heritage Academic", "English",
         "Covers decolonization, global institutions, scientific revolutions, economic transformations, and environmental treaties.",
         "modern-history 20th-century geopolitics society"),
        ("Environmental History of Cities", "Carlos Mendez", 2022, "GreenLeaf Academic", "English",
         "Explores how water systems, sanitation, energy transitions, and urban parks shaped great historical cities.",
         "urban-history environment cities water infrastructure"),
        ("History of Medicine and Public Health", "Dr. Ruth Klein", 2021, "Heritage Academic", "English",
         "Follows germ theory, vaccines, epidemiology, sanitation engineering, and global health collaborations.",
         "medicine public-health history science epidemiology"),
        ("Epistemology: What Can We Know?", "Siddharth Bose", 2022, "Heritage Academic", "English",
         "Surveys skepticism, justification, perception, testimony, scientific evidence, and information literacy.",
         "epistemology knowledge philosophy truth skepticism"),
        ("Rhetoric, Writing, and Academic Argumentation", "Hannah Price", 2023, "Heritage Academic", "English",
         "Strengthens thesis crafting, literature reviews, citation integrity, persuasive structure, and clarity.",
         "writing rhetoric academic research argumentation"),
        ("Histories of Art and Visual Culture", "Priyanka Nair", 2022, "DesignLogic Academic", "English",
         "Connects sculpture, painting, typography, cinema, and digital design across global historical movements.",
         "art-history visual-culture design aesthetics"),
    ],
    "Environmental Science": [
        ("Climate Science and Earth Systems", "Dr. Meenal Joshi", 2024, "GreenLeaf Academic", "English",
         "Covers radiative forcing, carbon cycles, ocean-atmosphere coupling, climate modeling, and regional impacts.",
         "climate earth-science carbon modeling environment"),
        ("Renewable Energy Engineering and Storage", "Rohan Verma", 2024, "GreenLeaf Academic", "English",
         "Examines solar photovoltaics, wind turbines, battery chemistries, green hydrogen, and grid-scale storage.",
         "renewable-energy solar wind batteries hydrogen climate"),
        ("Ecology and Biodiversity Conservation", "Maya Subramanian", 2023, "GreenLeaf Academic", "English",
         "Studies ecosystems, food webs, habitat corridors, endangered species recovery, and community conservation.",
         "ecology biodiversity conservation ecosystems biology"),
        ("Sustainable Urban Planning and Green Cities", "Lucas Berg", 2023, "GreenLeaf Academic", "English",
         "Explores transit-oriented design, passive cooling, urban forestry, circular waste systems, and civic equity.",
         "urban-planning sustainability cities transit green-design"),
        ("Water Resources and Hydrology", "Deepa Kulkarni", 2022, "GreenLeaf Academic", "English",
         "Covers watersheds, groundwater recharge, flood forecasting, wastewater treatment, and water policy.",
         "water hydrology watersheds floods treatment sustainability"),
        ("Circular Economy and Life-Cycle Assessment", "Sophia Muller", 2024, "GreenLeaf Academic", "English",
         "Teaches cradle-to-cradle product design, recycling economics, material footprints, and LCA quantitative tools.",
         "circular-economy lca recycling sustainability design"),
        ("Soil Science and Regenerative Agriculture", "Harish Patil", 2022, "GreenLeaf Academic", "English",
         "Connects soil microbiomes, composting, drip irrigation, agroforestry, and resilient food systems.",
         "soil agriculture food-systems ecology regenerative"),
        ("Air Quality Monitoring and Atmospheric Chemistry", "Anil Deshmukh", 2023, "GreenLeaf Academic", "English",
         "Analyzes particulate matter, ozone formation, sensor networks, emission inventories, and health impacts.",
         "air-quality atmosphere chemistry sensors pollution"),
        ("Environmental Economics and Carbon Policy", "Nadia Rahman", 2023, "Summit Economics Press", "English",
         "Evaluates carbon pricing, cap-and-trade, green subsidies, cost-benefit analysis, and climate finance.",
         "environmental-economics carbon-policy climate finance"),
        ("Marine Biology and Ocean Conservation", "Elena Navarro", 2022, "GreenLeaf Academic", "English",
         "Explores coral reefs, pelagic ecosystems, ocean acidification, sustainable fisheries, and coastal protection.",
         "marine oceans coral fisheries conservation"),
        ("Remote Sensing and GIS for Ecology", "Karthik Nair", 2024, "Meridian Academic Press", "English",
         "Applies satellite imagery, NDVI indices, deforestation tracking, and spatial classification to Earth monitoring.",
         "remote-sensing gis satellite ecology python"),
        ("Disaster Risk Reduction and Resilience", "Ritu Menon", 2023, "GreenLeaf Academic", "English",
         "Covers early-warning systems, seismic retrofitting, heatwave action plans, and community preparedness.",
         "resilience disaster-risk climate adaptation safety"),
        ("Green Chemistry and Sustainable Materials", "Dr. Amit Roy", 2022, "GreenLeaf Academic", "English",
         "Introduces bio-based polymers, non-toxic solvents, catalysis efficiency, and waste-minimizing synthesis.",
         "green-chemistry materials polymers sustainability"),
        ("Environmental Data Science with Python", "Tara Sen", 2024, "Harbor Computing Press", "English",
         "Demonstrates analyzing weather archives, sensor anomalies, emissions trends, and spatial maps using Python.",
         "environmental-data python climate analytics timeseries"),
        ("Forestry, Carbon Sinks, and Restoration", "Kabir Joshi", 2021, "GreenLeaf Academic", "English",
         "Studies native reforestation, wildfire management, agroecology, and long-term carbon sequestration measurement.",
         "forestry restoration carbon ecology climate"),
    ],
}

# Department -> strong and secondary category affinities for realistic, INDEPENDENT interaction generation
DEPT_AFFINITIES: dict[str, tuple[list[str], list[str]]] = {
    "Computer Science": (
        ["Computer Science", "Artificial Intelligence & ML"],
        ["Data Science & Statistics", "Mathematics", "History & Philosophy"],
    ),
    "Data Science & AI": (
        ["Artificial Intelligence & ML", "Data Science & Statistics"],
        ["Computer Science", "Mathematics", "Business & Economics"],
    ),
    "Electronics & Comm.": (
        ["Electrical & Electronics", "Computer Science"],
        ["Physics & Astronomy", "Mathematics", "Artificial Intelligence & ML"],
    ),
    "Mechanical Engg.": (
        ["Mechanical Engineering", "Physics & Astronomy"],
        ["Electrical & Electronics", "Environmental Science", "Mathematics"],
    ),
    "Mathematics": (
        ["Mathematics", "Data Science & Statistics"],
        ["Physics & Astronomy", "Computer Science", "Business & Economics"],
    ),
    "Physics": (
        ["Physics & Astronomy", "Mathematics"],
        ["Environmental Science", "Electrical & Electronics", "History & Philosophy"],
    ),
    "Economics & Business": (
        ["Business & Economics", "Data Science & Statistics"],
        ["Psychology & Cognitive Science", "History & Philosophy", "Environmental Science"],
    ),
    "Psychology": (
        ["Psychology & Cognitive Science", "Literature & World Fiction"],
        ["History & Philosophy", "Data Science & Statistics", "Business & Economics"],
    ),
}

FIRST_NAMES = [
    "Aarav", "Aditi", "Ananya", "Arjun", "Bhavna", "Chirag", "Deepa", "Devansh",
    "Divya", "Esha", "Farhan", "Gaurav", "Harsh", "Ishaan", "Janhavi", "Kabir",
    "Kavya", "Kiran", "Lakshmi", "Manish", "Meera", "Mihir", "Nandini", "Neha",
    "Nikhil", "Omkar", "Pallavi", "Pooja", "Pranav", "Priya", "Raghav", "Rhea",
    "Ritesh", "Rohan", "Roshni", "Sagar", "Sanya", "Shreya", "Siddharth", "Sneha",
    "Sonal", "Tanvi", "Tarun", "Utkarsh", "Varun", "Vidya", "Vikram", "Yash",
    "Zoya", "Aisha", "Amrit", "Chaitanya", "Darshan", "Gitanjali", "Hitesh", "Ira",
    "Karthik", "Krithi", "Madhav", "Nitin", "Ojas", "Parth", "Qasim", "Radhika",
    "Samar", "Swati", "Tejas", "Urvi", "Vaibhav", "Yamini", "Atharv", "Bhumika",
    "Dhairya", "Ekta", "Falak", "Harini", "Jayesh", "Komal", "Lokesh", "Muskan",
]

LAST_NAMES = [
    "Sharma", "Kulkarni", "Nair", "Deshmukh", "Patel", "Menon", "Joshi", "Rao",
    "Verma", "Banerjee", "Iyer", "Chatterjee", "Kapoor", "Bhatia", "Gupta", "Mehta",
    "Subramanian", "Bose", "Malhotra", "Sengupta", "Tiwari", "Agarwal", "Khanna", "Pillai",
    "Ghosh", "Bansal", "Kaur", "Hegde", "Chawla", "Mukherjee", "Siddiqui", "Patil",
]


def build_catalog_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for cat_name, cat_code, shelf_zone, _color, _desc in CATEGORIES:
        books = CATALOG_BLUEPRINTS[cat_name]
        for idx, (title, author, year, publisher, language, description, keywords) in enumerate(books, start=1):
            book_code = f"BK-{cat_code}-{idx:03d}"
            rack_num = ((idx - 1) // 5) + 1
            shelf_loc = f"Zone {shelf_zone} • Rack {rack_num} • Shelf {((idx - 1) % 5) + 1}"
            rows.append(
                {
                    "book_code": book_code,
                    "title": title,
                    "author": author,
                    "isbn": "",  # Intentionally blank: no invented real ISBNs
                    "category": cat_name,
                    "description": description,
                    "keywords": keywords,
                    "language": language,
                    "publication_year": year,
                    "publisher": publisher,
                    "shelf_location": shelf_loc,
                }
            )
    return rows


def build_member_profiles(rng: random.Random, count: int = 80) -> list[dict[str, object]]:
    departments = list(DEPT_AFFINITIES.keys())
    years = ["1st Year", "2nd Year", "3rd Year", "4th Year", "Postgraduate"]
    members = []
    for i in range(1, count + 1):
        fname = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
        lname = LAST_NAMES[(i * 7 + 3) % len(LAST_NAMES)]
        dept = departments[(i - 1) % len(departments)]
        acad_year = years[rng.randint(0, len(years) - 1)]
        members.append(
            {
                "member_code": f"MEM-{i:04d}",
                "full_name": f"{fname} {lname}",
                "department": dept,
                "academic_year": acad_year,
            }
        )
    return members


def build_interaction_rows(
    catalog_rows: list[dict[str, object]],
    members: list[dict[str, object]],
    rng: random.Random,
) -> list[dict[str, object]]:
    """Generate realistic chronological borrowing/rating interactions.

    Crucially, book choices come purely from each student's department affinities
    and a personal wildcard category — completely independent of TF-IDF outputs.
    """
    by_cat: dict[str, list[dict[str, object]]] = {}
    for row in catalog_rows:
        by_cat.setdefault(str(row["category"]), []).append(row)
    all_cats = list(by_cat.keys())

    anchor = date(2026, 6, 1)  # Fixed anchor for deterministic CSV reproducibility
    interactions: list[dict[str, object]] = []

    for member in members:
        dept = str(member["department"])
        primary_cats, secondary_cats = DEPT_AFFINITIES[dept]
        wildcard_cat = rng.choice([c for c in all_cats if c not in primary_cats])

        n_events = rng.randint(6, 11)
        chosen_codes: set[str] = set()
        # Generate chronological offsets across ~300 days
        day_offsets = sorted(rng.sample(range(1, 300), n_events))

        for offset in day_offsets:
            roll = rng.random()
            if roll < 0.62:
                cat = rng.choice(primary_cats)
                rating = rng.choice([4, 5, 5])
            elif roll < 0.88:
                cat = rng.choice(secondary_cats)
                rating = rng.choice([3, 4, 4, 5])
            else:
                cat = wildcard_cat
                rating = rng.choice([2, 3, 4])

            pool = [b for b in by_cat[cat] if str(b["book_code"]) not in chosen_codes]
            if not pool:
                continue
            book = rng.choice(pool)
            chosen_codes.add(str(book["book_code"]))

            interactions.append(
                {
                    "member_code": member["member_code"],
                    "member_department": dept,
                    "book_code": book["book_code"],
                    "book_category": cat,
                    "interaction_type": rng.choices(["borrow", "rating", "bookmark"], weights=[0.7, 0.2, 0.1])[0],
                    "rating": rating,
                    "interaction_date": (anchor - timedelta(days=300 - offset)).isoformat(),
                }
            )

    interactions.sort(key=lambda r: (str(r["member_code"]), str(r["interaction_date"])))
    return interactions


def generate_all(seed: int = 2026) -> tuple[int, int]:
    rng = random.Random(seed)
    catalog_rows = build_catalog_rows()
    members = build_member_profiles(rng, count=80)
    interaction_rows = build_interaction_rows(catalog_rows, members, rng)

    catalog_fields = [
        "book_code", "title", "author", "isbn", "category", "description",
        "keywords", "language", "publication_year", "publisher", "shelf_location",
    ]
    with CATALOG_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=catalog_fields)
        writer.writeheader()
        writer.writerows(catalog_rows)

    interaction_fields = [
        "member_code", "member_department", "book_code", "book_category",
        "interaction_type", "rating", "interaction_date",
    ]
    with INTERACTIONS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=interaction_fields)
        writer.writeheader()
        writer.writerows(interaction_rows)

    return len(catalog_rows), len(interaction_rows)


if __name__ == "__main__":
    n_books, n_inter = generate_all()
    print(f"Generated {n_books} catalog titles -> {CATALOG_CSV}")
    print(f"Generated {n_inter} synthetic interactions -> {INTERACTIONS_CSV}")
