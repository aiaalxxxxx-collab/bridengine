from dataclasses import dataclass, field
from os import urandom
from time import time
from enum import IntEnum, IntFlag
import re

class Role(IntEnum):
    MEMBER=0;MOD=1;ADMIN=2;CREATOR=3

class Perm(IntFlag):
    CAN_MSG=1;CAN_MEDIA=2;CAN_STICKER=4;CAN_LINK=8;CAN_INVITE=16

ALL_PERMS=31

@dataclass
class Group:
    gid:bytes=field(default_factory=lambda:urandom(16))
    name:str='';creator:bytes=b'';permissions:int=ALL_PERMS;slowmode:int=0

@dataclass
class Topic:
    tid:bytes=field(default_factory=lambda:urandom(16))
    gid:bytes=b'';name:str='';pinned:bool=False

class GroupManager:
    def __init__(s,db):s.db=db;s._sp={}
    def create(s,name,creator,members=None):
        g=Group(name=name,creator=creator)
        s.db.execute('INSERT INTO groups(id,name,creator,permissions,slowmode) VALUES(?,?,?,?,?)',(g.gid,name,creator,ALL_PERMS,0))
        s.db.execute('INSERT INTO groupmembers(gid,uid,role) VALUES(?,?,?)',(g.gid,creator,Role.CREATOR))
        for u in(members or[]):s.db.execute('INSERT OR IGNORE INTO groupmembers(gid,uid,role) VALUES(?,?,?)',(g.gid,u,Role.MEMBER))
        return g
    def add_member(s,gid,uid,by=None):s.db.execute('INSERT OR IGNORE INTO groupmembers(gid,uid,role) VALUES(?,?,?)',(gid,uid,Role.MEMBER))
    def kick(s,gid,uid):s.db.execute('DELETE FROM groupmembers WHERE gid=? AND uid=?',(gid,uid))
    def get_role(s,gid,uid):
        r=s.db.query('SELECT role FROM groupmembers WHERE gid=? AND uid=?',(gid,uid))
        return Role(r[0][0]) if r else Role.MEMBER
    def set_role(s,gid,uid,role,by=None):s.db.execute('UPDATE groupmembers SET role=? WHERE gid=? AND uid=?',(int(role),gid,uid))
    def members(s,gid):return s.db.query('SELECT uid,role FROM groupmembers WHERE gid=?',(gid,))
    def check_permission(s,gid,uid,perm):
        if s.get_role(gid,uid)>=Role.ADMIN:return True
        r=s.db.query('SELECT permissions FROM groups WHERE id=?',(gid,))
        return bool((r[0][0] if r else ALL_PERMS)&perm)
    def set_slowmode(s,gid,sec,by=None):
        s.db.execute('UPDATE groups SET slowmode=? WHERE id=?',(sec,gid))
        for k in list(s._sp):
            if k[0]==gid:s._sp[k]=[]
    def check_slowmode(s,gid,uid):
        r=s.db.query('SELECT slowmode FROM groups WHERE id=?',(gid,))
        sm=r[0][0] if r else 0
        if sm==0:return True
        k=(gid,uid);n=time();tl=s._sp.get(k,[])
        if tl and n-tl[-1]<sm:return False
        s._sp[k]=tl+[n];return True
    def check_spam(s,gid,uid):
        k=(gid,uid,'sp');n=time();tl=[t for t in s._sp.get(k,[]) if n-t<10]
        tl.append(n);s._sp[k]=tl;return len(tl)>5
    @staticmethod
    def check_url_spam(text):return len(re.findall(r'https?://\S+',text))>=3
    def create_topic(s,gid,name,by=None):
        t=Topic(gid=gid,name=name);s.db.execute('INSERT INTO topics(id,gid,name,pinned) VALUES(?,?,?,?)',(t.tid,gid,name,0));return t
    def get_topics(s,gid):
        return[Topic(tid=r[0],gid=r[1],name=r[2],pinned=bool(r[3])) for r in s.db.query('SELECT id,gid,name,pinned FROM topics WHERE gid=?',(gid,))]
    def send_group_msg(s,gid,sender,text):
        if not s.check_permission(gid,sender,Perm.CAN_MSG):return None
        if not s.check_slowmode(gid,sender):return None
        if s.check_spam(gid,sender):return None
        return text.encode() if isinstance(text,str) else text
