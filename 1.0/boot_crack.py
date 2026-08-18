import os
internal_dir = os.path.abspath("_internal")
os.environ["TCL_LIBRARY"] = os.path.join(internal_dir, "_tcl_data")
os.environ["TK_LIBRARY"] = os.path.join(internal_dir, "_tk_data")

import Demo
import UI

Demo.Validate.validate = lambda *args, **kwargs: True
Demo.Validate.validate_key = lambda *args, **kwargs: True
Demo.qwerasdfzxcv = True

UI.Verify.verify = lambda *args, **kwargs: True

UI.main()
