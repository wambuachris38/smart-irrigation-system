# Smart Irrigation System

A lightweight irrigation dashboard built with Python, Flask, SQLite, HTML, CSS and JavaScript. It simulates soil-moisture and weather readings, so the project can be tested without physical sensors or a pump.

## Features
- Simulated soil moisture, temperature, humidity and rain probability.
- Automatic and manual irrigation modes.
- SQLite history for sensor readings and irrigation events.
- Responsive dashboard with a moisture-history chart.

## Run on Windows
1. Install Python 3.10 or newer.
2. Open PowerShell in this folder.
3. Run: py -m venv .venv
4. Run: .\.venv\Scripts\Activate.ps1
5. Run: pip install -r requirements.txt
6. Run: python app.py
7. Open http://127.0.0.1:5000

If PowerShell blocks activation, run Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass and activate again.

## Demo automation rules
In Auto mode, the simulated pump starts below 35% soil moisture when rain probability is below 60%. It stops at 65% moisture or 60% rain probability. These are demo thresholds, not agronomic recommendations.

## Project structure
- app.py — Flask API and SQLite storage
- templates/index.html — dashboard
- static/css/style.css — styling
- static/js/dashboard.js — dashboard interactions
- requirements.txt — Python dependencies

## Important
This is an educational simulation. It does not connect to real sensors or irrigation hardware. It has no production authentication or hardware safety controls and should only be run locally as a prototype.