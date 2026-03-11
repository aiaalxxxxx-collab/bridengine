from dataclasses import dataclass, field
from typing import Optional
from os import urandom
from time import time
from enum import IntFlag, IntEnum

class MsgFlag(IntFlag):
    NONE=0;REPLY=1;FORWARD=2;SILENT=4;VIEWONCE=8

class MsgStatus(IntEnum):
    SENT=0;DELIVERED=1;READ=3

@dataclass
class Msg:
    mid:bytes=field(default_factory=lambda:urandom(16))
    peer:bytes=b'';sender:bytes=b'';text:str='';ts:float=field(default_factory=time)
    flags:int=0;reply_to:bytes=None;orig_sender:bytes=None;orig_ts:float=0
    edited_at:float=None;disappear_ttl:int=0;scheduled_at:float=0
    status:int=0;pinned:bool=False;viewonce:bool=False;topic_id:bytes=None

class MessagingCore:
    def __init__(s,db):s.db=db;s._lt={}
    def send(s,peer,text,reply_to=None,silent=False,disappear_ttl=0,scheduled_at=0):
        fl=MsgFlag.NONE
        if reply_to:fl|=MsgFlag.REPLY
        if silent:fl|=MsgFlag.SILENT
        ttl=disappear_ttl or(s.db.get_chat_ttl(peer) if hasattr(s.db,chr(103)+chr(101)+chr(116)+chr(95)+chr(99)+chr(104)+chr(97)+chr(116)+chr(95)+chr(116)+chr(116)+chr(108)) else 0)
        m=Msg(peer=peer,sender=s.db.my_id,text=text,flags=fl,reply_to=reply_to,disappear_ttl=ttl,scheduled_at=scheduled_at)
        if scheduled_at>0:s.db.save_scheduled(m)
        else:s.db.save_message(m)
        return m
    def forward(s,orig,tgt):
        m=Msg(peer=tgt,sender=s.db.my_id,text=orig.text,flags=MsgFlag.FORWARD,orig_sender=orig.sender,orig_ts=orig.ts)
        s.db.save_message(m);return m
    def edit(s,mid,new):
        m=s.db.get_message(mid)
        if not m:raise ValueError
        if m.sender!=s.db.my_id:raise PermissionError
        m.text=new;m.edited_at=time();s.db.update_message(m);return m
    def delete(s,mid,for_all=False):s.db.delete_message(mid)
    def mark_read(s,peer,mid):
        m=s.db.get_message(mid)
        if m:m.status=MsgStatus.READ;s.db.mark_read(mid)
    def pin(s,peer,mid):
        m=s.db.get_message(mid)
        if m:
            if len(s.db.get_pinned(peer))>=3:raise ValueError('Max 3 pins')
            m.pinned=True;s.db.pin_message(mid)
    def unpin(s,mid):
        m=s.db.get_message(mid)
        if m:m.pinned=False;s.db.unpin_message(mid)
    def get_pinned(s,peer,limit=3):return s.db.get_pinned(peer)[:limit]
    def cleanup_expired(s,now=None):
        now=now or time();exp=s.db.get_expired_messages(now)
        for mid in exp:s.db.delete_message(mid)
        return len(exp)
    def set_chat_ttl(s,peer,ttl):s.db.set_chat_ttl(peer,ttl)
    def send_typing(s,peer):
        n=time()
        if n-s._lt.get(peer,0)<3:return False
        s._lt[peer]=n;return True

Message = Msg
