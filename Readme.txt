# ☕AI-Powered Café Analytics and Reporting System (FYP2)

This project is a **web-based AI analytics system** developed as my **Final Year Project (FYP2)**.  
It allows café managers to upload recorded CCTV footage and generate **customer flow insights**, such as:
- Number of customers
- Peak hours
- Time spent inside the café
## test
The system uses **Python, OpenCV, and YOLO** for video analysis and generates **CSV and visual reports** to support better decision-making.

> ⚠️ Note: Video files are **not included** in this repository to keep the project size within GitHub limits.

---

## 🚀 Features
- Upload recorded café CCTV footage
- AI-based human detection and tracking
- Customer flow and peak hour analysis
- CSV report generation
- Simple and user-friendly web interface
- Designed for **offline / past footage analysis** (not real-time)

---

## 🛠️ Tech Stack
- **Frontend**: HTML, CSS, JavaScript
- **Backend**: Python
- **AI / CV**: OpenCV, YOLO
- **Database**: MySQL
- **Environment**: Python Virtual Environment (venv)

---

## 📂 Project Structure
project/
│── app.py
│── config.py
│── requirements.txt
│── analysis/
│── templates/
│── static/
│── database/
│── venv/

---

## ⚙️ Installation & Setup

### 1. Clone the Repository
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name

--------------------------------------------------

### 2. Create & Activate Virtual Environment

Windows:
python -m venv venv
venv\Scripts\activate

macOS / Linux:
python3 -m venv venv
source venv/bin/activate

--------------------------------------------------

### 3. Install Dependencies

Install all required libraries using the provided requirements.txt file:

pip install -r requirements.txt

--------------------------------------------------

### 4. Database Setup (MySQL)

1. Create a new database:
CREATE DATABASE cafe_analytics;

2. Import the SQL file (if provided) or create the required tables manually.

3. Open config.py and update your database credentials:

DB_HOST = "localhost"
DB_USER = "your_username"
DB_PASSWORD = "your_password"
DB_NAME = "cafe_analytics"

IMPORTANT: Make sure to change the database password according to your local MySQL setup.

--------------------------------------------------

### 5. Run the Application

python app.py

Then open your browser and go to:
http://localhost:5000

--------------------------------------------------

## 🎥 Video Files Notice
- CCTV video files are not included due to GitHub size limits
- Users should upload their own sample videos for testing
- The system supports short and compressed footage (1–2 days for demo purposes)

--------------------------------------------------

## 📊 Output
- CSV files containing customer statistics
- Graphs showing peak hours and customer flow
- Visual analytics generated from uploaded footage

--------------------------------------------------

## 🎓 Academic Note
This project was developed strictly for academic purposes as part of my Final Year Project (FYP2).
It is not intended for commercial deployment.

--------------------------------------------------

## 📌 Author
Calven Chow  
Final Year Student – Software Engineering

--------------------------------------------------

## 📜 License
This project is for educational use only.



