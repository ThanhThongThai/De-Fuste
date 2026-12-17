"""Bootstrap a private virtual environment. No global pip install."""
import os,sys,subprocess,venv
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
if sys.version_info<(3,11):
    raise SystemExit('Can Python 3.11 tro len.')
local=root.parent.parent/'work'/'vkenv'
env=local if (root/'.workspace-local').is_file() and (local/'Scripts/python.exe').exists() else root/'.venv'
interpreter=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
if not interpreter.exists():
    venv.create(env,with_pip=True)
if subprocess.call([str(interpreter),'-c','import openai,fastapi,uvicorn,dotenv,httpx,pytest'],stderr=subprocess.DEVNULL):
    subprocess.check_call([str(interpreter),'-m','pip','install','-r','requirements.txt'])
if not (root/'data'/'working_capital.sqlite').exists() and not os.environ.get('VK_DATA'):
    raise SystemExit('Dat file working_capital.sqlite cua de vao thu muc data.')
if '--tests' in sys.argv:
    raise SystemExit(subprocess.call([str(interpreter),'-m','pytest','-q']))
raise SystemExit(subprocess.call([str(interpreter),'run.py',*sys.argv[1:]]))

