"""Loads the chosen monster from creatures/<name>.py (python make.py <command> --creature NAME)."""
import os, runpy
NAME = os.environ.get('CREATURE', 'giant'); globals().update({k: v for k, v in runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'creatures', NAME+'.py')).items() if k.isupper()})
