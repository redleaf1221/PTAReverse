import os
import sys

internal_dir = os.path.abspath("_internal")

os.environ["TCL_LIBRARY"] = os.path.join(internal_dir, "_tcl_data")
os.environ["TK_LIBRARY"] = os.path.join(internal_dir, "_tk_data")

import util

util.Validate.validate = lambda *args, **kwargs: True
# util.Validate.validate_key = lambda *args, **kwargs: True
util.qwerasdfzxcv = True

from proxy_tracer import tracer
tracer.set_show_args(True)
tracer.set_realtime_print(True)
tracer.proxy_module(util)
tracer.set_path_whitelist(['yourFiles\\util'])

import ttkbootstrap as tb
import tkinter as tk
from tkinter import messagebox, filedialog
from typing import Optional, Tuple, List
import datetime
import platform
import ntplib
import win32api
import win32security
import json
import os
import re
import html
import librosa
from mido import MidiFile
import soundfile as sf
import numpy as np
from scipy.signal import resample, butter, lfilter

root = tb.Window(themename='darkly')

util.Validate(root)
tracer.start()
root.mainloop()
tracer.end()

root.quit()
root.destroy()
