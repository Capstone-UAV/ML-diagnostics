# Professional Biography

## Contact Information
* **Name:** Abhishek Chandra
* **Email:** [chandra6@mail.uc.edu](mailto:chandra6@mail.uc.edu)
* **Phone:** (513) 599-9488
* **Location:** Cincinnati, OH
* **Degree:** Bachelor of Science in Computer Science, University of Cincinnati
* **Expected Graduation:** April 2027
* **GPA:** 3.81 (Dean's List 5 semesters; CEAS International Outreach & UC Global Scholarship)
* **LinkedIn:** [LinkedIn Profile](https://www.linkedin.com)
* **GitHub:** [GitHub Profile](https://github.com)

---

## Co-op Work Experience

### 1. Software Automation Engineer / Research Assistant
* **Company / Organization:** University of Cincinnati – Department of Computer Science (Cincinnati, OH)
* **Dates of Employment:** May 2026 – Present
* **Technical Skills:** Python, Bash/Shell scripting, Appium, Android Debug Bridge (`adb`/`aapt`), Android `logcat`, Google Cloud Vertex AI (Gemini 2.5 Flash), CI/CD, Test Automation.
* **Non-Technical Skills:** Academic research, root cause analysis, technical writing, paper co-authorship, collaboration.
* **Key Experience & Contributions:**
  * Built an automated test suite in Python and Bash that ran 400 test runs across a benchmark of 200 mobile bug reports.
  * Automated APK setup, crash detection using `logcat`, and test reporting.
  * Investigated and grouped failed runs into common categories to understand why tests fail.
  * Switched the AI engine from OpenAI to Google Cloud Vertex AI to improve speed and cloud authentication.
  * Co-authored a research paper (*ConfigBug*, submitted to APSEC 2026) documenting the testing system and findings.

---

### 2. AI Engineer Intern
* **Company:** Zippedi Inc. (Burlingame, CA)
* **Dates of Employment:** January 2026 – August 2026
* **Technical Skills:** Python, YOLO, Graph Neural Networks (PICK GNN), OCR, Computer Vision, Flask, REST APIs, Google Cloud (Cloud Run, Bigtable, GCS), Docker.
* **Non-Technical Skills:** Agile teamwork, cross-functional collaboration with robotics engineers, technical documentation, sprint planning.
* **Key Experience & Contributions:**
  * Built an OCR system using YOLO object detection and Graph Neural Networks to read retail price tags and shelf labels 14% more accurately.
  * Created Flask REST APIs for uploading images and tracking robot fleet status, cutting data sync delays by 20%.
  * Set up automated data ingestion into Google Cloud Bigtable to store and search shelf label metadata.
  * Packaged services into Docker containers and deployed them on Google Cloud Run.

---

### 3. Project Lead / AI Engineer
* **Company / Organization:** UC International (Cincinnati, OH)
* **Dates of Employment:** January 2026 – April 2026
* **Technical Skills:** Python, FastAPI, RAG (Retrieval-Augmented Generation), LangChain, ChromaDB, Ollama (Llama 3.1), Pandas, Microsoft SharePoint REST APIs.
* **Non-Technical Skills:** Project leadership, user requirement gathering, setting timelines, presenting to university stakeholders.
* **Key Experience & Contributions:**
  * Led the development of an internal AI search tool (RAG) that helped staff query university partnership records 35% faster.
  * Integrated local Llama 3.1 models with ChromaDB and custom Pandas filters to deliver accurate, reliable answers.
  * Built an automated sync pipeline to pull documents directly from SharePoint via Office 365 APIs.

---

### 4. Full-Stack Software Engineer
* **Company / Organization:** University of Cincinnati – Office of Research (Cincinnati, OH)
* **Dates of Employment:** January 2025 – December 2025
* **Technical Skills:** TypeScript, JavaScript, React, Node.js, Express.js, MySQL, REST APIs, Matomo Web Analytics, Git/GitHub.
* **Non-Technical Skills:** Full-stack development, cross-team communication, sprint execution, user workflow analysis.
* **Key Experience & Contributions:**
  * Developed backend REST APIs in Node.js and Express to deliver data to frontend React pages.
  * Improved SQL queries and database schemas, speeding up page load times by 25%.
  * Added Matomo analytics to monitor site traffic and automated reports, saving leadership 10+ hours of manual work each week.

---

### 5. Data Engineering / IoT Intern
* **Company / Organization:** P&G Digital Accelerator at UC (Cincinnati, OH)
* **Dates of Employment:** January 2024 – April 2024
* **Technical Skills:** Python, Linux kernel drivers, Raspberry Pi, Bluetooth Low Energy (BLE), Home Assistant, SQLite, GitHub Actions.
* **Non-Technical Skills:** Hardware/software troubleshooting, writing developer guides, independent problem solving.
* **Key Experience & Contributions:**
  * Fixed Bluetooth connection issues on Raspberry Pi test devices by debugging low-level Linux drivers.
  * Created and documented Home Assistant BLE integrations, saving other engineers 40+ hours of setup time.
  * Automated testing and deployment workflows with GitHub Actions, reducing manual deployment steps by 50%.

---

### Other Relevant Work & Project Experience

* **Real-Time Motion Capture Joint Kinematics Streamer (UC Office of Research / Human Performance Lab, Jan 2026 – Apr 2026):**
  * Built a real-time Python tool to stream 3D motion data from Qualisys cameras (`qtm-rt`), calculate joint angles, and handle dropped sensor signals without lag.
* **Heart Segmentation – Medical Image Analysis (UC Office of Research, Sep 2024 – May 2025):**
  * Trained deep learning models (UNET) in PyTorch to automatically outline heart structures in scans, cutting manual labeling time by 40%.

---

## Project Sought

### Type of Project Sought
I am looking for a hands-on capstone project that combines **Machine Learning, Python programming, and Embedded Systems / Hardware integration** to solve a practical engineering problem.

Specifically, I am pursuing the **Acoustic-Based UAV Health Monitoring & Flight System Integration** project with the **Applied Autonomy Lab** at UC Digital Futures (working with advisor Prissha Chawla and secondary advisors Dr. Manish Kumar, Luke Busse, Dr. Manuel Arias Chao, and Dr. Chetan Kulkarni).

### What the Project Is About
Drones (UAVs) can crash if they have hidden motor problems or damaged propellers. This project builds a smart diagnostic tool that listens to the sound of a drone while it runs on a test stand for 10 to 30 seconds. 

By running the audio through a machine learning model, the system analyzes sound frequencies and gives an instant pre-flight verdict:
* **"Safe to Fly"** (everything is working normally)
* **"Fault Detected"** (propeller chip, imbalance, or motor bearing wear found)

### What I Plan to Contribute
1. **Audio Data Collection & Test Stand Setup:**
   * Help set up microphones and run structured motor tests at different speeds (RPMs) on the test stand.
   * Use my background with Raspberry Pi, Linux, and sensor data to make data collection clean and repeatable.

2. **Machine Learning & Anomaly Detection:**
   * Improve the machine learning model (a 1D CNN Autoencoder) that processes audio spectrograms to catch abnormal sounds.
   * Train the model to accurately recognize damaged propellers and worn-out motors.

3. **Connecting to the Flight System:**
   * Integrate the trained model with the drone's flight controller so checks run automatically before takeoff.
   * If time allows, explore checking sound health in real time while the drone is in flight.

4. **Teamwork & Mentorship:**
   * Attend weekly 4-hour in-person working sessions at the lab (Rhodes Hall / Digital Futures).
   * Mentor 1–2 younger students on Python, machine learning basics, and testing.
   * Help write technical documentation and contribute to research publications.
