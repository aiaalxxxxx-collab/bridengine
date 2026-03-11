import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gui.bridge import EngineBridge as _EB,DBAdapter,NetAdapter
_bridge=_EB();DB=DBAdapter;Net=NetAdapter
class _PM:
 def __init__(s,db=None):s._db=db
 def create(s,*a,**k):return None
 def vote(s,*a,**k):return None
 def get(s,*a,**k):return {}
class _BP:
 def __init__(s,db=None):s._db=db
 def is_premium(s,uid):return False
 def activate_key(s,uid,key):return False
PLANS={};FUNPAY_LOTS={}
class _AI:
 def __init__(s,p=None):pass
 def ask(s,*a,**k):return 'AI offline'
PollManager=_PM;BridPremium=_BP;BridAI=_AI
def parse(t):return[('text',t)]
def to_flet_spans(p,c,sz):
 import flet as ft
 return[ft.TextSpan(text=x[1],style=ft.TextStyle(color=c,size=sz)) for x in p]
def extract_urls(t):return[]
def fetch_preview(u):return{}
def sticker_packs():return{}
def is_image(f):return f.lower().endswith(('.png','.jpg','.jpeg','.webp'))
def is_gif(f):return f.lower().endswith('.gif')
def is_video(f):return f.lower().endswith(('.mp4','.webm'))
def compress_image(d,q=85):return d
def export_chat_json(m):return'[]'
def export_chat_html(m):return'<html></html>'
def export_chat_txt(m):return''
def summarize_chat(m):return'AI not available'
def smart_reply(m):return['OK','Thanks','Got it']
def auto_backup():pass
def create_backup():return'backup.db'
def restore_backup(p):pass
def list_backups():return[]
import hashlib as _hl
def passcode_hash(p):return _hl.sha256(p.encode()).hexdigest()
def passcode_verify(p,h):return _hl.sha256((p or'').encode()).hexdigest()==h
def totp_secret():return'X'
def totp_code(s):return'000000'
def totp_verify(s,c):return c=='000000'
def totp_uri(s):return f'otpauth://totp/BridNet?secret={s}'
HAS_VOICE=False;HAS_PYAUDIO=False
def toggle_record(*a,**k):pass
def call_start(*a,**k):pass
class BotFather:
 def __init__(s,*a,**k):pass
 def __getattr__(s,n):return lambda*a,**k:None
