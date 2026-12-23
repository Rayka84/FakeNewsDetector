# 🔍 Fake News Detector v6

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-red.svg)](https://streamlit.io/)

An end-to-end Machine Learning pipeline and multi-interface system for detecting fake news and verifying claims. Built with robust NLP preprocessing, TF-IDF feature extraction, and multiple machine learning classifiers (Logistic Regression and SVM).

---

## 🚀 Features

- Machine Learning Models: Trained baseline Logistic Regression and Support Vector Machine (SVM) models.
- Explainability: Provides feature-level reasoning behind predictions.
- Multi-Interface Support:
  - Web App: Interactive dashboard powered by Streamlit (app/streamlit_app.py).
  - Desktop App: Standalone desktop GUI (desktop_app.py).
  - REST API: FastAPI backend (app/api.py) for programmatic integrations.
- Detailed Evaluation: Comprehensive classification metrics and confusion matrices stored in reports/.

---

## 📁 Repository Structure

- app/: Web app (Streamlit) & API (FastAPI)
- assets/: Application icons and visuals
- data/: Raw, processed, and evaluation datasets
- installer/: Desktop installer configuration (Inno Setup)
- models/: Serialized ML model artifacts (.pkl)
- reports/: Performance metrics & confusion matrix charts
- src/: Core pipeline (preprocessing, features, training, inference)
- tests/: Unit tests for preprocessing and predictions
- desktop_app.py: Desktop interface entry point
- requirements.txt: Project dependencies
- README.md: Project documentation

---

## ⚙️ Quick Start

1. Clone & Setup Environment:
git clone https://github.com/Rayka84/FakeNewsDetector.git
cd FakeNewsDetector
python -m venv venv

2. Activate the environment:
- Windows: venv\Scripts\activate
- macOS/Linux: source venv/bin/activate

3. Install dependencies:
pip install -r requirements.txt

---

## 🖥️ Running the Application

- Streamlit Web App:
streamlit run app/streamlit_app.py

- Desktop UI:
python desktop_app.py

- FastAPI Server:
uvicorn app.api:app --reload

---

## 📊 Evaluation & Metrics
Detailed model performance metrics, error analyses, and confusion matrix visualizations are documented in reports/metrics.md.

---

## 🧪 Testing
Run the automated test suite with:
pytest
