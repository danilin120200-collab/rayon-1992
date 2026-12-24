from pathlib import Path
import runpy
for target in ('validate.py','linen.py','motion.py'):
    runpy.run_path(str(Path(__file__).resolve().parent/target),run_name='__main__')
