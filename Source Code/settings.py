import os
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent
local = ROOT.parent.parent/'work'/'vonkip-private'
PRIVATE = Path(os.getenv("VK_PRIVATE", str(local if (ROOT/'.workspace-local').is_file() and local.is_dir() else ROOT/'.private'))).resolve()
PRIVATE.mkdir(parents=True,exist_ok=True)
DB = PRIVATE/'sessions.sqlite3'
def setting(k,default=''):
    value=os.environ.get(k)
    if value is not None:return value.strip()
    for path in (PRIVATE/'.env',ROOT/'.env'):
        if path.exists():
            v=dotenv_values(path,encoding="utf-8-sig",interpolate=False).get(k)
            if v:return v.strip()
    return default
def key():
    return setting("OPENAI_API_KEY")
def model():
    return setting("OPENAI_MODEL","gpt-6.2-sol")
def budget():
    try:
        value=setting("VK_CALL_LIMIT","6")
        if value.lower()=="unlimited":return None
        return max(0,int(value))
    except ValueError:
        return 0

