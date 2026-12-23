"""Vercel entry point for the Career Hub web app (Render keeps using app/server.py directly).

Vercel runs the app as a serverless function: only /tmp is writable, so the local data folder and the
Hugging Face download cache go there. Your data itself stays in your private Hugging Face dataset.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(ROOT, "app"), ROOT]      # same as Render's: cd app && PYTHONPATH=..
os.environ.setdefault("DATA_DIR", "/tmp/careerhub-data")
os.environ.setdefault("HF_HOME", "/tmp/hf")            # set before huggingface_hub is imported

from server import app  # noqa: E402,F401
