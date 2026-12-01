#!/usr/bin/env python3
"""Executable wire proof using a synthetic Host; never a production loader."""
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import verify_fcis_system_spec as verifier

PROFILE="midi-ci/property-exchange/instrument-profile"
IDENTITY="example.unknown-reference@0.1.0"
OP="example.unknown-reference.say"
INVOKE="reframe/capability.invoke"
EVENT="reframe/capability.event"
def record(raw):
    assert 2<=len(raw)<=32768
    out=bytearray()
    for off in range(0,len(raw),14):
        data=raw[off:off+14]
        status=0 if off==0 and len(data)==len(raw) else 1 if off==0 else 3 if off+len(data)==len(raw) else 2
        out+=bytes([0x50,status<<4|len(data)])+data+bytes(14-len(data))
    return struct.pack(">I",len(out))+out
def records(raw):
    out=[]
    while raw:
        assert len(raw)>=4
        size=struct.unpack(">I",raw[:4])[0];raw=raw[4:]
        assert 16<=size<=37456 and size%16==0 and len(raw)>=size
        buf=raw[:size];raw=raw[size:];data=b""
        for off in range(0,size,16):
            p=buf[off:off+16];n=p[1]&15
            expect=0 if size==16 else 1 if off==0 else 3 if off+16==size else 2
            assert p[0]==0x50 and p[1]>>4==expect and 1<=n<=14 and not any(p[2+n:])
            assert off+16==size or n==14
            data+=p[2:2+n]
        out.append(data)
    return out
def inquiry():
    ident=IDENTITY.encode()
    return bytes([0x7e,0x7e,0x0d,0x72,1,0,len(ident)])+ident+b"\xff\x00\x00"
def prop():
    header=json.dumps({"res":PROFILE},separators=(",",":")).encode()
    return bytes([0x7e,0x7e,0x0d,0x7c,1,2])+struct.pack(">I",17)+bytes([0,len(header)])+header+b"\x00"
def invoke(name,count,revision,corr="reference-correlation-01",extra=None):
    stamp=time.time_ns()
    arguments={"name":name,"fcisStateRevision":str(revision),"fcisState":json.dumps({"count":count},separators=(",",":"))}
    if extra: arguments.update(extra)
    body={"topic":INVOKE,"schemaVersion":"reframe-midi2/1","correlationId":corr,"timestamp":stamp,"qos":"at-least-once","sessionId":"fixture-instance","capabilityMask":2048,
          "payload":{"service":IDENTITY,"operation":OP,"operationVersion":"0.1.0","corpusId":"fixture-instance","sessionId":"fixture-instance","sourceDocumentId":"fixture-state","idempotencyKey":"fixture-request-01"},"arguments":arguments}
    return b"\x7d"+json.dumps({"v":1,"ts":stamp//1000000,"corr":corr,"intent":INVOKE,"body":body},separators=(",",":"),ensure_ascii=False).encode()
def run(package,requests,expected=0):
    digest=hashlib.sha256((package/"manifest.json").read_bytes()).hexdigest()
    result=subprocess.run([str(package/"bin/instrument")],input=requests,env={"FCIS_MANIFEST_SHA256":digest},capture_output=True,timeout=10)
    assert result.returncode==expected,(result.returncode,result.stderr)
    return records(result.stdout)
def proposal(frame,expected_revision,count,name):
    assert frame[0]==0x7d
    wire=json.loads(frame[1:]);body=wire["body"];p=body["payload"]
    assert wire["intent"]==EVENT and body["topic"]==EVENT and wire["corr"]==p["correlationId"] and p["phase"]=="prepared" and "receiptID" not in p
    result=json.loads(p["result"])
    assert result=={"result":{"greeting":"Hello, "+name+"!","count":count},"expectedStateRevision":expected_revision,"replacementState":{"count":count}}
    return result
def main():
    system=verifier.load(ROOT/"FCIS-SYSTEM.json")
    schema=verifier.load(ROOT/"FCIS-INSTRUMENT.schema.json")
    protocol=system["platformTarget"]["protocol"]
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)
        # Source-only fixture, not a clean-source or real signing claim.
        revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        subprocess.run([sys.executable,str(HERE/"build.py"),"--output",str(target),"--source-revision",revision,"--instrument-id","example.unknown-reference"],check=True,timeout=90)
        package=target/"example.unknown-reference.fcis"
        manifest=verifier.load(package/"manifest.json")
        verifier.check_platform_manifest(manifest,schema)
        assert not (package/"proof/admission.sig").exists()
        subprocess.run(["go","run","./testdata/fixture-sign.go",str(package)],cwd=HERE,env=dict(os.environ,GOTOOLCHAIN="local",GOPROXY="off",GOSUMDB="off"),check=True,timeout=90)
        verifier.schema_validate(verifier.load(package/"proof/admission.sig"),protocol["packageProof"]["format"],protocol["packageProof"]["format"])
        replies=run(package,record(inquiry())+record(prop())+record(invoke("Ada",0,0)))
        assert replies[0][5]==1 and json.loads(replies[0][len(inquiry()):])=={"supported":1}
        chunks=[];total=None;offset=0
        for part in replies[1:-1]:
            assert part[:6]==bytes([0x7e,0x7e,0x0d,0x7c,1,3]) and struct.unpack(">I",part[6:10])[0]==17 and part[10]==0
            h=json.loads(part[12:12+part[11]])
            n=part[12+part[11]];data=part[13+part[11]:]
            assert h["res"]==PROFILE and int(h["offset"])==offset and int(h["length"])==n==len(data)
            if total is None: total=int(h["total"])
            assert int(h["total"])==total
            offset+=n;chunks.append(data);assert h["more"]==("0" if offset==total else "1")
        assert offset==total
        profile=json.loads(b"".join(chunks))
        verifier.schema_validate(profile,protocol["native"]["profile"],protocol["native"]["profile"])
        assert profile["identity"]==IDENTITY and profile["operations"]==[OP] and profile["manifestSHA256"]==hashlib.sha256((package/"manifest.json").read_bytes()).hexdigest()
        first=proposal(replies[-1],0,1,"Ada")
        wire=json.loads(replies[-1][1:])
        emitted=json.loads(wire["body"]["payload"]["portEvents"])
        assert emitted==[{"portID":"greeting","payload":first["result"]}]
        ui=package/manifest["presentation"]["entrypoint"]
        assert hashlib.sha256(ui.read_bytes()).hexdigest()==manifest["files"][manifest["presentation"]["entrypoint"]]
        assert "fcis.mount.v1" in ui.read_text()
        # Two actual separately built processes. The fixture explicitly models
        # a committed sender result; it is not the native graph/Store runtime.
        subprocess.run([sys.executable,str(HERE/"build.py"),"--output",str(target),"--source-revision",revision,"--instrument-id","example.reference-receiver","--receiver"],check=True,timeout=90)
        receiver=target/"example.reference-receiver.fcis"
        recv_manifest=verifier.load(receiver/"manifest.json")
        verifier.check_platform_manifest(recv_manifest,schema)
        assert recv_manifest["ports"][0]["direction"]=="input"
        assert manifest["files"][manifest["ports"][0]["schema"]]==recv_manifest["files"][recv_manifest["ports"][0]["schema"]]
        bound={"sender":{"manifest":manifest,"manifestSHA256":hashlib.sha256((package/"manifest.json").read_bytes()).hexdigest()},"receiver":{"manifest":recv_manifest,"manifestSHA256":hashlib.sha256((receiver/"manifest.json").read_bytes()).hexdigest()}}
        def endpoint(node):
            entry=bound[node];port=entry["manifest"]["ports"][0]
            return {"instanceID":node,"portID":port["id"],"manifestSHA256":entry["manifestSHA256"],"schemaSHA256":entry["manifest"]["files"][port["schema"]]}
        graph={"compositionID":"reference-composition","revision":0,"nodes":["sender","receiver"],"edges":[{"edgeID":"a"*64,"from":endpoint("sender"),"to":endpoint("receiver"),"queueLimit":8,"overflow":"backpressure","deadlineMilliseconds":1000}]}
        verifier.check_platform_graph(graph,protocol,bound)
        for edit in (lambda x:x["edges"][0]["to"].update(portID="undeclared"),lambda x:x["edges"][0]["to"].update(schemaSHA256="0"*64),lambda x:x["edges"][0].update(overflow="drop-transient-latest"),lambda x:x["edges"][0].update(queueLimit=17)):
            candidate=copy.deepcopy(graph);edit(candidate)
            try:
                verifier.check_platform_graph(candidate,protocol,bound)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid graph edge accepted")
        receiver_wire=json.loads(invoke("Ada",0,0)[1:])
        body=receiver_wire["body"]
        body["payload"].update(service="example.reference-receiver@0.1.0",operation="example.reference-receiver.receive")
        body["arguments"]={"greeting":emitted[0]["payload"]["greeting"],"count":str(emitted[0]["payload"]["count"]),"fcisStateRevision":"0","fcisState":json.dumps({"received":0,"last":""})}
        response=run(receiver,record(b"\x7d"+json.dumps(receiver_wire,separators=(",",":")).encode()))
        prepared=json.loads(response[0][1:])["body"]["payload"]
        assert prepared["phase"]=="prepared" and "receiptID" not in prepared
        received=json.loads(prepared["result"])
        verifier.schema_validate(received,verifier.load(receiver/"schemas/receiver-events.json"),{})
        assert received["replacementState"]=={"received":1,"last":"Hello, Ada!"}
        verifier.schema_validate(first,verifier.load(package/"schemas/hello-events.json"),{})
        # Fixture Host carries the prepared state across a real process exit.
        # It is deliberately not a substitute for FountainStore CAS evidence.
        second=run(package,record(invoke("Bert",first["replacementState"]["count"],1)))
        proposal(second[0],1,2,"Bert")
        refused=run(package,record(invoke("Ada",0,0,extra={"unknown":"not declared"})))
        assert json.loads(refused[0][1:])["body"]["payload"]["phase"]=="refused"
        assert not run(package,struct.pack(">I",1)+b"x",expected=1)
    print("REFERENCE PASS: actual compiled peer, profile, Property Exchange, typed prepared result, two compiled peers with typed event proposal, state continuity fixture, package UI digest, malformed and undeclared arguments refused. No production, Store or live MCP claim.")
if __name__=="__main__":main()
