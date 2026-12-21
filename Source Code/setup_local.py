"""Bootstrap a private virtual environment. No global pip install."""
import os,sys,subprocess,venv
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
if sys.version_info<(3,11):
    raise SystemExit('Can Python 3.11 tro len.')
data = Path(os.environ.get('VK_DATA', root/'data'/'working_capital.sqlite'))
if not data.is_file():
    raise SystemExit('Thiếu working_capital.sqlite. Hãy đặt tệp gốc vào data/ hoặc đặt VK_DATA theo data/README.md.')
local=root.parent.parent/'work'/'vk60'
env=local if (root/'.workspace-local').is_file() and (local/'Scripts/python.exe').exists() else root/'.venv'
interpreter=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
if not interpreter.exists():
    venv.create(env,with_pip=True)
if subprocess.call([str(interpreter),'-c','import openai,fastapi,uvicorn,dotenv,httpx,pytest,openpyxl,pypdf,defusedxml,langgraph.graph,langgraph.checkpoint.postgres,langgraph.checkpoint.sqlite,psycopg_pool'],stderr=subprocess.DEVNULL):
    subprocess.check_call([str(interpreter),'-m','pip','install','-r','requirements.txt'])
if '--tests' in sys.argv:
    raise SystemExit(subprocess.call([str(interpreter),'-m','pytest','-q']))
raise SystemExit(subprocess.call([str(interpreter),'run.py',*sys.argv[1:]]))

