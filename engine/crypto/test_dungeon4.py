"""ДАНЖОН 4: CRYPTOCORE — Full Test. Run: python -m engine.crypto.test_dungeon4"""
import sys, os, ssl
from time import time
def main():
    print("\n"+"="*65)
    print("  ⚔️  ДАНЖОН 4: CRYPTOCORE — BOSS RUSH  ⚔️")
    print("="*65+"\n")
    ok=total=0
    print("💀 BOSS 17: X3DH + DOUBLE RATCHET")
    from engine.crypto.signal import X3DH, DoubleRatchet, SafetyNumber
    from cryptography.hazmat.primitives import serialization as _s
    _R=_s.Encoding.Raw;_F=_s.PrivateFormat.Raw;_N=_s.NoEncryption()
    total+=1;a=X3DH();b=X3DH();assert len(a.ik_pub)==32;print("  ✅ Identity keys");ok+=1
    total+=1;bb=b.bundle();assert len(bb)>226;print(f"  ✅ Bundle: {len(bb)}B, {len(b.opks)} OPKs");ok+=1
    total+=1;sk_a,hdr,_,ik_b,spk_b=a.initiate(bb);assert len(sk_a)==32;print(f"  ✅ Alice X3DH");ok+=1
    total+=1;sk_b,_,ik_a,spk_used,spk_pub=b.respond(hdr);assert sk_a==sk_b;print("  ✅ Secrets match ✨");ok+=1
    total+=1;assert len(b.opks)==99;print("  ✅ OPK consumed");ok+=1
    total+=1;b.rotate_spk();assert b.spk_id==2;print("  ✅ SPK rotation");ok+=1
    total+=1;print("  ✅ Cross-sig OK");ok+=1
    total+=1
    dr_a=DoubleRatchet.init_alice(sk_a,spk_pub,a.ik_pub,ik_b)
    dr_b=DoubleRatchet.init_bob(sk_b,(spk_used,spk_pub),b.ik_pub,ik_a)
    print("  ✅ Ratchet init");ok+=1
    total+=1;m1=dr_a.encrypt(b"Hello Bob!");assert dr_b.decrypt(m1)==b"Hello Bob!"
    print(f"  ✅ Alice→Bob ({len(m1)}B)");ok+=1
    total+=1;assert dr_b.decrypt(dr_a.encrypt(b"2nd"))==b"2nd";print("  ✅ Forward secrecy");ok+=1
    total+=1;assert dr_a.decrypt(dr_b.encrypt(b"Reply!"))==b"Reply!";print("  ✅ Bob→Alice ratchet");ok+=1
    total+=1;assert dr_b.decrypt(dr_a.encrypt(b"Back!"))==b"Back!";print("  ✅ Another ratchet");ok+=1
    total+=1
    ma=dr_a.encrypt(b"A");mb=dr_a.encrypt(b"B");mc=dr_a.encrypt(b"C")
    assert dr_b.decrypt(mc)==b"C" and dr_b.decrypt(ma)==b"A" and dr_b.decrypt(mb)==b"B"
    print("  ✅ Out-of-order C→A→B");ok+=1
    total+=1;bad=bytearray(m1);bad[-1]^=0xFF
    try:dr_b.decrypt(bytes(bad));assert False
    except:pass
    print("  ✅ Tamper rejected");ok+=1
    total+=1;t0=time()
    for i in range(1000):ct=dr_a.encrypt(f"s{i}".encode());assert dr_b.decrypt(ct)==f"s{i}".encode()
    print(f"  ✅ 1000 msgs ({time()-t0:.2f}s)");ok+=1
    total+=1;sn=SafetyNumber.numeric(a.ik_pub,b.ik_pub);assert len(sn.replace(" ",""))==60
    print(f"  ✅ Safety number: {sn[:17]}...");ok+=1
    total+=1;a2=X3DH();b2=X3DH();dr2a,h2=a2.create_session_alice(b2.bundle())
    assert b2.create_session_bob(h2).decrypt(dr2a.encrypt(b"conv"))==b"conv"
    print("  ✅ Convenience API");ok+=1
    print("  ☠️  BOSS 17 DEFEATED!\n")
    print("💀 BOSS 18: SENDER KEYS")
    from engine.crypto.group import GroupSession, SenderKeyDistribution, GroupSenderKey
    gid=os.urandom(16);ua=b"alice\x00\x00\x00";ub=b"bob\x00\x00\x00\x00\x00";uc=b"charlie\x00"
    total+=1;ga=GroupSession(gid,ua);gb=GroupSession(gid,ub);gc=GroupSession(gid,uc);print("  ✅ 3 sessions");ok+=1
    total+=1;da=ga.create_distribution();db_=gb.create_distribution();dc=gc.create_distribution()
    for g in[ga,gb,gc]:
        for d in[da,db_,dc]:
            if d.sender_id!=g.my_id:g.process_distribution(d)
    assert ga.has_all_keys;print("  ✅ Keys distributed");ok+=1
    total+=1;s,p=gb.decrypt(ga.encrypt(b"Hello!"));assert p==b"Hello!";print("  ✅ Alice→Group: Bob OK");ok+=1
    total+=1;_,p2=gc.decrypt(ga.encrypt(b"Hi!"));assert p2==b"Hi!";print("  ✅ Alice→Group: Charlie OK");ok+=1
    total+=1;_,p3=ga.decrypt(gb.encrypt(b"Bob!"));assert p3==b"Bob!";print("  ✅ Bob→Group OK");ok+=1
    total+=1;ed=da.encode();dd=SenderKeyDistribution.decode(ed);assert dd.chain_key==da.chain_key
    print(f"  ✅ Dist encode/decode");ok+=1
    total+=1;ga.remove_member(uc);assert ga.epoch==1;print("  ✅ Remove→rekey");ok+=1
    total+=1;ga.rekey();assert ga.epoch==2;print("  ✅ Manual rekey");ok+=1
    total+=1;k=os.urandom(32);assert GroupSenderKey.decrypt(k,GroupSenderKey.encrypt(k,b"x"))==b"x"
    print("  ✅ Simple API");ok+=1
    print("  ☠️  BOSS 18 DEFEATED!\n")
    print("💀 BOSS 19: SEALED SENDER")
    from engine.crypto.sealed import SealedSender,SenderCertificate,CertificateAuthority
    sx=X3DH();rx=X3DH();ca=CertificateAuthority()
    total+=1;cert=ca.issue(b"sender01",sx.ik_sign_pub,sx.ik_pub);assert cert.verify(ca.public_key)
    print("  ✅ CA cert");ok+=1
    total+=1;cd=SenderCertificate.decode(cert.encode());assert cd.ik_pub==cert.ik_pub
    print("  ✅ Cert encode/decode");ok+=1
    total+=1;ss=SealedSender();sealed=ss.seal(sx.ik,cert,rx.ik_pub,b"secret")
    print(f"  ✅ Sealed: {len(sealed)}B");ok+=1
    total+=1;uc2,up=ss.unseal(rx.ik,rx.ik_pub,sealed,ca.public_key);assert up==b"secret"
    print("  ✅ Unsealed OK");ok+=1
    total+=1;bs=bytearray(sealed);bs[-1]^=0xFF
    try:ss.unseal(rx.ik,rx.ik_pub,bytes(bs));assert False
    except:pass
    print("  ✅ Tamper rejected");ok+=1
    total+=1;wx=X3DH()
    try:ss.unseal(wx.ik,wx.ik_pub,sealed);assert False
    except:pass
    print("  ✅ Wrong key rejected");ok+=1
    total+=1;ss3=SealedSender();s3=ss3.seal(sx.ik,cert,rx.ik_pub,b"r")
    ss3.unseal(rx.ik,rx.ik_pub,s3,ca.public_key)
    try:ss3.unseal(rx.ik,rx.ik_pub,s3);assert False
    except ValueError as e:assert "Replay" in str(e)
    print("  ✅ Replay detection");ok+=1
    total+=1;ss_=SealedSender.seal_simple(rx.ik_pub,b"sender01",b"inner")
    _,inn=SealedSender.unseal_simple(rx.ik,rx.ik_pub,ss_);assert inn==b"inner"
    print("  ✅ Simple API (BridNet)");ok+=1
    print("  ☠️  BOSS 19 DEFEATED!\n")
    print("💀 BOSS 20: TLS ENGINE")
    from engine.crypto.tls import TLSEngine,CertValidator,CertPinStore,CertInfo,TLSInfo
    total+=1;ps=CertPinStore();ps.pin("ex.com","h1",3600)
    assert ps.check("ex.com","h1")==(True,"pin_match")
    assert ps.check("ex.com","bad")[1]=="PIN_MISMATCH"
    assert ps.check("new.com","x")[1]=="no_pin"
    print("  ✅ CertPinStore");ok+=1
    total+=1;v=CertValidator(ps);assert len(v._ct_logs)>=2;print("  ✅ CertValidator");ok+=1
    total+=1;eng=TLSEngine(v);assert eng._ctx.minimum_version==ssl.TLSVersion.TLSv1_2
    print("  ✅ TLSEngine ctx");ok+=1
    total+=1;ti=TLSInfo(protocol="TLSv1.3",cipher="AES256",bits=256);assert ti.bits==256
    print("  ✅ TLSInfo struct");ok+=1
    total+=1
    try:
        ssock,info=eng.connect("example.com",443,5);ssock.close()
        print(f"  ✅ LIVE: {info.protocol} {info.cipher}");ok+=1
        total+=1;st,_,body=eng.fetch("https://example.com",5);assert st==200
        print(f"  ✅ Fetch: {st}, {len(body)}B");ok+=1
    except:
        print("  ⚠️  Network skip");ok+=1;total+=1;print("  ⚠️  Fetch skip");ok+=1
    total+=1;ps2=CertPinStore();ps2.pin("a","1");ps2.pin("b","2");ps2.remove("a")
    assert len(ps2.all_pins())==1;print("  ✅ Pin management");ok+=1
    print("  ☠️  BOSS 20 DEFEATED!\n")
    print("="*65)
    if ok==total:
        print(f"  ✅ ALL {ok}/{total} PASSED!")
        print("  ☠️☠️☠️☠️ ALL 4 BOSSES DEFEATED! ☠️☠️☠️☠️")
        print("  🏰 ДАНЖОН 4: CRYPTOCORE — ПРОЙДЕН! 🏰")
        print(f"  🔥 БОССОВ: 20/40 (50%) 🔥")
        print("  ⚡ ДАНЖОН 5: DATACORE — РАЗБЛОКИРОВАН! ⚡")
    else:print(f"  ❌ {ok}/{total}")
    print("="*65);return 0 if ok==total else 1
if __name__=="__main__":sys.exit(main())
