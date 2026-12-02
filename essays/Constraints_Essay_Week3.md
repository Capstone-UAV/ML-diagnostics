# Project Constraints Essay

**Project Title:** Acoustic-Based UAV Health Monitoring & Flight System Integration  
**Team Members:** Abhishek Chandra (Computer Science)  
*(Note: If working in a team of 2–3, add additional team members and their majors here)*  
**Primary Advisor:** Prissha Chawla (PhD Candidate, Computer Science, University of Cincinnati)  
**Faculty / Lab Advisor:** Dr. Manish Kumar (Director of Graduate Studies, Mechanical Engineering; Director of Applied Autonomy Lab @ UC Digital Futures)  

---

### Economic (Manufacturability is Economic and Professional)
Our project operates under a strict research-lab budget constraint that relies exclusively on preexisting test fixtures in the Applied Autonomy Lab at UC Digital Futures, avoiding proprietary acoustic testing chambers or enterprise-grade test rigs that exceed several thousand dollars. To keep capital expenditure at zero, all signal analysis and machine learning workflows are developed entirely using open-source freeware stacks—primarily Python, NumPy, SciPy, and PyTorch. The physical test stand utilizes existing 3D-printed vibration-damping brackets and off-the-shelf micro-electromechanical systems (MEMS) omnidirectional microphones rather than calibrated acoustic laboratory sound-level meters.

### Security
Deploying an acoustic diagnostic model directly adjacent to the drone’s flight controller introduces critical firmware isolation and telemetry eavesdropping constraints. The acoustic evaluation pipeline must execute entirely on an edge microprocessor via an isolated serial bus (such as MAVLink over UART) without opening any wireless socket or cloud endpoint that could expose the autonomous flight system to remote telemetry spoofing or malware injection. Furthermore, raw acoustic test logs collected during motor diagnostics must be scrubbed of ambient speech and stored on encrypted local media to protect indoor laboratory privacy.

### Environmental (Sustainability is Environmental)
Physical testing of high-RPM brushless DC quadcopter motors is strictly confined to designated indoor netted test cells at Rhodes Hall and UC Digital Futures to eliminate high-decibel acoustic noise pollution and avoid disturbing adjacent campus research areas. Additionally, pre-flight spin-up diagnostic sequences are capped at 10 to 30 seconds per run to avoid drawing more than 5% of the total onboard lithium-polymer (LiPo) battery reserve before deployment. This non-destructive sound check prevents mid-air catastrophic mechanical failures, directly eliminating hazardous lithium battery fires and synthetic composite plastic waste resulting from UAV ground collisions.

### Concrete Trade-Off
A key trade-off exists between edge security/computational efficiency and environmental energy conservation: running a complex deep learning spectrogram autoencoder directly on a low-power onboard companion computer guarantees an air-gapped, secure deployment without external RF vulnerabilities, but the increased onboard processing weight and computational thermal load place significant pressure on battery reserves and drone flight endurance, which we balanced by limiting execution to a 15-second static pre-flight check rather than continuous in-flight monitoring.
