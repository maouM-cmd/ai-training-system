# AI Training System (Spatial AI Development Framework)

A comprehensive spatial AI development framework and training system. This platform allows users to build, train, and deploy AI models specifically designed for spatial awareness and augmented reality applications.

## Features
- **Spatial Data Processing:** Tools for processing and visualizing 3D and spatial data.
- **AI Model Integration:** Connects with Ollama and other local/cloud AI models.
- **Interactive Dashboard:** Web-based interface for managing training pipelines and datasets.

## Requirements
- Python 3.x
- Flask
- Ollama (running locally)

## Setup
1. Clone this repository.
2. Install requirements using `pip install -r requirements.txt` (if provided, else install Flask manually).
3. Ensure Ollama is running in the background.
4. Run `python app.py` and open your browser to `http://localhost:5000`.

## Architecture
- `app.py`: Main Flask application entry point.
- `ollama_client.py`: Interface for communicating with Ollama AI models.
- `prompts.py`: Defines system prompts and instructions for AI agents.
- `templates/` & `static/`: Frontend assets and HTML templates.
