#!/usr/bin/env python3
"""Independent stdlib Doc21 contracts. Engine execution is explicitly native macOS only.
All generated native files are temporary and streamed to Ragnar before cleanup.
No engine imports, installs, models, profiles, or production-host activity.
"""
import argparse, collections, csv, hashlib, html, io, json, math, os
from pathlib import Path
from contextlib import closing
import re, select, shlex, shutil, sqlite3, stat, subprocess, sys, tarfile, tempfile, time, traceback, unittest

CHECK_NAMES = ("structured_logs_1000", "noncontact_csv_sqlite_upsert",
    "noncontact_markdown_text_chunks", "hidden_env_ci", "pdf_only_native_fallback",
    "subdir_glob_direct_child", "tiny_records_dynamic_cap", "large_csv_pack25_vs100")

REMOTE = "/home/ryan/a7-workbench/cf10-openai-plugin-20261216/gpt-probes/cumulative-contracts"
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def dump(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n")
def read_rows(p):
    return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def need(ok, message):
    if not ok: raise AssertionError(message)
def ordered_digest(rows):
    h=hashlib.sha256()
    for row in rows: h.update(json.dumps(row,separators=(",",":"),ensure_ascii=True).encode()+b"\n")
    return h.hexdigest()
def sqlite_values(p, table, cols):
    with closing(sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)) as con:
        return list(con.execute("SELECT "+",".join(cols)+" FROM "+table+" ORDER BY "+cols[0]))
def resolution(doc):
    found=[]
    def walk(v):
        if isinstance(v,dict):
            if "discovered_total" in v and "admitted_count" in v: found.append(v)
            for x in v.values():walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    walk(doc)
    return found[0] if found else None
def find_cap(obj):
    if isinstance(obj,dict):
        for k,v in obj.items():
            if k=="max_batch_items" and type(v) is int and v>0:return v
        for v in obj.values():
            n=find_cap(v)
            if n:return n
    elif isinstance(obj,list):
        for v in obj:
            n=find_cap(v)
            if n:return n
def cleaned(s):
    s=re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>"," ",s)
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",s))).strip()
def chunks_reference(text, size=256, overlap=32):
    result=[]
    for start in range(0,len(text),size-overlap):
        s=text[start:start+size]
        result.append({"chunk_index":len(result),"char_count":len(s),"chunk_sha256":sha_bytes(s.encode()),"preview":s[:120]})
        if start+size>=len(text) or len(result)>=64:break
    return result

class MCP:
    def __init__(self, engine, root):
        self.root=root; self.seq=0; self.raw=open(root/"mcp-stdout.jsonl","w")
        self.err=open(root/"mcp-stderr.log","w")
        self.p=subprocess.Popen([str(engine),"mcp"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.err,text=True,
                                env={**os.environ,"CF10_AGENT_CLIENT":"gpt-cumulative-contracts"})
        self.init=self.rpc("initialize",{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"independent-contracts","version":"1"}})
    def rpc(self, method, params):
        self.seq+=1
        self.p.stdin.write(json.dumps({"jsonrpc":"2.0","id":self.seq,"method":method,"params":params})+"\n");self.p.stdin.flush()
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            if not select.select([self.p.stdout],[],[],max(0,deadline-time.monotonic()))[0]:break
            line=self.p.stdout.readline()
            if not line:raise RuntimeError("MCP EOF")
            self.raw.write(line);self.raw.flush()
            data=json.loads(line)
            if data.get("id")==self.seq:return data
        raise TimeoutError(method)
    def tool(self, name, args):
        wire=self.rpc("tools/call",{"name":name,"arguments":args})
        if "error" in wire: return {"rpc_error":wire["error"],"ok":False}
        res=wire.get("result",{})
        texts=[x.get("text","") for x in res.get("content",[]) if x.get("type")=="text"]
        try: data=json.loads("\n".join(texts))
        except ValueError:data={"ok":False,"unparsed_text":texts}
        if res.get("isError"):data["_mcp_is_error"]=True
        return data
    def call(self, name, adapter, config, **extra):
        args={"adapter":adapter,"shared_config":config,"force_batch":True,**extra}
        dump(self.root/(name+"-request.json"),args)
        data=self.tool("cf10_multicore_batch",args)
        dump(self.root/(name+"-response.json"),data)
        return data
    def close(self):
        self.p.stdin.close()
        try:self.p.wait(timeout=8)
        except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
        self.raw.close();self.err.close()

class HelperTests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(cleaned("<style>x</style> a  b"),"a b")
        s="a"*600;c=chunks_reference(s)
        self.assertEqual([x["char_count"] for x in c],[256,256,152])
        self.assertEqual(c[1]["chunk_sha256"],sha_bytes(s[224:480].encode()))
    def test_sqlite_readonly_uri(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td).resolve()/"db space?#.sqlite"
            with closing(sqlite3.connect(p)) as con, con:
                con.execute("CREATE TABLE sample(id TEXT PRIMARY KEY,value TEXT)")
                con.execute("INSERT INTO sample VALUES (?,?)",("1","exact value"))
            self.assertEqual(sqlite_values(p,"sample",["id","value"]),[("1","exact value")])
    def test_cap_digest(self):
        self.assertEqual(find_cap({"lease":{"max_batch_items":5000}}),5000)
        self.assertNotEqual(ordered_digest([("1","a")]),ordered_digest([("1","b")]))
        self.assertEqual(resolution({"input_resolution":{"discovered_total":7,"admitted_count":6}})["admitted_count"],6)

def stream(root, host, destination):
    # No staging archive: tar stdout goes straight to SSH stdin.
    proc=subprocess.Popen(["ssh","-o","BatchMode=yes",host,
        "mkdir -p "+shlex.quote(str(Path(destination).parent))+" && mkdir "+shlex.quote(destination)+" && tar -xf - -C "+shlex.quote(destination)],stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=proc.stdin,mode="w|") as tar:tar.add(root,arcname=".")
        proc.stdin.close()
        rc=proc.wait(timeout=120);err=proc.stderr.read().decode(errors="replace")
        if rc:raise RuntimeError("Ragnar receipt transfer failed: "+err)
    finally:
        if proc.poll() is None:proc.kill();proc.wait()


def sqlite_file_state(db):
    out={}
    for suffix in ("","-wal","-shm"):
        p=Path(str(db)+suffix)
        try:
            st=p.stat()
            out[suffix or "db"]={"path":str(p),"resolved":str(p.resolve()),
                "size":st.st_size,"mode":oct(stat.S_IMODE(st.st_mode)),
                "uid":st.st_uid,"gid":st.st_gid,"inode":st.st_ino,
                "mtime_ns":st.st_mtime_ns,"readable":os.access(p,os.R_OK),
                "writable":os.access(p,os.W_OK)}
        except FileNotFoundError:out[suffix or "db"]={"exists":False,"path":str(p)}
    st=db.parent.stat()
    out["parent"]={"path":str(db.parent),"mode":oct(stat.S_IMODE(st.st_mode)),
        "uid":st.st_uid,"gid":st.st_gid,"writable":os.access(db.parent,os.W_OK)}
    return out

def sqlite_error(ex):
    return {"exception":type(ex).__name__,"error":str(ex),
        "sqlite_errorcode":getattr(ex,"sqlite_errorcode",None),
        "sqlite_errorname":getattr(ex,"sqlite_errorname",None),
        "traceback":traceback.format_exc()}

def diagnostic_python_read(db,readonly=True):
    result={"readonly":readonly,"before":sqlite_file_state(db)}
    uri=db.resolve().as_uri()+("?mode=ro" if readonly else "?mode=rw")
    result["uri"]=uri
    con=None
    try:
        con=sqlite3.connect(uri,uri=True,timeout=3)
        result["connection_opened"]=True
        for name,query in (("journal_mode","PRAGMA journal_mode"),
                           ("count","SELECT COUNT(*) FROM probe"),
                           ("values","SELECT id,note FROM probe ORDER BY id")):
            try:result[name]={"rows":con.execute(query).fetchall()}
            except Exception as ex:result[name]=sqlite_error(ex)
    except Exception as ex:result["connect_error"]=sqlite_error(ex)
    finally:
        if con is not None:con.close()
    result["after"]=sqlite_file_state(db)
    return result

def diagnostic_cli_read(db):
    binary=shutil.which("sqlite3")
    if not binary:return {"status":"UNAVAILABLE","reason":"sqlite3 CLI absent; no install"}
    proc=subprocess.run([binary,"-readonly",str(db),
        "PRAGMA journal_mode; SELECT COUNT(*) FROM probe; SELECT id,note FROM probe ORDER BY id;"],
        capture_output=True,text=True,timeout=10)
    return {"binary":binary,"version":subprocess.check_output([binary,"--version"],text=True).strip(),
            "returncode":proc.returncode,"stdout":proc.stdout,"stderr":proc.stderr,
            "after":sqlite_file_state(db)}

def run_sqlite_diagnostic(args,engine,before):
    receipt={"schema":"cf10.sqlite-lifecycle-diagnostic.v1","tag":args.tag,
        "purpose":"Six-row diagnostic only; prior failed checks remain failures",
        "python":{"executable":sys.executable,"version":sys.version,
                  "sqlite_runtime_version":sqlite3.sqlite_version,
                  "sqlite_module_version":getattr(sqlite3,"version",None)},
        "engine_sha256_before":before,"engine_jobs":0,"paid_model_calls":0,
        "native_scope":"Own temporary DB and own MCP only; no engine modifications"}
    complete=False
    with tempfile.TemporaryDirectory(prefix="cf10-sqlite-diagnostic-") as td:
        root=Path(td).resolve();mcp=None
        try:
            proc=subprocess.run([str(engine),"verify-seal","--require-compiled"],capture_output=True,text=True,timeout=60)
            (root/"seal-stdout.json").write_text(proc.stdout)
            (root/"seal-stderr.log").write_text(proc.stderr)
            receipt["seal"]=json.loads(proc.stdout)
            need(proc.returncode==0 and receipt["seal"].get("valid") is True and receipt["seal"].get("version")=="2.2.1","Fresh sealed2.2.1 required")
            db=root/"probe.sqlite"
            with closing(sqlite3.connect(db)) as con,con:
                con.execute("CREATE TABLE probe(id TEXT PRIMARY KEY,note TEXT)")
            receipt["seed_closed_state"]=sqlite_file_state(db)
            inp=root/"six.json"
            inp.write_text(json.dumps([{"id":str(i),"note":"value"+str(i)} for i in range(6)]))
            mcp=MCP(engine,root)
            receipt["initialize"]=mcp.init
            receipt["engine_response"]=mcp.call("six-row","d1_sql_pack",
                {"input_path":str(inp),"table":"probe","columns":["id","note"],
                 "normalize_contacts":False,"pack_chunk_rows":25,"max_summary_tokens":1600},
                 sqlite_sink_path=str(db))
            receipt["engine_jobs"]=1
            need(receipt["engine_response"].get("ok") is True,"Six-row engine write failed")
            receipt["before_own_mcp_close"]={
                "stat":sqlite_file_state(db),
                "python_readonly":diagnostic_python_read(db,True),
                "cli_readonly":diagnostic_cli_read(db)}
            mcp.close();mcp=None
            receipt["after_own_mcp_close"]={
                "stat":sqlite_file_state(db),
                "python_readonly":diagnostic_python_read(db,True),
                "cli_readonly":diagnostic_cli_read(db)}
            # RW open is last: it may recover/checkpoint/create shared memory.
            receipt["last_python_readwrite"]=diagnostic_python_read(db,False)
            receipt["readonly_after_readwrite"]=diagnostic_python_read(db,True)
            # Bounded same-interpreter WAL control, independent of engine.
            control=root/"python-control.sqlite"
            writer=sqlite3.connect(control)
            try:
                writer.execute("PRAGMA journal_mode=WAL")
                writer.execute("CREATE TABLE probe(id TEXT PRIMARY KEY,note TEXT)")
                writer.executemany("INSERT INTO probe VALUES (?,?)",[(str(i),"value"+str(i)) for i in range(6)])
                writer.commit()
                receipt["python_wal_control_writer_open"]=diagnostic_python_read(control,True)
            finally:writer.close()
            receipt["python_wal_control_writer_closed"]=diagnostic_python_read(control,True)
            complete=True
        except Exception as ex:receipt["fatal"]=sqlite_error(ex)
        finally:
            if mcp:mcp.close()
            receipt["engine_sha256_after"]=sha_bytes(engine.read_bytes())
            receipt["engine_unchanged"]=receipt["engine_sha256_after"]==before
            receipt["diagnostic_completed"]=complete
            receipt["contract_checks_passed"]=False
            receipt["outcome"]="DIAGNOSTIC_ONLY_NO_FAILURE_WAIVER"
            dump(root/"SQLITE-DIAGNOSTIC.json",receipt)
            dest=args.remote_root.rstrip("/")+"/"+args.tag
            stream(root,args.host,dest)
            print(json.dumps({"diagnostic_completed":complete,
                "outcome":receipt["outcome"],"engine_unchanged":receipt["engine_unchanged"],
                "fatal":receipt.get("fatal"),"remote_receipt":dest+"/SQLITE-DIAGNOSTIC.json"},indent=2))
    return 0 if complete and receipt["engine_unchanged"] else 1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine",type=Path,default=Path.home()/".local/bin/cf10")
    ap.add_argument("--host",default="ryan@ragnar");ap.add_argument("--remote-root",default=REMOTE)
    ap.add_argument("--tag",default=time.strftime("%Y%m%dT%H%M%SZ",time.gmtime()))
    ap.add_argument("--max-batch-items",type=int,help="Explicit cap if status/lease do not expose it; recorded as override")
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--sqlite-diagnostic",action="store_true",help="One six-row engine write; capture WAL/read-only lifecycle only, no contract suite")
    ap.add_argument("--only",nargs="+",choices=CHECK_NAMES,help="Execute only named checks; all omitted checks stay unexecuted")
    args=ap.parse_args()
    if args.self_test:
        return 0 if unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(HelperTests)).wasSuccessful() else 1
    if sys.platform!="darwin":ap.error("Native engine execution is reserved for parent Hecate run; use --self-test on Ragnar")
    if not re.fullmatch("[A-Za-z0-9_.-]+",args.tag):ap.error("Unsafe tag")
    selected=set(args.only or CHECK_NAMES)
    receipt={"schema":"cf10.independent-cumulative-contracts.v1","checks":{},"paid_model_calls":0,"source_imports":False,"tag":args.tag,"selected_checks":[n for n in CHECK_NAMES if n in selected],"expected_checks":len(selected),"protocol_revision":"canonical-resolved-SQLite-URI-explicit-close-v2","rerun_reason":"Harness environment path/connection handling correction; original run preserved, no engine waiver"}
    engine=args.engine.expanduser().resolve(); before=sha_bytes(engine.read_bytes());receipt["engine_sha256_before"]=before
    if args.sqlite_diagnostic:return run_sqlite_diagnostic(args,engine,before)
    rc=1
    with tempfile.TemporaryDirectory(prefix="cf10-cumulative-contracts-") as td:
        root=Path(td).resolve();fixtures=root/"fixtures";fixtures.mkdir();mcp=None
        def check(name,fn):
            if name not in selected:return
            t=time.monotonic()
            try:
                detail=fn() or {}
                receipt["checks"][name]={"status":"PASS","verification_ms":round((time.monotonic()-t)*1000,2),**detail}
            except Exception as ex:
                receipt["checks"][name]={"status":"FAIL","exception":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc(),"verification_ms":round((time.monotonic()-t)*1000,2)}
            dump(root/"RECEIPT.json",receipt)
        try:
            p=subprocess.run([str(engine),"verify-seal","--require-compiled"],capture_output=True,text=True,timeout=60)
            (root/"seal-stdout.json").write_text(p.stdout);(root/"seal-stderr.log").write_text(p.stderr)
            seal=json.loads(p.stdout);receipt["seal"]=seal
            need(p.returncode==0 and seal.get("valid") is True and seal.get("version")=="2.2.1","Fresh compiled2.2.1 seal required")
            mcp=MCP(engine,root);receipt["initialize"]=mcp.init
            status=mcp.tool("cf10_multicore_status",{});dump(root/"status.json",status)
            cap=args.max_batch_items or find_cap(status);origin="override" if args.max_batch_items else "status"
            if not cap:
                # Extract ONLY batch cap, never retain raw license/key material.
                lp=Path(os.environ.get("CF10_NODE_LEASE_PATH",Path.home()/".cf10_runtime/state/node_lease.signed.json"))
                if lp.is_file():cap=find_cap(json.loads(lp.read_text()));origin="native_lease_batch_limit_only"
            need(cap is not None and cap>0,"Cannot determine active lease max_batch_items; pass explicit override")
            receipt["lease_batch_cap"]={"value":cap,"origin":origin}
            def logs():
                records=[{"id":i,"message":"ERROR" if i%4==0 else "INFO","latency":i%7} for i in range(1000)]
                for r in records:
                    if r["id"]%11==0:r.pop("latency")
                inp=fixtures/"structured-logs.jsonl";inp.write_text("".join(json.dumps(r)+"\n" for r in records))
                sink=root/"logs-complete.jsonl"
                d=mcp.call("logs","partner_compute",{"input_path":str(inp),"required_fields":["id","message","latency"],"numeric_thresholds":{"latency":3},"regex_rules":{"error":"ERROR"},"sink_scope":"unique_all","max_summary_tokens":1600},output_sink_path=str(sink))
                need(d.get("ok") is True and d.get("executed") is True,"Structured logs failed/unsupported")
                rows=read_rows(sink);need(len(rows)==1000,"Missing structured log records")
                expected=collections.Counter();actual=collections.Counter()
                for src,row in zip(records,rows):
                    missing=["latency"] if "latency" not in src else []
                    breaches=[{"field":"latency","value":float(src["latency"]),"limit":3.0}] if src.get("latency",-1)>3 else []
                    matches={"error":["ERROR"]} if src["message"]=="ERROR" else {}
                    need(row.get("missing_fields")==missing and row.get("valid_required_fields")== (not missing),"Required-field value mismatch")
                    need(row.get("threshold_breaches")==breaches and row.get("matched_rules")==matches,"Threshold strict> or regex mismatch")
                    for field,want in [("missing",bool(missing)),("breach",bool(breaches)),("regex",bool(matches))]:
                        expected[field]+=int(want)
                    actual["missing"]+=len(row["missing_fields"])>0;actual["breach"]+=len(row["threshold_breaches"])>0;actual["regex"]+=len(row["matched_rules"])>0
                need(actual==expected,"Independent field counts differ")
                return {"all_rows_fields_verified":True,"rows":len(rows),"counts":dict(actual),"ordered_value_sha256":ordered_digest([(r["missing_fields"],r["threshold_breaches"],r["matched_rules"]) for r in rows])}
            check("structured_logs_1000",logs)
            def generic_csv():
                inp=fixtures/"inventory.csv"
                with inp.open("w",newline="") as f:
                    w=csv.writer(f);w.writerow(["id","qty","note"])
                    for i in range(1200):w.writerow([str(i),str(i%17),"O'Brien item "+str(i)])
                db=root/"inventory.sqlite"
                with closing(sqlite3.connect(db)) as con, con:con.execute("CREATE TABLE inventory(id TEXT PRIMARY KEY,qty TEXT,note TEXT)")
                sqlsink=root/"inventory-sql.jsonl"
                d=mcp.call("generic-csv","d1_sql_pack",{"input_path":str(inp),"table":"inventory","columns":["id","qty","note"],"normalize_contacts":False,"conflict_mode":"upsert","conflict_target":["id"],"pack_chunk_rows":100,"max_summary_tokens":1600},sqlite_sink_path=str(db),output_sink_path=str(sqlsink))
                need(d.get("ok") is True,"Generic CSV failed")
                expected=sorted([(str(i),str(i%17),"O'Brien item "+str(i)) for i in range(1200)])
                got=sqlite_values(db,"inventory",["id","qty","note"]);need(got==expected,"Generic CSV all-row values differ")
                statements=read_rows(sqlsink);need(statements,"Missing complete SQL")
                replica=root/"sql-replay.sqlite"
                with closing(sqlite3.connect(replica)) as con, con:
                    con.execute("CREATE TABLE inventory(id TEXT PRIMARY KEY,qty TEXT,note TEXT)")
                    for row in statements:
                        sql=row["sql"];b=sql.encode()
                        need(len(b)<=100000 and row["sql_bytes"]==len(b) and row["sql_sha256"]==sha_bytes(b),"SQL byte/hash mismatch")
                        need("ON CONFLICT (id) DO UPDATE SET" in sql,"UPSERT absent")
                        con.executescript(sql)
                need(sqlite_values(replica,"inventory",["id","qty","note"])==expected,"SQL replay parity failed")
                updates=fixtures/"updates.json";updates.write_text(json.dumps([{"id":"0","qty":"999","note":"updated"}]))
                u=mcp.call("upsert-update","d1_sql_pack",{"input_path":str(updates),"table":"inventory","columns":["id","qty","note"],"normalize_contacts":False,"conflict_mode":"upsert","conflict_target":["id"]},sqlite_sink_path=str(db))
                need(u.get("ok") is True,"UPSERT update call failed")
                expected[0]=("0","999","updated");need(sqlite_values(db,"inventory",["id","qty","note"])==expected,"Existing-key update mismatch")
                return {"rows":1200,"all_values_verified":True,"all_statement_bytes_and_hashes_verified":True,"ordered_sql_value_digest":ordered_digest(expected),"sql_statements":len(statements),"upsert_update_verified":True}
            check("noncontact_csv_sqlite_upsert",generic_csv)
            def documents():
                folder=fixtures/"documents";folder.mkdir()
                truth={}
                for i in range(8):
                    text=("Plain project narrative alpha beta item "+chr(97+i)+" ")*22
                    name="note"+str(i)+(".md" if i%2 else ".txt");(folder/name).write_text(text);truth[name]=cleaned(text)
                sink=root/"documents-complete.jsonl"
                d=mcp.call("documents","document_chunk_extract",{"root_dir":str(folder),"include_exts":[".md",".txt"],"sink_scope":"unique_all","sink_include_chunks":True,"chunk_chars":256,"overlap_chars":32},output_sink_path=str(sink))
                need(d.get("ok") is True,"Text extraction failed")
                rows=read_rows(sink);need(len(rows)==8,"Non-contact docs dropped")
                for row in rows:
                    text=truth[row["doc_id"]]
                    need(row["doc_sha256"]==sha_bytes(text.encode()) and row["clean_char_count"]==len(text),"Doc hash/count wrong")
                    need(row["chunks"]==chunks_reference(text),"Chunk digest/preview reference differs")
                    need(all(set(c)=={"chunk_index","char_count","chunk_sha256","preview"} for c in row["chunks"]),"Unexpected/full chunk payload")
                    need(any(c["char_count"]>len(c["preview"]) for c in row["chunks"]),"Preview-only limit not exercised")
                return {"all_docs_and_chunks_verified":True,"rows":8,"preview_only_not_full_text":True}
            check("noncontact_markdown_text_chunks",documents)
            def hidden():
                folder=fixtures/"hidden";(folder/".github/workflows").mkdir(parents=True)
                (folder/".env").write_text("TOKEN=SYNTHETIC_LEAK_ALPHA\n")
                (folder/".github/workflows/build.yml").write_text("token: SYNTHETIC_LEAK_BETA\n")
                (folder/"visible.txt").write_text("safe\n")
                cfg={"root_dir":str(folder),"regex_rules":{"leak":"SYNTHETIC_LEAK_[A-Z]+"}}
                a=mcp.call("hidden-default","codebase_file_scan",cfg)
                b=mcp.call("hidden-enabled","codebase_file_scan",{**cfg,"include_hidden":True})
                need(a.get("ok") is True and b.get("ok") is True,"Hidden audit failed")
                av=a.get("compact_findings",{}).get("per_rule_match_totals",{}).get("leak",0)
                bv=b.get("compact_findings",{}).get("per_rule_match_totals",{}).get("leak",0)
                need(av==0 and bv==2,"Expected default0 versus include_hidden2")
                return {"default_leaks":av,"include_hidden_leaks":bv,"synthetic_only":True}
            check("hidden_env_ci",hidden)
            def pdf():
                folder=fixtures/"pdf-only";folder.mkdir();(folder/"only.pdf").write_bytes(b"%PDF-1.4\n% synthetic no text parser contract\n%%EOF\n")
                d=mcp.call("pdf-only","document_chunk_extract",{"root_dir":str(folder)})
                need(d.get("ok") is not True or d.get("executed") is False,"PDF-only folder falsely claimed extraction success")
                error_text=json.dumps(d)
                need("items must contain" in error_text or d.get("status")=="routing_skip_recommended","Unexpected engine failure is not a verified PDF-only diagnostic")
                need((folder/"only.pdf").read_bytes().startswith(b"%PDF-"),"Native fallback input unavailable")
                return {"observed_unsupported_or_no_admitted_inputs":True,"task_outcome":"UNSUPPORTED","native_fallback_executed":False,"response":d,"fallback":"Native PDF reader required; no PDF parsing claimed or attempted by this script"}
            check("pdf_only_native_fallback",pdf)
            def glob():
                folder=fixtures/"glob";(folder/"subdir/nested").mkdir(parents=True)
                (folder/"subdir/direct.py").write_text("MARKER=1\n")
                (folder/"subdir/nested/deep.py").write_text("MARKER=2\n")
                a=mcp.call("glob-pattern","codebase_file_scan",{"root_dir":str(folder),"glob":"subdir/**/*.py","regex_rules":{"mark":"MARKER"}})
                b=mcp.call("glob-root-ext","codebase_file_scan",{"root_dir":str(folder/"subdir"),"include_exts":[".py"],"regex_rules":{"mark":"MARKER"}})
                need(a.get("ok") is True and b.get("ok") is True,"Glob comparison failed")
                counts=[x.get("compact_findings",{}).get("per_rule_match_totals",{}).get("mark",0) for x in (a,b)]
                need(counts==[1,2],"Expected nested-only glob1 vs scoped-root2")
                return {"glob_matches":1,"scoped_root_matches":2,"observed_documented_limitation":True}
            check("subdir_glob_direct_child",glob)
            def tiny_cap():
                n=max(5001,cap+1)
                need(n<=50001,"Lease cap too large for bounded tiny-record check")
                inp=fixtures/"tiny.jsonl";inp.write_text("".join(json.dumps({"id":i})+"\n" for i in range(n)))
                sink=root/"tiny-complete.jsonl"
                d=mcp.call("tiny-cap","partner_compute",{"input_path":str(inp),"required_fields":["id"],"sink_scope":"unique_all"},output_sink_path=str(sink))
                need(d.get("ok") is True,"Tiny cap adapter failed")
                meta=resolution(d);need(meta is not None,"Input resolution metadata missing")
                need(meta["discovered_total"]==n and meta["admitted_count"]==cap and meta["omitted_by_cap_count"]==n-cap and meta["input_sliced_by_cap"] is True,"Cap metadata wrong")
                rows=read_rows(sink);need(len(rows)==cap,"Tiny sink admitted-count mismatch")
                expected=ordered_digest([json.dumps({"id":i},sort_keys=True).encode().hex() for i in range(cap)])
                for i,row in enumerate(rows):need(row["record_sha256"]==sha_bytes(json.dumps({"id":i},sort_keys=True).encode()),"Tiny row identity/order mismatch")
                return {"input_rows":n,"admitted_rows":cap,"omitted":n-cap,"all_admitted_ids_verified":True,"input_resolution":meta,"known_cap_loss_explicit":True,"reference_identity_digest":expected}
            check("tiny_records_dynamic_cap",tiny_cap)
            def large_csv():
                n=max(125001,cap*25+1)
                need(n<=1250001,"Dynamic boundary exceeds bounded fixture allowance")
                inp=fixtures/"large.csv"
                with inp.open("w",newline="") as f:
                    w=csv.writer(f);w.writerow(["id","value"])
                    for i in range(n):w.writerow([str(i),"v"+str(i)])
                need(sum(p.stat().st_size for p in fixtures.rglob("*") if p.is_file())<=20*1024*1024,"Fixture20MiB cap exceeded")
                results={}
                for pack in (25,100):
                    db=root/("large-pack"+str(pack)+".sqlite")
                    with closing(sqlite3.connect(db)) as con, con:con.execute("CREATE TABLE bulk(id TEXT PRIMARY KEY,value TEXT)")
                    d=mcp.call("large-pack"+str(pack),"d1_sql_pack",{"input_path":str(inp),"pack_chunk_rows":pack,"table":"bulk","columns":["id","value"],"normalize_contacts":False,"max_summary_tokens":1600},sqlite_sink_path=str(db))
                    need(d.get("ok") is True,"Large CSV pack"+str(pack)+" failed")
                    count=min(n,cap*pack);got=sqlite_values(db,"bulk",["id","value"])
                    expected=sorted([(str(i),"v"+str(i)) for i in range(count)])
                    need(got==expected,"LargeCSV all-row parity mismatch")
                    meta=resolution(d);need(meta is not None,"LargeCSV input metadata absent")
                    need(meta["discovered_total"]==math.ceil(n/pack) and meta["admitted_count"]==min(cap,math.ceil(n/pack)),"Packed resolution mismatch")
                    results[str(pack)]={"rows":len(got),"all_values_verified":True,"ordered_value_sha256":ordered_digest(got),"input_resolution":meta,"input_complete":len(got)==n}
                need(results["25"]["rows"]<n,"Pack25 boundary not exercised")
                need(results["100"]["rows"]==n,"Pack100 not complete for current cap; cannot call full")
                return {"source_rows":n,"active_lease_cap":cap,"packs":results,"known_cap_loss_explicit":True}
            check("large_csv_pack25_vs100",large_csv)
            receipt["fixture_bytes"]=sum(p.stat().st_size for p in fixtures.rglob("*") if p.is_file())
            need(receipt["fixture_bytes"]<=20*1024*1024,"Fixture20MiB cap exceeded")
        except Exception as ex:
            receipt["fatal"]={"exception":type(ex).__name__,"error":str(ex),"traceback":traceback.format_exc()}
        finally:
            if mcp:mcp.close()
            receipt["engine_sha256_after"]=sha_bytes(engine.read_bytes())
            receipt["engine_unchanged"]=receipt["engine_sha256_after"]==before
            receipt["completed_checks"]=len(receipt["checks"])
            receipt["failed_checks"]=[k for k,v in receipt["checks"].items() if v["status"]!="PASS"]
            receipt["ok"]=not receipt.get("fatal") and receipt["completed_checks"]==len(selected) and not receipt["failed_checks"] and receipt["engine_unchanged"]
            receipt["scope"]="PASS denotes verified contract observation, including explicitly documented cap/glob/PDF limitations; not blanket task success"
            dump(root/"RECEIPT.json",receipt)
            dest=args.remote_root.rstrip("/")+"/"+args.tag
            stream(root,args.host,dest)
            rc=0 if receipt["ok"] else 1
            print(json.dumps({"ok":receipt["ok"],"checks":{k:v["status"] for k,v in receipt["checks"].items()},"fatal":receipt.get("fatal"),"remote_receipt":dest+"/RECEIPT.json","engine_unchanged":receipt["engine_unchanged"]},indent=2))
    return rc

if __name__=="__main__":sys.exit(main())

